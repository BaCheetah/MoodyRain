"""Dev tool: create src/shader/SceneRain.patch.json from a vanilla and a modded PostEffectsGame.cfx.

The patch stores NO Warhorse source text: removed vanilla lines are referenced only by their position inside the
SceneRain block (relative to the 'vtxOutRain SceneRainVS' line) and the whole vanilla file is pinned by SHA-256.
Only lines written for MoodyRain are stored.

usage: python -I tools/make_patch.py <vanilla PostEffectsGame.cfx> <modded PostEffectsGame.cfx>
"""
import difflib
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'src', 'shader', 'SceneRain.patch.json')
START = 'vtxOutRain SceneRainVS'


def lines_of(path):
    raw = open(path, 'rb').read()
    return raw, raw.decode('utf-8').replace('\r\n', '\n').split('\n')


def main(vanilla_path, modded_path):
    raw, van = lines_of(vanilla_path)
    _, mod = lines_of(modded_path)
    a = next(i for i, l in enumerate(van) if l.startswith(START))
    b = next(i for i, l in enumerate(mod) if l.startswith(START))
    assert van[:a] == mod[:b], 'changes outside the SceneRain block are not supported'
    ops = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, van[a:], mod[b:], autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        ops.append({'at': i1, 'remove': i2 - i1, 'insert': mod[b + j1:b + j2]})
    patch = {
        'target': 'Shaders/HWScripts/CryFX/PostEffectsGame.cfx',
        'vanilla_sha256': hashlib.sha256(raw).hexdigest(),
        'anchor': START,
        'ops': ops,
    }
    json.dump(patch, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
    print('wrote %s: %d ops, %d inserted lines, %d removed lines' % (
        OUT, len(ops), sum(len(o['insert']) for o in ops), sum(o['remove'] for o in ops)))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
