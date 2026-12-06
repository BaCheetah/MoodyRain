# MoodyRain — Measured Findings

Measured facts with numbers and dates. The shader facts gathered before this file existed are in `CLAUDE.md` §3
(how the mod works); new findings go here, in the session they were measured.

## 1. Wind in the rain pass (2026-12-06, night 6, MoodyBot `experiments/rain_ab.py --wind`, dev pak `MR_DEBUG_VIEW 1`)
- Starting point (`CLAUDE.md` §3): `sceneRainMtx` was measured as a fixed tilt (~8.3°, heading ~90°) regardless of
  wind or view. The cvar dump (`MoodyBot/extract/introspect_cvars.tsv`, help texts shifted by one row) gives the
  engine's fall speed as `RainDropsSpeed = wh_env_RainDropsSpeedBase (4) + intensity × wh_env_RainDropsSpeedMul (1)
  + windStrength × wh_env_RainDropsSpeedWindMul (1)`, and `wh_env_RainWindStrength` 30 ("if this == windStrength,
  the rain falls at 45°").
- Hypothesis: `sceneRainParams0.x` is that fall speed, so the shader can read the wind strength without any Lua
  channel: `wind = p0.x − 4 − p1.y / 8` (`p1.y` = 8 × intensity, §3). Measured before: drizzle p0.x ~6.5,
  downpour ~13.8 → wind ~2.5 and ~8.8 m/s.
- Debug rows for the probe: row 3 = tilt of the rain axis from vertical (°), its heading (°), p0.x, p0.z;
  row 4 = total slant with the night-6 wind terms (°), derived wind (m/s), p0.y, p1.x.
- Results (dev pak `dbgwind`, view 1, `foggy_*` / `cloudy_*` profiles forced at 15:00, crop of rows 1-3; wind from
  `System.GetWind()`, which returns a table with x/y/z):

  | Weather, rain | GetWind (x, y) | \|wind\| | p0.x | p0.x − 4 − rain | tilt (°) | tan(tilt) × 30 | heading (°) |
  |---|---|---|---|---|---|---|---|
  | foggy_drizzly 0.6 | 0.69, −2.61 | 2.70 | 7.30 | 2.70 | 5.152 | 2.71 | 104.8 |
  | semicloudy_clear 0.6 | 0.34, −1.25 | 1.30 | 5.80 | 1.20 | 2.481 | 1.30 | 105.2 |
  | foggy_storm_B 0.6 | 1.54, −5.54 | 5.75 | 10.30 | 5.70 | 10.851 | 5.75 | 105.5 |
  | foggy_storm_B 1.0 | 0.88, −3.17 | 3.29 | 8.20 | 3.20 | 6.263 | 3.29 | 105.5 |

  (cloudy_frequent_showers 1.23 m/s and foggy_storm 4.42 m/s were read too; p0.x is shown with one decimal, so the
  derived wind is good to ~0.1.)
- **The rain axis does follow the wind**: `tan(tilt) = |wind| / wh_env_RainWindStrength`, exact to 3 digits. Causality
  at foggy_storm_B 1.0 (|wind| 3.29): `wh_env_RainWindStrength` 30 → 6.263°, 60 → 3.141°, 7.5 → 23.701°
  (tan × RWS = 3.29 each time), restored to 30 afterwards. The heading is the wind direction + 180° (GetWind points
  to 285.5°, the axis to 105.5°: the top of the cylinder leans upwind, so the drops fall downwind). The same values
  at a 90° camera turn: the tilt is world-fixed, not view-dependent.
- So the old "fixed tilt ~8.3° regardless of wind" (`CLAUDE.md` §3) was one fixed wind (~4.4 m/s) during that run, not
  a fixed matrix. The vanilla weathers only blow 1.2-5.8 m/s, so with the default `RainWindStrength` 30 the rain
  never slants more than ~11°: that is why it reads as "always straight".
- `p0.x = 4 + intensity + |wind|` holds (DropsSpeedBase 4, both multipliers 1): the derived wind matches |GetWind|
  within the 0.1 display rounding. The shader therefore has the wind twice: in `p0.x` and in the axis tilt
  (`tan(tilt) × 30`), the second without rounding.
- `System.SetWind({x = 12, y = 0, z = 0})` changes nothing: GetWind and the tilt stay the same a second later (the
  weather writes the wind every frame).
- The wind of one profile is not constant: foggy_storm_B gave 5.75 m/s on the first load and 3.29 m/s on the second
  (same hour, different rain) - the weather varies its wind over time or per load.
- Two levers for a stronger slant: the look cvar `wh_env_RainWindStrength` (MoodyWeather, whitelisted, relative to
  its start value: 30 → 12 gives 2.5× the tangent; also moves the vanilla rain particles and sound? not tested), or
  the shader terms `MR_WIND_TILT` / `MR_WIND_REF` (extra tangent `MR_WIND_TILT × wind / MR_WIND_REF` on top of the
  engine's `wind / 30`; tilt 0.5, ref 10 = the same 2.5×, 25.6° at 5.75 m/s), plus `MR_GUST_AMP` (slow two-sine
  sway of the slant) and `MR_ANGLE_SPREAD` (per grid / per layer slant offsets, so not all streaks are parallel).

## 2. Wind slant builds in game (2026-12-06, night 6, MoodyBot `experiments/rain_ab.py`, 5 scenes per build, OBS PQ clips)
- Stills (OBS SDR tone map, 1280 wide) barely show the drops in the foggy dusk scenes, even at rain 1.0 (p1.y 8):
  they only read in motion. Review aid (MoodyBot `notes/night6/review/make_review.py`): **drop trails** = per pixel
  the largest frame-to-frame change over 8 frames of a full-resolution crop of the PQ clip; each drop draws its path
  as a line. An automatic angle (structure tensor) was useless: the tree edges moving with the camera pan dominate
  (6–32° for the same build).
- Trails in `storm_wind` (foggy_storm_B 15 h, rain 1.0): release nearly vertical; `MR_WIND_TILT` 0.5 clearly slanted
  (~20° by eye); 1.0 (`w100g`) ~35°; with `MR_ANGLE_SPREAD` 0.25 (`w50gs`) the lines are no longer parallel. The VS
  slant follows the engine's wind direction (all builds lean the same way as the release's small tilt).
- **Blind review** (Claude subagent, 7 sheets: trails of storm_wind / downpour, full-resolution crops of all five
  scenes; key unblinded afterwards): ranking A `w100gs` > E `w100g` > B `w50g` > G `w50gs` > C `combo` > D `veil` >
  F `cur` > H release. The release came last ("vertical in the storm wind"), `cur` was rejected for the same reason
  (it has no extra slant by design), `veil` (`MR_VEIL` 0.05) reads as a grey wash in the downpour and even hazes the
  drizzle: too strong or not useful. Curtains (`MR_CURTAIN`) and gusts (`MR_GUST_AMP`) could not be judged from
  stills; they need the clips. Combo's orange cast at night is a lantern in the scene (it moves with the clip's
  time, other frames of the same clip show it as a light source).
- Debug row 4 checked in game (`dbgw`: `MR_WIND_TILT` 0.5, `MR_GUST_AMP` 0.35, storm_wind clip): engine tilt 10.849°
  (row 3), derived wind 5.700 m/s, total slant 26.04° at 0.5 s and 28.72° at 4.5 s. Expected without gust:
  atan(tan 10.849° + 0.5 × 5.7 / 10) = 25.5°; the gust factor (1 ± 0.35 × two sines) moves it as designed.
  `sceneRainParams0.y` reads −297.504 in that scene (constant over the clip; meaning unknown), `p1.x` 1.00.

## 3. Cost of the wind builds (2026-12-06, MoodyBench `mb_ab r_Rain 0 2 8 6`, foggy_storm, rain pinned at 1.0, 13 h, MoodyClouds 1.0.0 installed)
Paired cost of the whole rain pass (on minus off, median of 6 pairs; 3 runs each in a mixed view and a 40° sky
view, same fixed camera):

| Build | mixed view, ms | sky view, ms |
|---|---|---|
| 1.1.1 NoFlyBy (release) | 0.73 / 0.76 / 0.80 | 0.84 / 0.81 / 0.77 |
| `w100gs` (tilt 1.0, gust 0.35, spread 0.25, curtain 0.4) | 0.90 / 0.91 / 0.94 | 1.06 / 1.07 / 1.05 |
| `combo` (tilt 0.35, gust 0.3, spread 0.2, curtain 0.4, veil 0.03) | 0.89 / 0.86 / 0.90 | 0.99 / 0.97 / 0.90 |

- `w100gs` costs about +0.15 ms (mixed) / +0.25 ms (sky) over the release rain, `combo` about +0.12 / +0.15 ms.
  The extra work is per drop layer (tilt, gust, per-streak angle), so it grows with the screen share of rain.
- The base frame time (rain off) moved between the passes (mixed view 10.4 / 8.3 / 10.5 ms in the order release,
  `w100gs`, `combo`) with the same cloud pak and scene; the paired cost is measured inside each run and is not
  affected by that. The pass with the lowest base (`w100gs`) had the highest cost, so the extra cost is not a
  base-time artifact.

## 4. Adopted defaults (2026-12-06, after the review)
- `w100gs` = `MR_WIND_TILT` 1.0, `MR_GUST_AMP` 0.35, `MR_ANGLE_SPREAD` 0.25, `MR_CURTAIN` 0.4 are the new release
  values in `SceneRain.patch.json` (`## Unreleased`); `MR_VEIL` stays 0. Check: the release `PostEffectsGame.cfx`
  equals `work/PostEffectsGame.cfx` (modulo CRLF) and the tested dev build `w100gs` except for the tuning block /
  include line, with the same define values. NoFlyBy differs from main only in `MR_FLY_P`. cfxb: main 102743
  bytes, NoFlyBy 102734 (1.1.1: 99350 / 99341).
