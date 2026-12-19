"""MoodyRain Tuner: sliders for the dev tuning values + one-click dev build (never released).

  python -I tools/tuner.py [--game "<KCD2>"] [--modtools "<KCD2Mod>"]
  --game and --modtools default to the environment variables KCD2_GAME and KCD2_MODTOOLS.

Edits the loose <game>/Engine/Shaders/HWScripts/CryFX/MoodyRainTuning.cfi and runs tools/build_dev.py, which compiles
the values into the dev pak and installs it. Close the game before building (the pak is locked while it runs).
"""
import argparse
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import build_dev  # noqa: E402

# folders: --game / --modtools, else the environment variables (set once with setx, see CLAUDE.md)
GAME_ENV, MODTOOLS_ENV = 'KCD2_GAME', 'KCD2_MODTOOLS'
BUILD_DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_dev.py')
BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.py')
GAME_EXE = 'KingdomCome.exe'

# slider ranges (min, max); values typed into the box may go beyond, the slider then widens
RANGES = {
    'MR_DAY_LOG2_NIGHT': (-16, -6), 'MR_DAY_LOG2_DAY': (-12, -2),
    'MR_FADE_INTENSITY': (0.05, 2), 'MR_HEAVY_DRIZZLE': (0.05, 2), 'MR_HEAVY_RAIN': (0.2, 4), 'MR_HEAVY_DOWNPOUR': (2, 16),
    **{'MR_%s_%s' % (k, w): (0, 2) for k in ('DENS', 'SIZE', 'LEN', 'ALPHA')
       for w in ('DRIZZLE', 'RAIN', 'MODERATE', 'STRONG', 'DOWNPOUR')},
    'MR_HEAVY_MODERATE': (0.5, 8), 'MR_HEAVY_STRONG': (1, 12), 'MR_STEP_SHARP': (0, 1),
    'MR_LONG_LIGHT': (0, 1), 'MR_LONG_MODERATE': (0, 1), 'MR_LONG_STRONG': (0, 1), 'MR_LONG_NIGHT': (0, 1),
    'MR_WIND_RAIN': (0, 1),
    'MR_CORE_BRIGHT': (0, 2), 'MR_RIM_BRIGHT': (0, 2), 'MR_LIT_BASE': (0, 6),
    'MR_ALPHA_MASTER': (0, 2), 'MR_DROP_STRENGTH': (0, 6), 'MR_LONG_P': (0, 0.1), 'MR_FLY_P': (0, 0.5),
    'MR_FLY_START': (0, 20), 'MR_FLY_FULL': (2, 30), 'MR_FLY_CURVE': (0.5, 4),
    'MR_MOVE_TILT': (0, 1), 'MR_MOVE_START': (0, 20), 'MR_MOVE_FULL': (2, 30),
    'MR_LIT_THRESHOLD': (0, 5), 'MR_LIT_RANGE': (0.5, 10), 'MR_LIT_GAIN': (0, 8),
    'MR_LIT_SKY_DIM': (0, 1), 'MR_LIT_AMB_NIGHT': (0, 3), 'MR_LIT_AMB_DAY': (0, 3),
    'MR_LIT_ALPHA_NIGHT': (0, 1), 'MR_LIT_ALPHA_DAY': (0, 1), 'MR_LIT_ALPHA_MAX': (0, 1),
    'MR_BRIGHT_MASTER': (0, 3), 'MR_DEBUG_VIEW': (0, 11),
    'MR_LIGHT_MODE': (0, 1), 'MR_ADD_SKY': (0, 3), 'MR_ADD_EPS': (0.005, 0.2), 'MR_ADD_GAIN': (0, 3), 'MR_SPLIT': (0, 2), 'MR_NEAR_EVEN': (0, 1), 'MR_ADD_UNIT': (0, 1), 'MR_ADD_ILLUM_REF': (10, 80), 'MR_ADD_HAZE': (0, 3), 'MR_ADD_BLOOM': (0, 1), 'MR_ADD_BLOOM_T': (0, 10), 'MR_LAMP_GAIN': (0, 12), 'MR_OPT_SLOT': (0, 1), 'MR_OPT_HASH': (0, 1), 'MR_OPT_NOISE': (0, 1), 'MR_SEC_EDGE': (0.3, 0.49), 'MR_GRIDS': (1, 4), 'MR_CELLS': (2, 3), 'MR_OCC_TAPS': (1, 5), 'MR_RULER': (0, 1), 'MR_DROP_FAR': (3, 1000000), 'MR_BOW': (0, 8), 'MR_BOW_SECOND': (0, 1), 'MR_BOW_INNER': (0, 0.3), 'MR_BOW_NEAR': (0, 100), 'MR_BOW_DIR': (0, 1), 'MR_LAMP_WARM': (1, 5), 'MR_LAMP_CAP': (4, 64), 'MR_LAMP_GOLD': (0, 0.8), 'MR_ADD_HAZE_NIGHT': (0, 1), 'MR_ADD_AMAX': (0.05, 1), 'MR_ADD_GAIN_NIGHT': (0.5, 3), 'MR_LIT_SKYLIGHT': (0, 2),
    'MR_ATTEN_LEVEL': (0, 1.5), 'MR_TOP_FADE': (0.02, 1), 'MR_OCC_ERODE': (0, 4),
    'MR_WIND_SPEED_BASE': (0, 8), 'MR_WIND_REF': (2, 30), 'MR_WIND_TILT': (0, 2), 'MR_WIND_DRIZZLE': (0, 1), 'MR_WIND_MAX_TAN': (0.3, 3),
    'MR_WIND_ENGINE_RWS': (5, 60),
    'MR_GUST_AMP': (0, 1), 'MR_GUST_PERIOD': (1, 20), 'MR_ANGLE_SPREAD': (0, 0.6),
    'MR_CURTAIN': (0, 1), 'MR_CURTAIN_SIZE': (1, 20), 'MR_CURTAIN_SPEED': (0, 10), 'MR_VEIL': (0, 1),
    'MR_SKY_LIFT': (0, 2), 'MR_SKY_ALPHA': (0, 1), 'MR_SKY_FOG_DIST': (0, 8000),
    'MR_SHADOW': (0, 1), 'MR_SHADOW_LEN': (0.5, 8), 'MR_SHADOW_THICK': (0.2, 5),
    'MR_NEAR_BOOST': (0, 1), 'MR_SPEED_LOW': (0.2, 1), 'MR_CURTAIN_LOW': (0, 1), 'MR_SKIP_EMPTY': (0, 1),
}

# hover help: what the value does and which way it pushes the look
_N, _T = 'at night', 'by day'
HELP = {
    'MR_DAY_LOG2_NIGHT': 'Where "night" ends: log2 of the mean scene brightness up to which the full night values apply.\n'
                         'Measured in rain: night ≈ −12.3 · dusk/forest −11.8 … −9.4 · rainy day −7.8 … −6.5.\n'
                         '↑ higher: brighter scenes (dusk, forest) still get the night look.',
    'MR_DAY_LOG2_DAY': 'Where "day" begins: from this brightness on the full day values apply, blended in between.\n'
                       '↓ lower: the day look starts already at dusk.\n'
                       '↑ higher: even a rainy day keeps part of the night look.',
    'MR_FADE_INTENSITY': 'Fade-out: below this rain strength (engine factor) the rain thins out and fades away.\n'
                         '↑ higher: the rain disappears earlier (before the rain sound).\n'
                         '↓ lower: the rain stays full until shortly before the end and then stops more abruptly.',
    'MR_HEAVY_DRIZZLE': 'Rain strength that counts as "drizzle". Below it the *_DRIZZLE values apply fully.\n'
                        'Value = 8 × rain intensity. Drawn from ≈ 0.16 · MoodyWeather drizzle 0.12–0.24 ·\n'
                        'light rain ≈ 0.8 · rain 4–5.7 · downpour ≈ 8.\n'
                        '↑ higher: light rain also looks like drizzle.',
    'MR_HEAVY_RAIN': 'Middle anchor: rain strength for "light rain" (*_RAIN values). Between the three anchors the\n'
                     'blend is logarithmic, so the top end can change without moving drizzle.\n'
                     'Default 0.8 (= intensity 0.1).',
    'MR_HEAVY_DOWNPOUR': 'Rain strength from which the full downpour values (*_DOWNPOUR) apply. Logarithmic in between.\n'
                         '↓ lower: normal rain (4–5) already looks like a downpour.',
    'MR_DENS_DRIZZLE': 'Drop density in drizzle (1 = base density, about one drop in every third cell).\n'
                       'Between the anchors the density grows geometrically (same factor per doubling of the rain strength).\n'
                       '↑ more drops · ↓ sparser. Full from ≈ 3 (every cell taken).',
    'MR_DENS_RAIN': 'Drop density in light rain (anchor MR_HEAVY_RAIN).\n↑ more drops · ↓ sparser.',
    'MR_HEAVY_MODERATE': 'Rain strength of the "moderate" level (*_MODERATE values), between light rain and strong.\nThe five levels sit where the game\'s rain sound changes its layers, so a step you hear\nis a step you see. Value = 8 x rain intensity.',
    'MR_HEAVY_STRONG': 'Rain strength of the "strong" level (*_STRONG values), between moderate and downpour.\nValue = 8 x rain intensity.',
    'MR_STEP_SHARP': 'How step-like the change between two levels is.\n0 = even blend between the levels, 1 = the look holds near a level and changes in between.',
    'MR_DENS_MODERATE': 'Drop density in moderate rain.\n↑ more drops · ↓ sparser.',
    'MR_DENS_STRONG': 'Drop density in strong rain.\n↑ more drops · ↓ sparser.',
    'MR_SIZE_MODERATE': 'Drop size in moderate rain.\n↑ more thick, bright drops · ↓ finer.',
    'MR_SIZE_STRONG': 'Drop size in strong rain.\n↑ more thick, bright drops · ↓ finer.',
    'MR_LEN_MODERATE': 'Streak length in moderate rain.\n↑ long threads · ↓ short strokes.',
    'MR_LEN_STRONG': 'Streak length in strong rain.\n↑ long threads · ↓ short strokes.',
    'MR_ALPHA_MODERATE': 'Opacity factor in moderate rain.\n↑ more visible · ↓ more transparent.',
    'MR_ALPHA_STRONG': 'Opacity factor in strong rain.\n↑ more visible · ↓ more transparent.',
    'MR_LONG_LIGHT': 'Long highlight streaks in drizzle and light rain, as a share of MR_LONG_P.\n↑ more · ↓ fewer.',
    'MR_LONG_MODERATE': 'Long highlight streaks in moderate rain, as a share of MR_LONG_P.\n↑ more · ↓ fewer.',
    'MR_LONG_STRONG': 'Long highlight streaks in strong rain, as a share of MR_LONG_P (downpour = 1).\n↑ more · ↓ fewer.',
    'MR_LONG_NIGHT': 'Long highlight streaks at night, as a share of the day amount.\n0 = none at night · ↑ more at night.',
    'MR_NEAR_BOOST': 'Near drops: the nearest rain layer gets bigger, longer drops from strong rain on.\n'
                     '0 = off · ↑ heavier near drops in strong rain and downpours.',
    'MR_SPEED_LOW': 'Speed tiers: share of the fall-speed range light rain uses (it grows to all of it at the '
                    'downpour; the drop count stays).\n1 = off · ↓ light rain falls slower.',
    'MR_CURTAIN_LOW': 'Curtain strength in light rain, as a share of MR_CURTAIN (full at the downpour).\n'
                      '1 = same bands at every level · ↓ light rain more even, bands mark heavy rain.',
    'MR_SKIP_EMPTY': 'Skip the lighting of pixels without a drop (same picture, less GPU work).\n1 = on · 0 = off.',
    'MR_WIND_RAIN': 'Wind: share of the extra slant in light rain; it rises to the full slant at the downpour.\n1 = full slant from light rain on · ↓ heavier rain leans more than light rain.',
    'MR_DENS_DOWNPOUR': 'Drop density in a downpour (1 = base density).\n↑ more drops · ↓ sparser.',
    'MR_SIZE_RAIN': 'Drop size in light rain.\n↑ more thick, bright drops · ↓ finer.',
    'MR_LEN_RAIN': 'Streak length in light rain.\n↑ long threads · ↓ short strokes.',
    'MR_ALPHA_RAIN': 'Opacity factor in light rain.\n↑ more visible · ↓ more transparent.',
    'MR_SIZE_DRIZZLE': 'Drop size in drizzle: scales width, length and brightness of the single drops.\n'
                       '↓ finer, gentler drizzle · ↑ more large drops (capped per drop).',
    'MR_SIZE_DOWNPOUR': 'Drop size in a downpour.\n↑ more thick, bright drops · ↓ finer.',
    'MR_LEN_DRIZZLE': 'Streak length (motion blur) in drizzle. Drizzle falls slower → shorter.\n'
                      '↑ longer threads · ↓ more like dots.',
    'MR_LEN_DOWNPOUR': 'Streak length in a downpour.\n↑ long threads · ↓ short strokes.',
    'MR_ALPHA_DRIZZLE': 'Opacity factor in drizzle (on top of the look values).\n↑ more visible · ↓ more transparent.',
    'MR_ALPHA_DOWNPOUR': 'Opacity factor in a downpour.\n↑ more visible · ↓ more transparent.',
    'MR_DROP_STRENGTH': 'Base strength (coverage) of the normal drops, before all other factors.\n'
                        'Works like "Alpha master", but not on the fly-by drops.\n'
                        '↑ stronger drops (very high values make them hard and fully opaque).',
    'MR_ATTEN_LEVEL': 'Drop opacity over the height of the rain cylinders, independent of the view angle.\n'
                      'Vanilla blended linearly (bottom 1, eye level 0.5, top 0) → looking up made the drops vanish.\n'
                      '↑ stronger at every angle · ↓ more transparent.',
    'MR_TOP_FADE': 'Share of the cylinder height over which the drops fade out towards the top edge.\n'
                   '↓ small: full rain even looking steeply up, the edge can become visible.\n'
                   '↑ 1 = old vanilla gradient (thinner and thinner upwards).',
    'MR_OCC_ERODE': 'Rain occlusion (roofs, walls): shrinks the "free" area of the coarse occlusion map by this many\n'
                    'of its texels. Against rain running onto walls around windows/doors inside houses.\n'
                    '0 = vanilla · ↑ less overhang, but the rain ends a little before window and roof edges.',
    'MR_LONG_P': 'Share of rare long glint streaks (3–5× longer, a bit brighter). 0.015 = 1.5 % of the drops.\n'
                 'Only by day, full in a downpour, 30 % in drizzle. 0 = none.',
    'MR_FLY_P': 'Fly-by drops when running/galloping (they stream towards the camera from the direction of travel).\n'
                '↑ more (at full speed) · 0 = off. Only from MR_FLY_START on.',
    'MR_FLY_START': 'Speed at which fly-by drops begin (camera distance per frame × 100, depends on the real,\n'
                    'not generated fps). Read it with MR_DEBUG_VIEW 1, first number of the second row.\n'
                    'Set it between trot and gallop I. ↑ only at higher speed.',
    'MR_FLY_FULL': 'Speed at which the fly-by drops are fully there (about gallop II).\n'
                   '↓ full strength already at a slower gallop.',
    'MR_FLY_CURVE': 'Count curve between start and full: 1 = even, 2 = very few just above the start,\n'
                    'many only near full speed. ↑ even fewer at gallop I.',
    'MR_MOVE_TILT': 'Motion slant: the falling drops lean towards you when you ride fast (tangent of the slant at full\n'
                    'speed, 0.5 = about 27°). Replaces the fly-by drops. ↑ more slant · 0 = off.',
    'MR_MOVE_START': 'Speed at which the slant begins (camera distance per frame × 100, depends on the real fps;\n'
                     'at ~80 fps: trot about 4.4, gallop about 8). ↑ only at higher speed.',
    'MR_MOVE_FULL': 'Speed at which the slant is fully there.\n↓ full slant already at a slower gallop.',
    'MR_CORE_BRIGHT': 'Brightness of the drop centre (lens effect: light from above in the core).\n'
                      '↑ brighter, glossier core · 1 = flat.',
    'MR_RIM_BRIGHT': 'Brightness of the drop rim.\n↓ darker rim → more outline and depth · 1 = flat.',
    'MR_LIT_THRESHOLD': 'Light-driven: from which brightness (relative to the screen average) a drop counts as "lit".\n'
                        '1 = as bright as the average, 2 = twice as bright (fire, lantern, lightning, bright sky).\n'
                        '↓ lower: more rain is highlighted · ↑ only at real light sources.\n'
                        'With MR_DEBUG_VIEW 1 the first number top left shows this value at the crosshair.',
    'MR_LIT_RANGE': 'Light-driven: how much brighter than the threshold it must be until a drop is fully lit.\n'
                    '↓ smaller: hard transition, little light is enough · ↑ larger: softer, slower rise.',
    'MR_LIT_GAIN': 'Light-driven: extra brightness of lit drops (× local light).\n'
                   '↑ drops at fires, lanterns and in lightning light up more.',
    'MR_LIT_BASE': 'Light-driven: base brightness of every drop = local light × this value, in units of the '
                   'screen brightness (like the flat look that was visible).\n'
                   '↑ brighter drops everywhere (dark corners stay dark) · ↓ darker, greyish drops.',
    'MR_LIT_SKY_DIM': 'Light-driven: how much drops in front of the sky do not count as "lit" '
                      '(the bright overcast sky is background, not a light source).\n'
                      '0 = the sky counts as light (bright threads against the sky) · 1 = never highlighted against the sky.',
    'MR_LIT_AMB_NIGHT': 'Light-driven, %s: base brightening from the mean scene brightness.\n'
                        '↑ the rain becomes a bit visible even without light.' % _N,
    'MR_LIT_AMB_DAY': 'Light-driven, %s: base brightening from the mean scene brightness.\n'
                      '↑ the rain becomes a bit visible even without light.' % _T,
    'MR_LIT_ALPHA_NIGHT': 'Light-driven, %s: opacity of unlit drops.\n↑ more rain in the dark.' % _N,
    'MR_LIT_ALPHA_DAY': 'Light-driven, %s: opacity of unlit drops.\n↑ more rain by day.' % _T,
    'MR_LIT_ALPHA_MAX': 'Light-driven: opacity of fully lit drops (at a fire, in lightning).\n'
                        '↑ the rain in the light cone gets stronger.',
    'MR_LIT_SKYLIGHT': 'Light-driven: drop brightness from the sky light (share of the estimated sky brightness). '
                       'This is the look seen against the trees below when looking up, now independent of the '
                       'view direction.\n'
                       '↑ brighter, silvery drops against dark objects · ↓ subtler. Barely visible against the sky itself.',
    'MR_ALPHA_MASTER': 'Overall opacity, acts on everything. 0 = no rain, 1 = as tuned.\n'
                       'Good for a quick "more or less rain" comparison.',
    'MR_DEBUG_VIEW': 'Debug view: 1 = crosshair in the screen centre and two rows of numbers top left (0 = off); '
                     '7 = meter bars top left (sky share, exposure, illuminance, sky estimate, drop light, mode).\n'
                     'Row 1 (green): sky share of the screen (0–1) · estimated sky brightness ×1000 '
                     '(should stay similar looking up and straight ahead) · light at the crosshair relative to the '
                     'screen average · day (0–1).\n'
                     'Row 2: fly-by speed (for MR_FLY_START/FULL) · bloom average/avgLum · '
                     'avgLum×1000 · rain strength.',
    'MR_BRIGHT_MASTER': 'Overall drop brightness, acts on everything.\n'
                        '↓ darker, subtler drops · ↑ brighter. Does not change the opacity.',
    'MR_WIND_SPEED_BASE': 'Wind estimate: the engine fall speed without intensity and wind (m/s; engine: 4).\n'
                          'Only change it if the engine value changes.',
    'MR_WIND_REF': 'Wind (m/s) that gives a 45° extra slant at MR_WIND_TILT 1.\n'
                   '↓ the rain leans more at the same wind · ↑ less.',
    'MR_WIND_TILT': 'Extra slant with the real wind, on top of the engine tilt. 0 = engine only.\n'
                    '↑ the rain leans more into the wind.',
    'MR_GUST_AMP': 'Gusts: slow swing of the whole slant (share of the slant). 0 = steady.\n'
                   '↑ stronger swings.',
    'MR_GUST_PERIOD': 'Gusts: seconds per swing.\n↓ faster, nervous gusts · ↑ slow drift.',
    'MR_ANGLE_SPREAD': 'Angle spread: each column grid and rain layer gets its own slant, ± this share of the '
                       'total slant. 0 = all streaks parallel.\n↑ more varied, less ruled-looking rain.',
    'MR_CURTAIN': 'Curtains: bright and dim bands drifting through the rain. 0 = off.\n↑ stronger bands.',
    'MR_CURTAIN_SIZE': 'Curtains: band size in metres.\n↓ fine flicker · ↑ broad sheets.',
    'MR_CURTAIN_SPEED': 'Curtains: drift speed in m/s.\n↑ the bands move faster with the wind.',
    'MR_VEIL': 'Veil: faint even haze of rain on the far layers, growing with the rain intensity. 0 = off.\n'
               '↑ denser haze.',
    'MR_WIND_ENGINE_RWS': 'Wind: the engine default of wh_env_RainWindStrength (30). The extra slant reads the wind '
                          'from the engine tilt, so a weather mod that changes the cvar moves the whole slant. '
                          'Leave at 30.\n↓ more slant · ↑ less slant.',
    'MR_WIND_DRIZZLE': 'Wind: share of the extra slant in drizzle; it rises to the full slant at light rain.\n'
                       '↓ drizzle falls steeper · 1 = same slant as rain.',
    'MR_WIND_MAX_TAN': 'Wind: soft limit of the total slant (tan, 1 = 45°). Small slants stay, the strongest '
                       'are pulled in.\n↓ flatter cap · ↑ almost no limit.',
    'MR_SKY_LIFT': 'Sky backdrop: drops in front of the sky are never darker than this many times the estimated sky '
                   'brightness. 0 = off (dark, dirty streaks against the sky).\n↓ drops vanish against the sky · '
                   '↑ light streaks against the sky.',
    'MR_SKY_FOG_DIST': 'Sky backdrop over distance (metres): far hills in the rain haze are nearly as bright as the '
                       'sky, so the backdrop also lifts drops in front of them, weight 1 - exp(-distance / this). '
                       '0 = only the sky itself (up to 1.3.0: drops changed colour at the hill silhouette).\n'
                       'Debug view row 5: depth at the crosshair (km), far plane (km), weight at the crosshair.\n'
                       '↓ nearer terrain counts as backdrop too · ↑ only the farthest hills.',
    'MR_LIGHT_MODE': 'Light model of the drops. 0 = blended over the background, sky light estimated from the '
                     'screen (with the sky backdrop). 1 = light only: a drop only adds light, never darkens what '
                     'is behind it, and its colour follows the exposure alone (no sky estimate): steady while '
                     'the camera turns or tilts.',
    'MR_ADD_SKY': 'Light only: sky light of the drops as a share of the exposure.\n↑ brighter drops everywhere.',
    'MR_ADD_EPS': 'Light only: largest opacity a drop keeps (it darkens the background by at most this much).\n'
                  '↓ purer "adds light" · ↑ closer to blending.',
    'MR_ADD_GAIN': 'Light only: strength of the added light (1 = the colour of the blended model).\n↑ stronger drops.',
    'MR_NEAR_EVEN': 'Near drops: share of the streak length spread taken from each drop instead of its column '
                    '(0 = by column: a fast column draws long streaks at the same place again and again, '
                    '"threads" with MR_NEAR_BOOST).\n↑ evener near rain.',
    'MR_ADD_UNIT': 'Light only: what the drop brightness follows. 0 = the average screen luminance, 1 = the '
                   'illuminance the game exposes for (the drops keep one screen brightness while turning).',
    'MR_ADD_ILLUM_REF': 'Light only, MR_ADD_UNIT 1: illuminance / luminance of a typical view (43 looking at a '
                        'treeline in rain).\n↑ darker drops · ↓ brighter.',
    'MR_ADD_HAZE': 'Light only: strength of the drops in front of the sky and the far haze, share of their strength '
                   'in front of walls (per pixel from its depth, MR_SKY_FOG_DIST).\n↓ subtler against the sky · '
                   'above 1 stronger there (below 1 no rain shows against a bright sky).',
    'MR_ADD_BLOOM': 'Light only: weight of the local light from the bloom texture (lamps, fire, but also the glow of '
                    'the sky below every roof and crown edge).\n0 = every drop lit alike, no bright band at edges.',
    'MR_ADD_BLOOM_T': 'Light only, MR_ADD_BLOOM above 0: only bloom above this multiple of the screen mean lights a '
                      'drop. 0 = all of it.',
    'MR_LAMP_GAIN': 'Light only: warm light of lamps, fire and windows on the drops.\n0 = off; higher = drops near a '
                    'lamp glow more.',
    'MR_LAMP_WARM': 'Light only: how much redder than green / blue a light must be to count as a lamp.\nLower = more '
                    'of the window light, but a red sky may light roof edges again; higher = only deep orange fire.',
    'MR_LAMP_CAP': 'Light only: soft cap of the lamp light (a drop without a lamp has about 2).',
    'MR_OPT_SLOT': 'Cost: 1 = skip the second sector of a pixel where its blend weight is 0 (same picture, ~a third '
                   'less drop work).',
    'MR_OPT_HASH': 'Cost: 1 = the random values of a drop come from 3 hashes instead of 9 (same statistics, another '
                   'drop pattern; much cheaper on GTX 10xx cards).',
    'MR_OPT_NOISE': 'Cost: 1 = the smooth noises (depth fade, curtains) use a one-multiply hash.',
    'MR_SEC_EDGE': 'Cost: width of the blend between the 32 rain sectors. 0.3 = wide (today), higher = narrower and '
                   'cheaper; sector borders may show.',
    'MR_GRIDS': 'Cost: column grids per sector (4 = today). Fewer = cheaper; the drop count is kept.',
    'MR_CELLS': 'Cost: cells tested per column (3 = today). 2 cuts the longest streaks.',
    'MR_OCC_TAPS': 'Cost: taps of the occlusion map (5 = cross, 1 = centre only: rain may leak around windows).',
    'MR_RULER': 'Dev: 1 = no drops at all (measures the cost of everything else).',
    'MR_DROP_FAR': 'Cost: layers farther than this (metres) draw no drops, only the veil (MR_VEIL).',
    'MR_BOW': 'Experiment: rainbow in sunlit rain, 40-42 deg around the point opposite the sun.\n0 = off; higher = '
              'stronger bow.',
    'MR_BOW_SECOND': 'Rainbow: share of the fainter secondary bow (50-53 deg, colours reversed).',
    'MR_BOW_INNER': 'Rainbow: brighter glow inside the main bow.',
    'MR_BOW_DIR': 'Rainbow: 1 = view direction from the screen position (right for every rain layer), 0 = from the rain '
                  'cylinder.',
    'MR_BOW_NEAR': 'Rainbow: the bow fades in over this distance of the rain layer (metres); the nearest layers put it '
                   'in the wrong place.',
    'MR_LAMP_GOLD': 'Light only: least green in the lamp light. 0.35 = orange, higher = more yellow.',
    'MR_ADD_HAZE_NIGHT': 'Light only: how much of the sky weight (MR_ADD_HAZE) stays at night. 0 = none: drops in '
                         'front of the night sky are as strong as in front of walls.',
    'MR_ADD_AMAX': 'Light only: cap on the opacity that sets how much light a drop adds (1 = no cap). Big near '
                   'drops otherwise add so much light that they read as snow.\n↓ calmer big drops.',
    'MR_ADD_GAIN_NIGHT': 'Light only: strength of the drops at night, factor on MR_ADD_GAIN (1 = as by day).\n'
                         '↑ more visible night rain.',
    'MR_SPLIT': 'Dev A/B: 1 = left half of the screen drawn with light model 0, right half with MR_LIGHT_MODE. '
                'Never adopted into the release.',
    'MR_SKY_ALPHA': 'Sky backdrop: opacity of the drops in front of the sky (share of their normal opacity).\n'
                    '↓ subtler against the sky.',
    'MR_SHADOW': 'Rain shadow: drops below or behind a roof or wall that is on screen fade out (screen-space test '
                 'along the slanted rain). 0 = off.\n↑ stronger shelter.',
    'MR_SHADOW_LEN': 'Rain shadow: how far up the rain axis the test looks, in metres.\n↑ catches higher roofs, '
                     'but also tree canopies.',
    'MR_SHADOW_THICK': 'Rain shadow: thickness of a roof or wall in metres; surfaces further in front are '
                       'ignored.\n↓ fewer false shadows from objects in front · ↑ catches thicker walls.',
}

# soft rainy palette
BG, CARD, CARD2, INK, MUTED = '#eef3fb', '#ffffff', '#f6f9fe', '#2d3a55', '#8592ad'
ACCENT, ACCENT_DARK, CHANGED, OK, WARN = '#6c9eff', '#4d7fe0', '#fff4d6', '#3fb68b', '#ef7d7d'
FONT = 'Segoe UI'


def parse_value(token):
    return float(token.strip('()').rstrip('fF'))


def format_value(v):
    s = ('%.5f' % v).rstrip('0')
    s = s + '0' if s.endswith('.') else s
    s += 'f'
    return '(%s)' % s if v < 0 else s


def parse_cfi(text):
    """-> list of ('section', text) / ('define', name, value) in file order."""
    items = []
    for line in text.replace('\r\n', '\n').split('\n')[2:]:   # first two lines: file header
        s = line.strip()
        m = build_dev.DEFINE.match(s)
        if m:
            items.append(('define', m.group(2), parse_value(m.group(3))))
        elif s.startswith('//'):
            items.append(('section', s.lstrip('/ ').strip()))
    return items


def write_values(text, values):
    nl = '\r\n' if '\r\n' in text else '\n'
    out = []
    for line in text.replace('\r\n', '\n').split('\n'):
        m = build_dev.DEFINE.match(line.strip())
        if m and m.group(2) in values:
            line = m.group(1) + format_value(values[m.group(2)]) + m.group(4)
        out.append(line)
    return nl.join(out)


def pretty(name):
    return name[3:].replace('_', ' ').lower().capitalize()


class Tooltip:
    """Help bubble shown after a short hover over any of the given widgets."""
    DELAY = 350

    def __init__(self, widgets, title, text):
        self.title, self.text, self.tip, self.job = title, text, None, None
        for w in widgets:
            w.bind('<Enter>', self.schedule, add='+')
            w.bind('<Leave>', self.hide, add='+')
            w.bind('<ButtonPress>', self.hide, add='+')

    def schedule(self, e):
        self.cancel()
        self.job = (e.widget, e.widget.after(self.DELAY, lambda: self.show(e.widget)))

    def cancel(self):
        if self.job:
            self.job[0].after_cancel(self.job[1])
            self.job = None

    def show(self, widget):
        self.job = None
        if self.tip:
            return
        x = widget.winfo_pointerx() + 16
        y = widget.winfo_pointery() + 18
        self.tip = tw = tk.Toplevel(widget)
        tw.wm_overrideredirect(True)
        tw.attributes('-topmost', True)
        box = tk.Frame(tw, bg='#26304a', padx=12, pady=9)
        box.pack()
        tk.Label(box, text=self.title, bg='#26304a', fg='#9fc0ff', font=(FONT, 9, 'bold'), anchor='w',
                 justify='left').pack(fill='x')
        tk.Label(box, text=self.text, bg='#26304a', fg='#eef3ff', font=(FONT, 9), wraplength=420, anchor='w',
                 justify='left').pack(fill='x', pady=(3, 0))
        tw.update_idletasks()
        sw, sh = tw.winfo_screenwidth(), tw.winfo_screenheight()
        x = min(x, sw - tw.winfo_width() - 8)
        if y + tw.winfo_height() > sh - 8:
            y = widget.winfo_pointery() - tw.winfo_height() - 12
        tw.wm_geometry('+%d+%d' % (x, y))

    def hide(self, _=None):
        self.cancel()
        if self.tip:
            self.tip.destroy()
            self.tip = None


def game_running():
    try:
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq %s' % GAME_EXE, '/NH'], capture_output=True,
                             text=True, timeout=5, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
        return GAME_EXE.lower() in out.lower()
    except Exception:
        return False


class Row:
    def __init__(self, app, parent, name, value, release, shade):
        self.app, self.name, self.release = app, name, release
        lo, hi = RANGES.get(name, (min(0.0, 2 * value), max(1.0, 3 * abs(value))))
        self.var = tk.DoubleVar(value=value)
        self.txt = tk.StringVar(value=self.fmt(value))
        bg = CARD if shade else CARD2
        self.frame = tk.Frame(parent, bg=bg, padx=14, pady=5)
        self.frame.columnconfigure(1, weight=1)
        self.bg = bg
        self.label = tk.Label(self.frame, text=pretty(name), bg=bg, fg=INK, font=(FONT, 10), width=20, anchor='w')
        self.label.grid(row=0, column=0, sticky='w')
        self.scale = ttk.Scale(self.frame, from_=lo, to=hi, variable=self.var, command=self.on_slide,
                               style='Rain.Horizontal.TScale')
        self.scale.grid(row=0, column=1, sticky='ew', padx=10)
        self.entry = ttk.Entry(self.frame, textvariable=self.txt, width=10, justify='right', font=(FONT, 10))
        self.entry.grid(row=0, column=2)
        self.entry.bind('<Return>', self.on_entry)
        self.entry.bind('<FocusOut>', self.on_entry)
        self.hint = tk.Label(self.frame, text='release %s' % self.fmt(release), bg=bg, fg=MUTED, font=(FONT, 8),
                             width=14, anchor='w')
        self.hint.grid(row=0, column=3, padx=(10, 0))
        self.reset = tk.Label(self.frame, text='\u21ba', bg=bg, fg=ACCENT, font=(FONT, 12), cursor='hand2')
        self.reset.grid(row=0, column=4, padx=(4, 0))
        self.reset.bind('<Button-1>', lambda e: self.set(self.release))
        for w in (self.frame, self.label, self.hint):
            w.bind('<MouseWheel>', app.on_wheel)
        help_text = HELP.get(name, 'No description.')
        self.tooltip = Tooltip((self.label, self.hint), '%s   (release %s)' % (name, self.fmt(release)), help_text)
        self.label.configure(cursor='question_arrow')
        self.refresh()

    @staticmethod
    def fmt(v):
        return ('%.4f' % v).rstrip('0').rstrip('.') if abs(v) < 100 else '%.1f' % v

    def value(self):
        return round(self.var.get(), 5)

    def set(self, v):
        lo, hi = float(self.scale.cget('from')), float(self.scale.cget('to'))
        if v < lo:
            self.scale.configure(from_=v)
        if v > hi:
            self.scale.configure(to=v)
        self.var.set(v)
        self.txt.set(self.fmt(v))
        self.refresh()

    def on_slide(self, _=None):
        lo, hi = float(self.scale.cget('from')), float(self.scale.cget('to'))
        step = (hi - lo) / 500.0
        v = round(round(self.var.get() / step) * step, 5) if step else self.var.get()
        self.var.set(v)
        self.txt.set(self.fmt(v))
        self.refresh()

    def on_entry(self, _=None):
        try:
            self.set(float(self.txt.get().replace(',', '.').rstrip('fF')))
        except ValueError:
            self.txt.set(self.fmt(self.value()))

    def refresh(self):
        changed = abs(self.value() - self.app.saved.get(self.name, self.value())) > 1e-7
        bg = CHANGED if changed else self.bg
        for w in (self.frame, self.label, self.hint, self.reset):
            w.configure(bg=bg)
        self.hint.configure(fg=ACCENT_DARK if abs(self.value() - self.release) > 1e-7 else MUTED)
        self.app.update_dirty()


class App:
    def __init__(self, root, game, modtools):
        self.root, self.game, self.modtools = root, game, modtools
        self.cfi_path = os.path.join(game, 'Engine', *build_dev.CFI.split('/'))
        self.rows, self.saved, self.busy = {}, {}, False
        self.log_q = queue.Queue()

        self.load_release()

        root.title('MoodyRain Tuner')
        root.configure(bg=BG)
        root.geometry('980x860')
        root.minsize(760, 500)
        self.style()
        self.build_ui()
        self.load()
        self.poll_log()
        self.poll_game()

    def load_release(self):
        """Release values = the tuning block of the current SceneRain.patch.json (re-read after Adopt)."""
        cfx = build.apply_patch(build.read_pak(os.path.join(self.game, 'Engine', 'Shaders.pak'), build.CFX))
        self.release_text = build_dev.split_tuning(cfx)[1].decode('utf-8')
        self.release = {it[1]: it[2] for it in parse_cfi(self.release_text) if it[0] == 'define'}

    def style(self):
        s = ttk.Style(self.root)
        s.theme_use('clam')
        s.configure('Rain.Horizontal.TScale', troughcolor='#dfe8f8', background=ACCENT, bordercolor='#dfe8f8',
                    lightcolor=ACCENT, darkcolor=ACCENT_DARK, sliderthickness=16, gripcount=0)
        s.map('Rain.Horizontal.TScale', background=[('active', ACCENT_DARK)])
        s.configure('TEntry', fieldbackground='#f9fbff', bordercolor='#d3ddef', lightcolor='#d3ddef')
        s.configure('Vertical.TScrollbar', troughcolor=BG, background='#d3ddef', bordercolor=BG, arrowcolor=MUTED)

    def button(self, parent, text, cmd, primary=False):
        bg, fg = (ACCENT, 'white') if primary else ('#e1e9f8', INK)
        b = tk.Label(parent, text=text, bg=bg, fg=fg, font=(FONT, 10, 'bold' if primary else 'normal'),
                     padx=16, pady=8, cursor='hand2')
        b.bind('<Button-1>', lambda e: None if self.busy else cmd())
        b.bind('<Enter>', lambda e: b.configure(bg=ACCENT_DARK if primary else '#d3ddef'))
        b.bind('<Leave>', lambda e: b.configure(bg=bg))
        return b

    def build_ui(self):
        head = tk.Frame(self.root, bg=BG, padx=20, pady=14)
        head.pack(fill='x')
        tk.Label(head, text='\u2602  MoodyRain Tuner', bg=BG, fg=INK, font=(FONT, 18, 'bold')).pack(side='left')
        self.game_pill = tk.Label(head, text='', font=(FONT, 9, 'bold'), padx=10, pady=3)
        self.game_pill.pack(side='right')
        self.dirty_lbl = tk.Label(head, text='', bg=BG, fg=ACCENT_DARK, font=(FONT, 9))
        self.dirty_lbl.pack(side='right', padx=12)

        bar = tk.Frame(self.root, bg=BG, padx=20)
        bar.pack(fill='x')
        self.button(bar, '\U0001f327  Build & Install', self.do_build, primary=True).pack(side='left')
        self.button(bar, 'Save .cfi only', self.do_save).pack(side='left', padx=(8, 0))
        self.button(bar, 'Undo unsaved', self.load).pack(side='left', padx=(8, 0))
        self.button(bar, 'All release values', self.do_release).pack(side='left', padx=(8, 0))
        self.button(bar, '\u2713  Adopt & install release', self.do_adopt).pack(side='right')

        body = tk.Frame(self.root, bg=BG, padx=20, pady=12)
        body.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(body, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(body, orient='vertical', command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=BG)
        self.inner.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        win = self.canvas.create_window((0, 0), window=self.inner, anchor='nw')
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        for w in (self.canvas, self.inner):
            w.bind('<MouseWheel>', self.on_wheel)

        foot = tk.Frame(self.root, bg=BG, padx=20, pady=(0))
        foot.pack(fill='x', pady=(0, 14))
        self.status = tk.Label(foot, text='', bg=BG, fg=MUTED, font=(FONT, 9), anchor='w')
        self.status.pack(fill='x')
        self.log = tk.Text(foot, height=9, bg='#26304a', fg='#dce6ff', insertbackground='white', relief='flat',
                           font=('Consolas', 9), padx=10, pady=8, wrap='word')
        self.log.pack(fill='x', pady=(6, 0))
        self.log.tag_configure('err', foreground='#ff9d9d')
        self.log.tag_configure('ok', foreground='#8fe3bf')

    def on_wheel(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120), 'units')

    # ---- data
    def load(self):
        if os.path.exists(self.cfi_path):
            # current shader layout with the loose values (new MR_* values appear, removed ones go)
            self.text, added, dropped = build_dev.merge_tuning(self.release_text,
                                                               open(self.cfi_path, encoding='utf-8').read())
            src = 'loose %s' % self.cfi_path
            if added or dropped:
                src += '  (new: %s, removed: %s - written on the next save/build)' % (
                    ', '.join(added) or '-', ', '.join(dropped) or '-')
        else:
            self.text = self.release_text
            src = 'no loose .cfi yet - showing release values (Build creates it)'
        items = parse_cfi(self.text)
        self.saved = {it[1]: it[2] for it in items if it[0] == 'define'}
        for w in self.inner.winfo_children():
            w.destroy()
        self.rows = {}
        card, shade = None, True
        for it in items:
            if it[0] == 'section' or card is None:
                title = it[1] if it[0] == 'section' else 'Values'
                tk.Label(self.inner, text=title, bg=BG, fg=MUTED, font=(FONT, 9, 'bold'), anchor='w',
                         pady=4).pack(fill='x', pady=(10, 2))
                card = tk.Frame(self.inner, bg=CARD, highlightbackground='#dfe8f8', highlightthickness=1)
                card.pack(fill='x')
                shade = True
                if it[0] == 'section':
                    continue
            _, name, value = it
            row = Row(self, card, name, value, self.release.get(name, value), shade)
            row.frame.pack(fill='x')
            self.rows[name] = row
            shade = not shade
        self.set_status(src)
        self.update_dirty()

    def values(self):
        return {n: r.value() for n, r in self.rows.items()}

    def update_dirty(self):
        if not hasattr(self, 'dirty_lbl'):
            return
        n = sum(1 for k, v in self.values().items() if abs(v - self.saved.get(k, v)) > 1e-7) if self.rows else 0
        self.dirty_lbl.configure(text='%d unsaved change%s' % (n, '' if n == 1 else 's') if n else 'all saved')

    def save(self):
        self.text = write_values(self.text, self.values())
        os.makedirs(os.path.dirname(self.cfi_path), exist_ok=True)
        with open(self.cfi_path, 'w', encoding='utf-8', newline='') as f:
            f.write(self.text)
        self.saved = self.values()
        for r in self.rows.values():
            r.refresh()

    # ---- actions
    def do_save(self):
        self.save()
        self.set_status('saved %s' % self.cfi_path)
        self.write_log('saved .cfi - Build & Install to compile it in, then restart the game\n', 'ok')

    def do_release(self):
        for n, r in self.rows.items():
            r.set(self.release.get(n, r.value()))
        self.set_status('release values loaded - Build & Install to try them')

    def do_build(self):
        if game_running() and not messagebox.askokcancel(
                'Game is running', 'KCD2 is running, so the pak is locked and the install will fail.\n\n'
                'Close the game first, then press OK.'):
            return
        if game_running():
            return self.write_log('game still running - build cancelled\n', 'err')
        self.save()
        self.run([sys.executable, '-I', BUILD_DEV, '--game', self.game, '--modtools', self.modtools],
                 'Building dev pak (ShaderCacheGen, ~1 min)...')

    def do_adopt(self):
        """Values -> SceneRain.patch.json, then build the release pak (build.py) and install it in the game."""
        if not messagebox.askyesno(
                'Adopt into patch', 'Write the current values into src/shader/SceneRain.patch.json (the release '
                'shader), build the release pak and install it in the game?\n\n'
                'The game then runs the release version (the dev pak is replaced).'):
            return
        if game_running():
            return messagebox.showwarning('Game is running', 'Close KCD2 first: the pak is locked while it runs.')
        self.save()
        self.run([[sys.executable, '-I', BUILD_DEV, '--adopt', self.cfi_path],
                  [sys.executable, '-I', BUILD, '--game', self.game, '--modtools', self.modtools, '--variant', 'main'],
                  self.install_release],
                 'Adopting values, building and installing the release pak (~1 min)...',
                 on_success=self.after_adopt)

    def install_release(self):
        src = os.path.join(build.PKG, 'Engine', 'MoodyRain.pak')
        dst = os.path.join(self.game, 'Engine', 'MoodyRain.pak')
        shutil.copyfile(src, dst)
        lines = ['- installed release pak %s\n' % dst]
        cfg = open(os.path.join(self.game, 'Data', 'pak.cfg'), encoding='utf-8', errors='replace').read()
        if 'engine\\moodyrain.pak' not in cfg.lower():
            lines.append('WARNING: Data\\pak.cfg has no line engine\\MoodyRain.pak - the game will not load it\n')
        return lines

    def after_adopt(self):
        self.load_release()
        self.load()
        self.set_status('release pak installed with the adopted values - start the game')

    def run(self, steps, msg, on_success=None):
        """Run steps in order (command lists or Python callables returning log lines); stop at the first failure."""
        if isinstance(steps[0], str):
            steps = [steps]
        self.busy = True
        self.set_status(msg)

        def work():
            code = 0
            for step in steps:
                try:
                    if callable(step):
                        for line in step() or []:
                            self.log_q.put((line, None))
                        continue
                    self.log_q.put(('\n$ %s\n' % ' '.join(os.path.basename(c) if i < 2 else c
                                                          for i, c in enumerate(step)), None))
                    p = subprocess.Popen(step, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                         encoding='utf-8', errors='replace', cwd=build.ROOT,
                                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    for line in p.stdout:
                        self.log_q.put((line, None))
                    code = p.wait()
                except Exception as e:  # noqa: BLE001
                    self.log_q.put(('%s\n' % e, None))
                    code = 1
                if code:
                    break
            self.log_q.put(('done', (code, on_success)))
        threading.Thread(target=work, daemon=True).start()

    def poll_log(self):
        try:
            while True:
                line, code = self.log_q.get_nowait()
                if line == 'done':
                    self.busy = False
                    code, on_success = code
                    if code == 0:
                        self.write_log('\u2714 done\n', 'ok')
                        self.set_status('done - start the game and look at the rain')
                        if on_success:
                            on_success()
                    else:
                        self.write_log('\u2716 failed (exit %s)\n' % code, 'err')
                        self.set_status('failed - see log')
                else:
                    self.write_log(line, 'err' if re.search(r'error|failed|traceback', line, re.I) else None)
        except queue.Empty:
            pass
        self.root.after(100, self.poll_log)

    def poll_game(self):
        # tasklist runs in a worker thread, but only the main thread may touch Tk (it is not thread-safe)
        def check():
            self.game_state = game_running()
        running = getattr(self, 'game_state', None)
        if running is not None:
            self.game_pill.configure(text='\u25cf game running' if running else '\u25cf game closed',
                                     bg='#fde4e4' if running else '#dcf5ea', fg=WARN if running else OK)
        threading.Thread(target=check, daemon=True).start()
        self.root.after(3000 if running is not None else 500, self.poll_game)

    def write_log(self, s, tag=None):
        self.log.insert('end', s, tag)
        self.log.see('end')

    def set_status(self, s):
        self.status.configure(text=s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=os.environ.get(GAME_ENV), help='KCD2 install folder (default: $%s)' % GAME_ENV)
    ap.add_argument('--modtools', default=os.environ.get(MODTOOLS_ENV),
                    help='KCD2 Mod Tools folder (default: $%s)' % MODTOOLS_ENV)
    a = ap.parse_args()
    missing = [env for env, v in ((GAME_ENV, a.game), (MODTOOLS_ENV, a.modtools)) if not v]
    if missing:
        # started with pythonw (MoodyRain Tuner.cmd): no console, so say it in a dialog
        msg = ('No folder for %s.\n\nPass --game / --modtools, or set the environment variable once, e.g.\n'
               'setx %s "<folder>"\nand start the tuner again.' % (' and '.join(missing), missing[0]))
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror('MoodyRain Tuner', msg)
        sys.exit(msg)
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass
    root = tk.Tk()
    App(root, a.game, a.modtools)
    root.mainloop()


if __name__ == '__main__':
    main()
