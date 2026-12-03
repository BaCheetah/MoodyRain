"""Dev build with live-tunable look values (never released).

The MoodyRain look values live in one #define block of the shader ("MoodyRain: tuning begin/end"). The dev build
moves that block into Shaders/HWScripts/CryFX/MoodyRainTuning.cfi, keeps the tuned values in a LOOSE copy of it next to
the game and compiles them in (the game does not compile shaders itself: edit, rebuild, restart the game).

  python -I tools/build_dev.py --game "<game>" --modtools "<KCD2Mod>" [--reset]
      builds dist/dev/Engine/MoodyRain.pak (cfx + cfi + cfxb compiled with the current tuning values) and installs it
      and the loose MoodyRainTuning.cfi (an existing loose file is kept, merged with the current block and compiled
      in unless --reset). Close the game first, restart it afterwards.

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
    cfi = ['// MoodyRain dev tuning. Edit, build (MoodyRain Tuner or tools/build_dev.py), restart the game.',
           '// Copy the finished file back with: python -I tools/build_dev.py --adopt <this file>'] + lines[a + 1:b] + ['']
    cfx = lines[:a] + ['#include "MoodyRainTuning.cfi"   // MoodyRain dev build'] + lines[b + 1:]
    return nl.join(cfx).encode('utf-8'), nl.join(cfi).encode('utf-8')


DEV_ONLY = {'MR_DEBUG_VIEW'}   # never adopted into the release (would show the dev view to players)


def read_values(text):
    values = {}
    for l in text.replace('\r\n', '\n').split('\n'):
        m = DEFINE.match(l.strip())
        if m:
            values[m.group(2)] = m.group(3)
    return values


def merge_tuning(release_cfi, loose_cfi):
    """Release .cfi layout (all current values, comments, order) with the loose file's values where the name still
    exists. New MR_* values appear with their release value, removed ones disappear. -> (text, added, dropped)"""
    loose = read_values(loose_cfi)
    out, names = [], set()
    for l in release_cfi.replace('\r\n', '\n').split('\n'):
        m = DEFINE.match(l.strip())
        if m:
            names.add(m.group(2))
            if m.group(2) in loose:
                l = m.group(1) + loose[m.group(2)] + m.group(4)
        out.append(l)
    return '\n'.join(out), sorted(names - set(loose)), sorted(set(loose) - names)


def adopt(cfi_path):
    values = {k: v for k, v in read_values(open(cfi_path, encoding='utf-8').read()).items() if k not in DEV_ONLY}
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
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'),
                    help='KCD2 install folder, build + install the dev pak (default: $KCD2_GAME)')
    ap.add_argument('--modtools', default=os.environ.get('KCD2_MODTOOLS'),
                    help='KCD2 Mod Tools folder, compiles posteffectsgame.cfxb (default: $KCD2_MODTOOLS)')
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
    vanilla = build.read_pak(os.path.join(engine, 'Shaders.pak'), build.CFX)
    cfx, cfi = split_tuning(build.apply_patch(vanilla))
    loose = os.path.join(engine, *CFI.split('/'))
    if a.reset or not os.path.exists(loose):
        os.makedirs(os.path.dirname(loose), exist_ok=True)
        open(loose, 'wb').write(cfi)
        print('- wrote loose %s' % loose)
    else:
        # keep (and compile in) the values tuned so far, but on the current layout: a value added to the shader since
        # the loose file was written would otherwise be an undeclared identifier (compile error)
        text, added, dropped = merge_tuning(cfi.decode('utf-8'), open(loose, encoding='utf-8').read())
        cfi = text.encode('utf-8')
        open(loose, 'wb').write(cfi)
        print('- using existing loose %s (--reset overwrites it)' % loose)
        if added or dropped:
            print('  merged with the current shader: added %s, dropped %s' % (added or '-', dropped or '-'))

    # the game does not compile a missing cfxb itself -> compile with the tuning file next to the mod tools shaders.
    # Includes are compiled into their own binary (moodyraintuning.cfib, like common.cfib in ShadersBin.pak) that the
    # cfxb references: without it in the pak the whole PostEffectsGame fails in game (black scene, only the HUD).
    tools_cfi = os.path.join(a.modtools, 'Engine', *CFI.split('/'))
    cfib_out = os.path.join(a.modtools, 'USER_ShaderCacheGen', 'shaders', 'cache', 'd3d12', CFIB.split('/')[-1])
    if os.path.exists(cfib_out):
        os.remove(cfib_out)   # a stale one from an earlier run would carry old tuning values
    open(tools_cfi, 'wb').write(cfi)
    try:
        cfxb = build.compile_cfxb(a.modtools, cfx, vanilla)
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
    print('- restart the game to see the values')


if __name__ == '__main__':
    main()
