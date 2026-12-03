"""Dev build with tunable look values (never released).

The MoodyRain look values live in one #define block of the shader ("MoodyRain: tuning begin/end"). The dev build
moves that block into Shaders/HWScripts/CryFX/MoodyRainTuning.cfi, keeps the tuned values in a LOOSE copy of it next to
the game and compiles them in (the game does not compile shaders itself: edit, rebuild, restart the game).

  python -I tools/build_dev.py [--game <game>] [--modtools <KCD2Mod>] [--reset] [--set MR_X=v ...] [--no-install]
      builds dist/dev/Engine/MoodyRain.pak (cfx + cfi + cfxb + cfib compiled with the current tuning values) and
      installs it and the loose MoodyRainTuning.cfi (an existing loose file is kept, merged with the current block and
      compiled in unless --reset). Close the game first, restart it afterwards.

  python -I tools/build_dev.py --adopt "<game>/Engine/Shaders/HWScripts/CryFX/MoodyRainTuning.cfi"
      copies the #define values of a tuned .cfi back into src/shader/SceneRain.patch.json (release values; MR_DEBUG_VIEW
      excluded) and into work/PostEffectsGame.cfx if it exists.

--game / --modtools default to the environment variables KCD2_GAME / KCD2_MODTOOLS.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

MOD = build.MOD
ROOT, PATCH = build.ROOT, MOD.patch_path
CFI, CFIB, DEFINE, DEV_ONLY = MOD.cfi, MOD.cfib, MOD.define, MOD.dev_only
split_tuning, merge_tuning, read_values, adopt = MOD.split_tuning, MOD.merge_tuning, MOD.read_values, MOD.adopt

if __name__ == '__main__':
    MOD.main_dev(__doc__)
