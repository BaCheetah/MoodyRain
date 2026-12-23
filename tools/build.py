"""Build MoodyRain from your own KCD2 installation.

  python -I tools/build.py --game "<KCD2 folder>" --modtools "<KCD2 Mod Tools folder>" [--from-work] [--variant NAME]

Steps
  1. reads PostEffectsGame.cfx from your game's Shaders.pak
  2. applies src/shader/SceneRain.patch.json (refuses if your game version differs)
     --from-work instead takes work/PostEffectsGame.cfx (dev: build before regenerating the patch)
  3. compiles posteffectsgame.cfxb with the official ShaderCacheGen (required: the game does not compile shaders
     itself, a pak without the cfxb shows the vanilla rain)
  4. writes dist/package/Engine/MoodyRain.pak and dist/MoodyRain-<version>.zip (ready for Nexus Mods)
  5. the same for every variant: NoFlyBy (the rain ignores your speed: MR_FLY_P 0, MR_MOVE_TILT 0) -> dist/package-NoFlyBy/,
     dist/MoodyRain-<version>-NoFlyBy.zip (Nexus optional file). --variant main / NoFlyBy builds only that one.

--game / --modtools default to the environment variables KCD2_GAME / KCD2_MODTOOLS.
The pipeline itself is tools/_moodykit/shader.py (generated from the MoodySuite toolkit).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _moodykit import shader  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = shader.ShaderMod(ROOT, 'MoodyRain', 'MR',
                       cfx='Shaders/HWScripts/CryFX/PostEffectsGame.cfx',
                       cfxb='Shaders/Cache/D3D12/posteffectsgame.cfxb',
                       patch='src/shader/SceneRain.patch.json',
                       variants={
                           'NoFlyBy': {'MR_FLY_P': '0.0f', 'MR_MOVE_TILT': '0.0f'},
                           # for slow cards (FINDINGS "Lite on 1.5.0"): fewer drop layers, no rain shadow, no curtains
                           'Lite': {'MR_GRIDS': '2.0f', 'MR_CELLS': '2.0f', 'MR_SEC_EDGE': '0.45f', 'MR_SHADOW': '0.0f',
                                    'MR_OCC_TAPS': '1.0f', 'MR_CURTAIN': '0.0f'}})

# names the other tools (tuner.py, build_dev.py) use
CFX, CFXB, PKG, DIST, PAK_NAME = MOD.cfx, MOD.cfxb, MOD.pkg, MOD.dist, MOD.pak_name
read_pak, game_running = shader.read_pak, shader.game_running
apply_patch, vanilla_cfx, modded_cfx, compile_cfxb = MOD.apply_patch, MOD.vanilla_cfx, MOD.modded_cfx, MOD.compile_cfxb

if __name__ == '__main__':
    MOD.main_build(__doc__)
