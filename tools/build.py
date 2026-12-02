"""Build MoodyRain from your own KCD2 installation.

  python -I tools/build.py --game "<KCD2 folder>" --modtools "<KCD2 Mod Tools folder>"

Steps
  1. reads PostEffectsGame.cfx from your game's Shaders.pak
  2. applies src/shader/SceneRain.patch.json (refuses if your game version differs)
  3. compiles posteffectsgame.cfxb with the official ShaderCacheGen (required: the game does not compile shaders
     itself, a pak without the cfxb shows the vanilla rain)
  4. writes dist/package/Engine/MoodyRain.pak and dist/MoodyRain-<version>.zip (ready for Nexus Mods)
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VERSION = open(os.path.join(ROOT, 'VERSION')).read().strip()
DIST = os.path.join(ROOT, 'dist')
PKG = os.path.join(DIST, 'package')
CFX = 'Shaders/HWScripts/CryFX/PostEffectsGame.cfx'
CFXB = 'Shaders/Cache/D3D12/posteffectsgame.cfxb'
SHADER_LIST = [  # every posteffectsgame combination the game ships (all of them depend on the patched file)
    l for l in open(os.path.join(ROOT, 'src', 'shader', 'ShaderList.txt'), encoding='utf-8').read().splitlines() if l]


def read_pak(path, name):
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.filename.lower() == name.lower():
                return z.read(info)
    raise FileNotFoundError('%s not found in %s' % (name, path))


def apply_patch(vanilla_bytes):
    patch = json.load(open(os.path.join(ROOT, 'src', 'shader', 'SceneRain.patch.json'), encoding='utf-8'))
    if hashlib.sha256(vanilla_bytes).hexdigest() != patch['vanilla_sha256']:
        sys.exit('PostEffectsGame.cfx of your game differs from the version MoodyRain was made for.\n'
                 'The game was probably patched - the shader patch needs to be updated (see CLAUDE.md).')
    text = vanilla_bytes.decode('utf-8')
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.replace('\r\n', '\n').split('\n')
    base = next(i for i, l in enumerate(lines) if l.startswith(patch['anchor']))
    for op in sorted(patch['ops'], key=lambda o: o['at'], reverse=True):   # back to front keeps offsets valid
        at = base + op['at']
        lines[at:at + op['remove']] = op['insert']
    return nl.join(lines).encode('utf-8')


def compile_cfxb(modtools, cfx_bytes):
    """Compile with the official mod tools (ShaderCacheGen) and return posteffectsgame.cfxb."""
    shaders = os.path.join(modtools, 'Engine', 'Shaders')
    if not os.path.isdir(os.path.join(shaders, 'HWScripts')):
        print('  unpacking the full shader set into the mod tools (required by ShaderCacheGen)')
        with zipfile.ZipFile(os.path.join(modtools, 'Engine', 'Shaders.pak')) as z:
            z.extractall(os.path.join(modtools, 'Engine'))
    target = os.path.join(modtools, 'Engine', *CFX.split('/'))
    backup = target + '.moodyrain_backup'
    if not os.path.exists(backup):
        shutil.copyfile(target, backup)
    open(target, 'wb').write(cfx_bytes)
    try:
        return _run_shadercachegen(modtools)
    finally:
        shutil.copyfile(backup, target)   # keep the mod tools' shader set vanilla between builds


def _run_shadercachegen(modtools):
    user = os.path.join(modtools, 'USER_ShaderCacheGen', 'shaders')
    cache = os.path.join(user, 'cache', 'd3d12')
    os.makedirs(cache, exist_ok=True)
    tmpl = os.path.join(modtools, 'Tools', 'modding', 'USER_ShaderCacheGen', 'Shaders', 'cache', 'D3D12')
    for f in os.listdir(tmpl):
        if f.endswith('.txt') and not os.path.exists(os.path.join(cache, f)):
            shutil.copyfile(os.path.join(tmpl, f), os.path.join(cache, f))
    open(os.path.join(user, 'ShaderList.txt'), 'w', newline='\r\n').write('\n'.join(SHADER_LIST) + '\n')
    out = os.path.join(cache, 'posteffectsgame.cfxb')
    if os.path.exists(out):
        os.remove(out)

    cfg = os.path.join(modtools, 'system.cfg')
    cfg_backup = cfg + '.moodyrain_backup'
    if not os.path.exists(cfg_backup):
        shutil.copyfile(cfg, cfg_backup)
    shutil.copyfile(os.path.join(ROOT, 'tools', 'shadercachegen_system.cfg'), cfg)
    try:
        exe = os.path.join(modtools, 'Tools', 'ShaderCacheGen', 'ShaderCacheGen.exe')
        subprocess.run([exe, '/PrecacheShaderList', '-remoteShaderCompilerIp', '127.0.0.1'],
                       cwd=modtools, check=True, timeout=900)
    finally:
        shutil.copyfile(cfg_backup, cfg)
    log = open(os.path.join(modtools, 'shadercachegen.log'), encoding='utf-8', errors='replace').read()
    # fxc reports "error X####", dxc reports "hlsl.hlsl:<line>:<col>: error: ..." (and still writes a cfxb)
    errors = [l for l in log.splitlines() if 'error X' in l or re.search(r'\.hlsl:\d+:\d+: error', l)]
    if errors or not os.path.exists(out):
        sys.exit('ShaderCacheGen failed - see %s\n%s' % (os.path.join(modtools, 'shadercachegen.log'),
                                                         '\n'.join(errors[:10])))
    return open(out, 'rb').read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True, help='KCD2 install folder')
    ap.add_argument('--modtools', required=True, help='KCD2 Mod Tools folder (compiles posteffectsgame.cfxb)')
    a = ap.parse_args()
    engine = os.path.join(a.game, 'Engine')

    print('MoodyRain %s' % VERSION)
    print('- shader patch')
    cfx = apply_patch(read_pak(os.path.join(engine, 'Shaders.pak'), CFX))
    m = re.search(rb'#define MR_DEBUG_VIEW\s+(\S+)', cfx)
    if m and float(m.group(1).strip(b'()').rstrip(b'fF')) != 0:
        sys.exit('MR_DEBUG_VIEW is %s, not 0 - the release must not show the dev view' % m.group(1).decode())
    print('- compiling with ShaderCacheGen')
    cfxb = compile_cfxb(a.modtools, cfx)

    shutil.rmtree(PKG, ignore_errors=True)
    os.makedirs(os.path.join(PKG, 'Engine'))
    pak = os.path.join(PKG, 'Engine', 'MoodyRain.pak')
    with zipfile.ZipFile(pak, 'w', zipfile.ZIP_STORED) as z:
        z.writestr(CFX, cfx)
        z.writestr(CFXB, cfxb)
    # the zip is extracted into the game folder: prefixed names, so the docs do not read as the game's own files
    for f in os.listdir(os.path.join(ROOT, 'release')):
        shutil.copyfile(os.path.join(ROOT, 'release', f), os.path.join(PKG, 'MoodyRain_' + f))
    shutil.copyfile(os.path.join(ROOT, 'CHANGELOG.md'), os.path.join(PKG, 'MoodyRain_CHANGELOG.md'))

    out_zip = os.path.join(DIST, 'MoodyRain-%s.zip' % VERSION)
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as z:
        for dirpath, _, files in os.walk(PKG):
            for f in files:
                p = os.path.join(dirpath, f)
                z.write(p, os.path.relpath(p, PKG))
    print('- wrote %s\n- wrote %s' % (pak, out_zip))


if __name__ == '__main__':
    main()
