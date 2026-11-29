"""Dev build with live-tunable look values (never released).

The MoodyRain look values live in one #define block of the shader ("MoodyRain: tuning begin/end"). The dev build
moves that block into Shaders/HWScripts/CryFX/MoodyRainTuning.cfi and installs it as a LOOSE file next to the game,
so it can be edited while the game runs and reloaded with r_ReloadShaders (see the in-game steps printed below).

  python -I tools/build_dev.py --game "<game>" --modtools "<KCD2Mod>" [--reset]
      builds dist/dev/Engine/MoodyRain.pak (cfx + cfi + cfxb compiled with the current tuning values) and installs it
      and the loose MoodyRainTuning.cfi (an existing loose file is kept and compiled in unless --reset). Without live
      reload: edit the .cfi with the game closed and rerun this.

  python -I tools/build_dev.py --adopt "<game>/Engine/Shaders/HWScripts/CryFX/MoodyRainTuning.cfi"
      copies the #define values of a tuned .cfi back into src/shader/SceneRain.patch.json (release values).
"""
import argparse
import json
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

ROOT = build.ROOT
PATCH = os.path.join(ROOT, 'src', 'shader', 'SceneRain.patch.json')
CFI = 'Shaders/HWScripts/CryFX/MoodyRainTuning.cfi'
CFIB = 'Shaders/Cache/D3D12/moodyraintuning.cfib'
BEGIN = '// MoodyRain: tuning begin'
END = '// MoodyRain: tuning end'
DEFINE = re.compile(r'^(#define\s+(MR_\w+)\s+)(\S+)(.*)$')


def split_tuning(cfx_bytes):
    text = cfx_bytes.decode('utf-8')
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.replace('\r\n', '\n').split('\n')
    a = next(i for i, l in enumerate(lines) if l.startswith(BEGIN))
    b = next(i for i, l in enumerate(lines) if l.startswith(END))
    cfi = ['// MoodyRain dev tuning. Edit, save, then in the console: r_ReloadShaders 1',
           '// Copy the finished file back with: python -I tools/build_dev.py --adopt <this file>'] + lines[a + 1:b] + ['']
    cfx = lines[:a] + ['#include "MoodyRainTuning.cfi"   // MoodyRain dev build'] + lines[b + 1:]
    return nl.join(cfx).encode('utf-8'), nl.join(cfi).encode('utf-8')


def adopt(cfi_path):
    values = {}
    for l in open(cfi_path, encoding='utf-8').read().splitlines():
        m = DEFINE.match(l.strip())
        if m:
            values[m.group(2)] = m.group(3)
    patch = json.load(open(PATCH, encoding='utf-8'))
    changed = []
    for op in patch['ops']:
        for i, l in enumerate(op['insert']):
            m = DEFINE.match(l)
            if m and m.group(2) in values and values[m.group(2)] != m.group(3):
                changed.append('%s: %s -> %s' % (m.group(2), m.group(3), values[m.group(2)]))
                op['insert'][i] = m.group(1) + values[m.group(2)] + m.group(4)
    json.dump(patch, open(PATCH, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
    print('\n'.join(changed) if changed else 'no values changed')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', help='KCD2 install folder (build + install the dev pak)')
    ap.add_argument('--modtools', help='KCD2 Mod Tools folder (compiles posteffectsgame.cfxb)')
    ap.add_argument('--reset', action='store_true', help='overwrite an existing loose MoodyRainTuning.cfi')
    ap.add_argument('--adopt', help='tuned MoodyRainTuning.cfi to copy back into the release patch')
    a = ap.parse_args()
    if a.adopt:
        return adopt(a.adopt)
    if not a.game:
        ap.error('--game or --adopt required')

    if not a.modtools:
        ap.error('--modtools required (without a compiled cfxb the game falls back to the vanilla rain)')
    engine = os.path.join(a.game, 'Engine')
    cfx, cfi = split_tuning(build.apply_patch(build.read_pak(os.path.join(engine, 'Shaders.pak'), build.CFX)))
    loose = os.path.join(engine, *CFI.split('/'))
    if a.reset or not os.path.exists(loose):
        os.makedirs(os.path.dirname(loose), exist_ok=True)
        open(loose, 'wb').write(cfi)
        print('- wrote loose %s' % loose)
    else:
        cfi = open(loose, 'rb').read()   # keep (and compile in) the values tuned so far
        print('- using existing loose %s (--reset overwrites it)' % loose)

    # the game does not compile a missing cfxb itself -> compile with the tuning file next to the mod tools shaders.
    # Includes are compiled into their own binary (moodyraintuning.cfib, like common.cfib in ShadersBin.pak) that the
    # cfxb references: without it in the pak the whole PostEffectsGame fails in game (black scene, only the HUD).
    tools_cfi = os.path.join(a.modtools, 'Engine', *CFI.split('/'))
    cfib_out = os.path.join(a.modtools, 'USER_ShaderCacheGen', 'shaders', 'cache', 'd3d12', CFIB.split('/')[-1])
    if os.path.exists(cfib_out):
        os.remove(cfib_out)   # a stale one from an earlier run would carry old tuning values
    open(tools_cfi, 'wb').write(cfi)
    try:
        cfxb = build.compile_cfxb(a.modtools, cfx)
    finally:
        os.remove(tools_cfi)
    if not os.path.exists(cfib_out):
        sys.exit('ShaderCacheGen did not write %s - the dev pak would render black in game' % cfib_out)
    cfib = open(cfib_out, 'rb').read()

    out = os.path.join(build.DIST, 'dev', 'Engine')
    os.makedirs(out, exist_ok=True)
    pak = os.path.join(out, 'MoodyRain.pak')
    with zipfile.ZipFile(pak, 'w', zipfile.ZIP_STORED) as z:
        z.writestr(build.CFX, cfx)
        z.writestr(CFI, cfi)
        z.writestr(build.CFXB, cfxb)
        z.writestr(CFIB, cfib)
    shutil.copyfile(pak, os.path.join(engine, 'MoodyRain.pak'))
    print('- installed dev pak %s' % os.path.join(engine, 'MoodyRain.pak'))
    print('\nIn game (console): sys_PakPriority 0 ; r_ShadersAllowCompilation 1 ; r_ShadersIgnoreIncludesChanging 0\n'
          'then after every save of the .cfi: r_ReloadShaders 1')


if __name__ == '__main__':
    main()
