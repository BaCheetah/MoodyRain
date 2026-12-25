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

## 5. Dark drops against the sky, rain inside walls (2026-12-06 evening, Nexus feedback, MoodyBot `experiments/sky_shadow.py`, dev pak `MR_DEBUG_VIEW` 1 / 2)
- Report (Nexus, a user on 1.1.1): the rain "looks black and a bit dirty". Seen in game: drops are dark streaks in
  front of the sky and light streaks in front of trees and walls. Cause is our own 1.1.0 design, not the engine:
  the drop colour sits between ground and sky (`litCol`, `CHANGELOG` 1.1.0 "darker streaks against the sky") and
  the rain is alpha blended, so every drop darker than its background pulls it down; the darker rim
  (`MR_RIM_BRIGHT` 0.35) adds dark outlines.
- Second request: with the wind slant (§4) drops seem to come out of house walls. Cause: the engine's occlusion
  (`SceneRainOccAccumulatePS`, same cfx) marches the view ray through the top-down `TS_RainOcclusion` map and sums
  the free samples, so a drop is drawn as soon as any part of the ray in front of the scene is under open sky
  (porch roofs leak), and the map is tested straight down: the lee of a wall under 25-35° slant counts as open.
  The occlusion pass has no wind (`sceneRainMtx` lives only in the rain pass's cbuffer), so it cannot be slanted there.
- `rnHDRToneMapTex` (t5 of the rain pass) is the adapted 1×1 luminance target of `HDRPostProcess.cfx`:
  `.x` = adapted log-average luminance, `.y` = adapted log-average **illuminance** (`HDRSampleLumInitialPS`:
  luminance / GBuffer albedo × π, emissive pixels such as the sky counted as albedo 0.2). The exposure follows `.y`
  (`ComputeExposure(vAdaptedLum.y)`, unless the legacy mode `%_RT_SAMPLE4`). For an overcast sky E = π Lsky, so
  with sky fraction s the average is π Lsky 5^s → second sky estimate `skyLumY = .y / (π 5^s)`.
- Debug row 5 (illuminance ×1000, illuminance / luminance, `skyLumY / skyLum`, reprojection error in px),
  foggy_storm_B 15 h, rain 1.0:

  | View | sky fraction | avgLum | .y / .x | skyLumY / skyLum |
  |---|---|---|---|---|
  | treeline ahead | 0.33 | 0.066 | 43.3 | 0.78 |
  | treeline up 30° | 0.67 | 0.171 | 25.0 | 0.85 |
  | street (Kuttenberg) y000 | 0.11 | 0.0030 | 28.7 | 0.40 |
  | street y090 / y180 / y270 | 0.00 / 0.11 / 0.22 | | 32.2 / 50.4 / 33.4 | 0.31 / 0.59 / 0.48 |
  | lane (weather did not take: sun) y000 | 0.11 | | 37.4 | 0.43 |

  The luminance model (`avgLum / MR_SKY_GROUND_RATIO^(1-s)`) agrees within ~20 % when much sky is on screen but
  overestimates the sky 2-3× at low sky fractions: with it the lifted drops glowed white against the dark dusk sky
  of the street. The illuminance estimate is the default (`MR_SKY_EST` 1).
- **Sky backdrop** (new): where the depth behind the pixel is sky (`skyW`), the drop colour is
  `max(colour, MR_SKY_LIFT × skyEst)` and its alpha × `MR_SKY_ALPHA` (0.7). 1.15 read nearly invisible against the
  dark street sky, candidate 1.3. A/B with the installed pak (`fcf1c1ab`, night-6 release values): treeline
  looking up, old = faint dark specks, new = light, subtle streaks; against trees unchanged.
- **Rain shadow** (new): the drop's world position is rebuilt in the PS from `baseTC` exactly as the VS built it
  (rain matrix, wind shear, wobble): reprojection error 0.03 px. From there 5 steps up the slanted rain axis
  (`MR_SHADOW_LEN` 3 m, quadratic spacing), each projected with `CV_ViewProjMatr` and tested against the depth
  buffer; a step 0.05..`MR_SHADOW_THICK` (1.5 m) behind a surface counts as sheltered. Only pixels with a drop
  (`alpha > 0.003`) run it. Dev view 2 tints sheltered drops red instead of hiding them: no red at the treeline
  (trees in front are ignored by the thickness test); in the street red only under a tree canopy in front of a house
  wall (foliage counts as shelter on screen, the engine map ignores foliage). Limit: occluders off screen are unknown.
  Cost not measured yet (MoodyBench `mb_ab` before a release).
- BetterRain 2.4 (Nexus, looked at for ideas only, nothing taken): ships a complete shader set and shader cache of a
  pre-1.5 game version (its `PostEffectsGame.cfx` lacks the 1.5 dynamic rain view size, `gRainOccMax` is the old
  constant 64) plus its own rain textures; its drop colour is one value per frame from `rnHDRToneMapTex.y`, no dark
  rim, softer depth fade. Not run in game: it would replace every shader, MoodyClouds included.

## 6. Gentler slant for drizzle, soft slant limit; wind over a weather blend (2026-12-06 evening, MoodyBot `experiments/wind_tilt.py`, dev pak `MR_DEBUG_VIEW` 1)
- Request after playing the §5 candidate: blending foggy_storm → summer_overcast did not visibly change the rain
  angle; drizzle should lean less, the strongest slant a little less.
- **Corrected 2026-12-25: the wind does change during a real blend** (MoodyWeather FINDINGS §27: 2.9 → 4.3 → 2.1 m/s over 1 h). The
  test below meant 1 game hour but passed 1 game second, so it only shows the wind after the blend.
  `BlendTimeOfDay("summer_overcast", 1, true)` from foggy_storm at
  time ratio 60, 10 samples over 90 s real (1.5 game hours): `System.GetWind()` stayed at 1.70 m/s (x 0.47 → 0.55,
  y −1.63 → −1.61), slant 9.5-12.7° (gusts). The wind is set when a profile is set hard (`BlendTimeOfDay(p, 0)`):
  foggy_storm_B gave 3.04 m/s, then 5.71 m/s at the next set (same hour); foggy_storm 4.40 m/s, then 1.70 m/s;
  foggy_drizzly 0.30 m/s. So in this test the angle followed the wind of the last hard weather set.
- New values: `MR_WIND_DRIZZLE` 0.4 (share of the extra slant `MR_WIND_TILT × wind / MR_WIND_REF` in drizzle,
  rising with `rainHLo` to 1 at light rain, `MR_HEAVY_RAIN`), `MR_WIND_MAX_TAN` 1.0 (soft limit
  `tan = limit × tanh(slant / limit)`, after the gust factor). Computed without gusts, engine tilt included:
  1.3 m/s rain 9.8 → 9.7°, drizzle 5.4°; 3.3 m/s 23.7 → 22.5°, drizzle 13.4°; 5.7 m/s 37.2 → 32.7°, drizzle 21.6°;
  8.8 m/s 49.6 → 39.5°, drizzle 29.6°.
- Measured (debug row 4, total slant incl. gusts): foggy_storm_B 3.0 m/s downpour 24.9°; 5.7 m/s light rain (p1.y
  0.8) 37.1° / 26.9° (two gust phases), drizzle (p1.y 0.2) 22.9° (expected 23.5° at gust 1); foggy_storm 4.4 m/s
  downpour 26.7°; foggy_drizzly 0.3 m/s drizzle 2.0°. Engine tilt (row 3) 5.77° at 3.0 m/s, 10.77° at 5.7 m/s,
  3.24° at 1.7 m/s.
- Candidate pak `0dd9bf5c` (NoFlyBy, §5 + these two values) installed for play.

## 7. Extra slant read from the engine tilt (2026-12-06 evening, with MoodyWeather `RAIN_WIND`, its `docs/FINDINGS.md` §27)
- The extra slant used the wind from `p0.x − 4 − p1.y / 8`, which a weather mod cannot change. It now uses
  `tan(engine tilt) × MR_WIND_ENGINE_RWS` (30): identical at the default `wh_env_RainWindStrength` (tan × 30 = |wind|
  to 3 digits, §1), and when MoodyWeather moves the cvar the whole slant follows. Measured storm → overcast blend:
  total slant ~33° → ~16° (mid) → ~13°, ~11° after `mw_off` at 1.7 m/s. Without MoodyWeather nothing changes.
- Candidate pak `035e10bd` (NoFlyBy, §5 + §6 + this) installed for play together with the MoodyWeather build.

## 8. Drizzle drawn a little stronger (2026-12-06 late, MoodyBot `experiments/sky_shadow.py --weather foggy_drizzly --rain 0.025`)
- Request after playing `035e10bd`: with the light sky backdrop (§5: `MR_SKY_ALPHA` 0.7, drops lifted to the sky)
  drizzle is hardly visible any more. `MR_ALPHA_DRIZZLE` 0.6 → 0.7 (+17 % opacity at the drizzle anchor, fading
  into the unchanged `MR_ALPHA_RAIN` 0.76 at light rain); against the sky drizzle now draws at 0.49 instead of 0.42
  of the drop alpha.
- Pak `5f8b1a2c` (NoFlyBy, built from the patch) installed for play. The bot A/B was paused by the user after the
  new-pak pass (treeline ahead / up / side, street at four headings, 15 h); the old-pak pass is still open. In the
  1280-wide OBS stills drizzle at 0.025 is barely visible at all: a comparison needs full-size crops.

## 9. Cost of the 1.2.0 release rain (2026-12-07, MoodyBot `experiments/clouds_cost.py --tag r120 --cvar r_Rain --weather foggy_storm --runs 3`, run notes MoodyBot `notes/cost_2026-12-07/`)
- Release paks installed (MoodyRain 1.2.0 main, MoodyClouds 1.1.0 before the base relief), Trosky pool save,
  `t_castle_glade` cam, foggy_storm, rain pinned at 1.0, 13 h; `WHGame.dll` vanilla (as
  users have it). Paired cost of the whole rain pass (`mb_ab r_Rain 0 2 8 6`, on minus off, ms):

  | View | run 1 | run 2 | run 3 |
  |---|---|---|---|
  | mixed | +1.036 | +1.046 | +1.007 |
  | sky 40° | +0.987 | +0.995 | +1.041 |

- About **1.0 ms** in both views (1.1.1: 0.73-0.84, `w100gs` wind build 0.90-1.07 in §3, same script and scene).
  The rain-off frame time moved between runs (7.9-11.6 ms) while the paired cost stayed within ±0.03 ms.
- Vanilla rain in the same scene not measured yet (the vanilla pass was cut for time; brief for the night shift in
  MoodyBot `reports/cost_2026-12-07/`).

## 10. Vanilla rain in the same scene; extra cost of MoodyRain 1.2.0 (2026-12-07 morning, MoodyBot night 7 block K, `clouds_cost.py --cvar r_Rain --weather foggy_storm`, `WHGame.dll` vanilla)
- Same scene and script as §9. Drift probe first: 1.2.0 again (`r120b`, MoodyClouds 1.1.1 installed): mixed
  +1.020 / +0.975, sky +0.914 / +0.923 ms, within 0.15 ms of §9, so the conditions held.
- Vanilla rain (`r120` pak line off, user cache moved aside), three runs: mixed +0.147 / +0.150 / +0.125, sky
  +0.114 / +0.116 / +0.134 ms.
- **Extra cost of MoodyRain 1.2.0 over the vanilla rain: about +0.85 ms (mixed) and +0.85 ms (sky)** in a full
  storm at 2560×1440 (RTX 5070 Ti class GPU). The vanilla rain pass is nearly free (~0.13 ms); MoodyRain's cost is
  the drop layers and the fly-by drops.
- Caveat (MoodyBot FINDINGS §32): paired costs move with the game's launch state. Both rain runs launched with the
  game window in front; the clouds' cost moved by ~1.5 ms between states, the rain's was not checked across states.

## 11. Rain pulsing in the night-7 showcase: not the rain, the OBS dedupe (2026-12-07 afternoon, user review of the night-7 cut; MoodyBot night-7 render, MoodyRain 1.2.0 main `d37446c7`, night 5 = 1.1.1 NoFlyBy `961382d4`)
- User, after watching the cut: the rain often seems to fade in and out, "as if the opacity followed a curve and
  repeated", strongest around 01:40 (`k_pond_drizzle` / `k_treeline_drizzle`, static camera, rain override 0.12 /
  0.2).
- First suspect was 1.2.0's curtains (`MR_CURTAIN` 0.4: density ×0.66–1.28 in ~6 m bands drifting at up to 3 m/s).
  Ruled out by measurement (MoodyBot `qc.py pulse`: mean frame-to-frame difference of the top-centre quarter,
  0.5 s mean, p95 / p5):

  | clip (1–9 s) | deduped OBS copy (in the cut) | fixed-step frames (`_moody.mp4`) | real-time OBS clip |
  |---|---|---|---|
  | `k_pond_drizzle` 1.2.0 | 1.58 | 1.20 | 1.21 |
  | `k_treeline_drizzle` 1.2.0 | 1.45 | 1.19 | 1.21 |
  | `k_pond_drizzle` 1.1.1 (night 5) | 1.13 | 1.16 | – |

  The game's own frames do not pulse, with 1.2.0 on the fixed step or in real time. The pulse is made by the
  dedupe of the OBS copy: MoodyLab `cut.py dedupe` picked an evenly placed plan that drifts against the game's real
  frame cadence, so repeats and skips come in waves (MoodyBot FINDINGS §34). The curtains stay as they are.
- Test paks built for the A/B (not needed now): `MR_CURTAIN` 0 `b12dee56`, 0.15 `cd620057` (MoodyBot
  `notes/fix_2026-12-07/paks/`).

## 12. The rain sound has levels, the picture did not follow them (2026-12-08 night 8, MoodyBot `experiments/rain_audio.py`, FMOD banks read with MoodyBot `tools/fmod_bank.py`'s RIFF walk; release 1.2.0 NoFlyBy installed, Kuttenberg `k_treeline` player point, 13 h, `cloudy_frequent_showers`, director off, rain override in steps, 20 s settle + 20 s OBS recording per step, up and down)
- User report: "the rain shows no really visible change when the audio changes".
- **The sound**: one FMOD event for all intensities (MoodyWeather FINDINGS §18), driven by the RTPC
  `rain_intensity`, defined in `kcd_streamed.bank` (not `kcd.bank`). 40 waveform instruments carry a trigger range on
  it (two floats after the parameter's GUID in the `INST` chunk): starts at 0.0, 0.01, 0.02, 0.0345, 0.05 (16 of
  them), 0.09, 0.15, 0.19-0.21, 0.31, 0.34, 0.59, 0.65; ends at 0.34, 0.39, 0.45, 0.79, 0.9 (several events share the
  parameter: tents, barns, monastery, drips). 80 parameter layouts automate volumes on it (not decoded).
- **Measured** (mono RMS of the recording and band levels in dBFS; the 2-8 kHz band is the rain hiss, 0.3-2 kHz the
  body):

  | intensity | RMS | 0.3-2 kHz | 2-8 kHz | reads as |
  |---|---|---|---|---|
  | 0.012-0.03 | -57..-60 | -61..-65 | -60..-63 | near silent: single drops |
  | 0.05 | -49.7 | -53.1 | -54.3 | **step**: rain starts (+7 dB) |
  | 0.07 / 0.1 | -46.8 / -43.9 | -53.3 / -51.5 | -49.5 / -46.6 | rising |
  | 0.15 / 0.2 | -40.5 / -40.5 | -48.0 / -48.3 | -43.3 / -43.1 | **step** at 0.15, then flat to 0.2 |
  | 0.3 / 0.4 | -37.7 / -35.7 | -41.8 / -38.9 | -41.7 / -40.3 | **step**: the body comes in (+6 dB mid) |
  | 0.5-0.7 | -34.9..-34.0 | -37.8..-36.7 | -39.7..-38.9 | flat |
  | 0.8 / 0.9 / 1.0 | (thunder) | | -36.4 / -34.7 / -33.1 | **rising** again; thunder from 0.8 |

  Up and down give the same levels within 0.3 dB (no hysteresis). Three-minute holds, 2-8 kHz per 20 s: 0.3 and
  0.8 constant within 0.3 dB (0.8 within 1.3 dB, thunder); 0.03 wanders by up to 10 dB (-61 .. -51, loudest at
  ~2 min), the build-up the user heard at drizzle (MoodyWeather FINDINGS §12): only the drizzle level moves on its
  own, and the picture cannot follow that (it is not in the intensity). Thunder (low band +20 dB, a 16 dB drift inside a
  20 s take) joins from 0.8 on: an engine event, not the rain layers.
- **The picture (1.2.0, from the patch formulas)**: 0.02 -> 0.1 changes size x2.8, streak length x1.9, density x2.2;
  0.1 -> 1.0 only density x2.2 over the whole decade, size +14 %, length +19 %, alpha -5 %. Between neighbouring sound
  steps (e.g. 0.3 -> 0.6) density +21 %, size +3 %: invisible. That is the report.
- Change (night 8 candidates, `work/`): five look levels at intensity 0.02 / 0.1 / 0.15 / 0.5 / 1.0 (`MR_HEAVY_*`
  0.16 / 0.8 / 1.2 / 4.0 / 8.0), the look moving mid-way between two levels in log scale (`MR_STEP_SHARP` 0.7) where
  the sound steps (0.05 -> 0.12, 0.2 -> 0.3, 0.7 -> 1.0); drizzle and downpour values unchanged; long highlight streaks
  per level (`MR_LONG_*`).
- **In game** (night 8 A/B, same spot, real-time OBS PQ clips 8 s per level; "trails" = mean brightness of the largest
  frame-to-frame change over 0.4 s of a native-resolution crop, background of the moving trees ~11):

  | build | 0.02 | 0.05 | 0.1 | 0.15 | 0.3 | 0.5 | 0.8 | 1.0 |
  |---|---|---|---|---|---|---|---|---|
  | 1.2.0 release | 11.4 | 16.9 | 30.3 | 30.8 | 35.1 | 45.7 | 64.7 | 61.6 |
  | cA (Fable R1 values, slant B) | 11.4 | 11.9 | 13.5 | 22.4 | 30.4 | 43.2 | 51.0 | 54.9 |
  | cB (light rain thicker, slant A) | 11.8 | 12.8 | 17.0 | 23.3 | 31.3 | 40.6 | 49.8 | 54.3 |
  | **cD (adopted)** | 11.7 | 12.6 | 16.9 | 24.7 | 31.4 | 44.0 | 47.8 | 54.5 |

  The release reaches its look at 0.1 and is flat to 0.15 (where the sound steps up). A blind review of the trail and
  look sheets (Claude subagent, columns shuffled) ranked cA > cB > cC > release: "the release is full at 0.1 and flat
  after, the candidates ramp". cA was too thin at 0.05-0.1 (the sound rises +13 dB from 0.02 to 0.1): cD raises light
  rain to dens 0.20 / size 0.62 / len 0.68 / alpha 0.75, moderate 0.26 / 0.74 / 0.78, strong 0.32 / 0.83 / 0.86.
  Storm-wind clips of the four builds are not comparable: each load drew another wind (`foggy_storm_B` 1.2-5.8 m/s,
  §1); the slant was chosen by the formula, which the debug readout matched to 0.1° in §6.
- **Adopted** (`SceneRain.patch.json`, `## Unreleased`): `MR_HEAVY_*` 0.16 / 0.8 / 1.2 / 4.0 / 8.0, `MR_STEP_SHARP`
  0.7, the cD values above (drizzle and downpour as 1.2.0), `MR_LONG_LIGHT` 0.3 / `MODERATE` 0.45 / `STRONG` 0.55,
  `MR_LONG_NIGHT` 0 (as before); slant `MR_WIND_TILT` 0.5, `MR_WIND_DRIZZLE` 0.3, `MR_WIND_RAIN` 0.75 (the slant grows
  from 0.75 at light rain to the full slant at the downpour), `MR_WIND_MAX_TAN` 0.6, `MR_GUST_AMP` 0.2,
  `MR_GUST_PERIOD` 10, `MR_ANGLE_SPREAD` 0.15, the spread capped at tan 0.35 of the slant. Computed downpour slant at
  1.3 / 3.3 / 5.7 / 8.8 m/s: about 6 / 14 / 22 / 27° (1.2.0: 10 / 23 / 33 / 40°); a MoodyWeather storm (~5 m/s slant
  wind) ~20° instead of ~33°. Dev pak `2081d8a8` (main, MoodyBot `notes/night8/paks/r8_cD.pak`).

## 13. Night-9 look ideas: near drops, speed tiers, curtain strength per level, level readout (2026-12-09 night 9, MoodyBot `experiments/rain_audio.py sweep` ladders 0.02 / 0.05 / 0.1 / 0.15 / 0.3 / 0.5 / 0.8 / 1.0, `k_treeline` 13 h `cloudy_frequent_showers`, 8 s real-time OBS clips per level, dev paks from `work/` with `MR_FLY_P` 0; run notes MoodyBot `notes/night9/`, log `reports/night9/LOG.md`)
- New values, all neutral in the patch (the release look is unchanged): `MR_NEAR_BOOST` 0 (near layer: size and length
  x `1 + boost * rainLv.z * (1 - fFar)`), `MR_SPEED_LOW` 1 (fast columns gated by level, `jGate`, drop chance raised by
  `7 / sum(jGate)` so the count holds), `MR_CURTAIN_LOW` 1 (curtain strength `lerp(low, 1, rainHeavy)`),
  `MR_SKIP_EMPTY` 0 (§14), dev view row 6.
- Dev view row 6 (`MR_DEBUG_VIEW` 1): level position, density, size, length. Intensity 0.02 / 0.1 / 0.5 read level
  0.000 / 1.000 / 3.000, density 0.105 / 0.200 / 0.320, size 0.30 / 0.62 / 0.83, length 0.45 / 0.68 / 0.86: the
  five-level curve sits on its anchors (§12).
- Motion metric (mean frame-to-frame change of the upper centre, `rain_audio.py analyse`): candidates that are
  inactive at a level agree with the base within about ±6 % (run-to-run spread, separate launches).
  `MR_NEAR_BOOST` 0.3 / 0.5 against the base: x1.13 / x1.60 at 0.3, x1.36 / x2.07 at 0.5, x1.29 / x2.36 at 1.0.
- Blind review (Fable, trail sheets = per pixel the largest frame change over 0.4 s):
  - 0.5: a near-white wall of streaks at 1.0, wide jets at the frame edge: too much.
  - 0.3: fills the weak 0.3 -> 0.5 step of the base ladder (base motion +7 % there), otherwise like the base.
    Recommended for the user's eye; it changes the approved downpour (+29 % motion at 1.0).
  - `MR_SPEED_LOW` 0.35 / 0.5: no gain on the sheets; at 0.35 the ladder no longer rises from 0.05 to 0.1 (the
    shorter streaks of the slow columns, Fable diff review: streak length follows the column speed, mean -30 %).
    Kept off.
  - `MR_CURTAIN_LOW` 0.5: no visible difference in a static view. Kept off.
- R12 (bloom terms `MR_LIT_GAIN` / `MR_LIT_BASE` 0 against the release, `k_street` 21.5 h, 0.1 / 0.5): not decided:
  the two town runs had different skies and NPCs (separate launches, different days), and the base read denser and
  brighter at 0.5. The terms stay.

## 14. Skip the lighting of pixels without a drop (R8, `MR_SKIP_EMPTY`) (2026-12-09 night 9, MoodyBot `clouds_cost.py --cvar r_Rain --weather foggy_storm`, `t_castle_glade` 13 h, refocused launch state, `WHGame.dll` CloudRes as installed, dev paks with `MR_FLY_P` 0, base / R8 / base / R8 in four launches)
- Code: right after the veil line, `OUT.Color.a <= 1e-4` returns before the 5 occlusion taps, the 6 bloom taps, the
  9 sky taps and the rain shadow. Every later step only scales the alpha down (Fable diff review), so the picture is
  the same to within 1e-4 alpha. No implicit-gradient sample after that point (dxc build clean).
- Rain cost (r_Rain on minus off, paired medians of 6 pairs, mixed / sky view, 2 runs each):
  - base: 1.149 / 1.195 / 1.313 / 1.225 and 1.125 / 1.138 / 1.208 / 1.264 ms (mean 1.20);
  - R8: 1.085 / 1.052 / 1.180 / 1.189 and 1.073 / 1.058 / 1.172 / 1.186 ms (mean 1.12);
  - saving about 0.075 ms (~6 % of the rain), above the launch-to-launch spread of the base (0.04 ms).
  - The base is +0.3 ms over the 1.2.0 measurement of §10 (night-8 five-level build, CloudRes DLL; not the same
    condition).
- Picture (separate launches, so only statistics): motion metric of R8 within the neutral candidates' spread at 0.1
  and 0.5, 8 % lower at 1.0; frame mean 0.6-0.8 code values lower at 0.5 / 1.0 (equal at 0.1). The maths says
  identical; a same-frame proof needs both builds in one launch, which a pak swap cannot give.
- Decision night 9: in the patch at 0 (off); recommended 1 after a look in the tuner (A/B in one scene).
- Decision 2026-12-09 (user, after night 9): on, `MR_SKIP_EMPTY` 1 in the patch; release builds main `ce172caf`, NoFlyBy
  `eef32fb9` (the user checks it in game).

## 15. Rain pumps while the camera tilts: the sky fraction stepped (2026-12-09 evening, user report on 1.3.0 NoFlyBy `eef32fb9`; code analysis, dev build not yet checked in game)
- Report: tilting the camera up or down, the rain partly fades in and out.
- Cause (code): the sky light of every drop is a global per-frame value from the sky fraction `skyFrac` of the
  screen, and that came from 3×3 point depth taps with `step()`. A level horizon or treeline crosses a whole row of
  3 taps at once, so `skyFrac` jumped by 1/3. The main brightness term still used the old luminance model
  `skyLum = avgLum / MR_SKY_GROUND_RATIO^(1 - s)` (0.03): one row = 0.03^(-1/3) = 3.2× sky light, one tap 1.48×;
  the sky term is ~60 % of the drop colour at low sky fractions, so all drops jumped together. Only the sky backdrop
  had moved to the illuminance estimate (§5, `MR_SKY_EST` 1), whose step per row is 5^(1/3) = 1.7×.
- Second, smaller candidate: the rain shadow (§5) only sees occluders on screen, so under trees or a roof the drops
  fade when the canopy tilts into view. A limit of the screen-space test, not changed.
- Dev build from `work/` (patch unchanged): the legacy luminance model is gone (`MR_SKY_GROUND_RATIO`, `MR_SKY_EST`,
  `skyLum` removed; tuner entries too), drops and backdrop both use `skyEst = E / (π 5^s)`; 24 depth taps, each on its
  own row (`y = (i + 0.5) / 24`, `x` along the golden ratio), so a level horizon flips one tap at a time: a step of
  5^(1/24) = 7 % of the sky light. `MR_LIT_SKYLIGHT` 0.05 → 0.065 to keep the drop brightness at the treeline view of
  §5 (`skyLumY / skyLum` = 0.78 there); in streets (ratio 0.3-0.6) the drops get darker, where the old model
  overestimated the sky 2-3×. Debug row 1 shows the new `skyEst`, row 5 field 3 `skyEst / avgLum`.
- Cost: 24 instead of 9 point taps, only on drop pixels (`MR_SKIP_EMPTY`); not measured.
- In-game 2026-12-10 late (user, release NoFlyBy `cd1dd336`, `b156250`): riding at a trot through a town street
  (town wall left, roofline and chimneys against an overcast sky), the drops brightened and faded in the rhythm of
  the trot, most visibly around a house roof. Two shots a bob apart: with the roofline a little higher on screen
  (less sky) all drops are clearly brighter, also in front of the sky and the walls, so it is the global sky term,
  not the rain shadow. Reading (code, not measured): the camera bob moves the roofline across tap rows (1/24 of the
  screen height each), every flip changes the sky light of all drops by 7 % at once, while the adapted illuminance
  E stays smooth; drops sit close to their background in brightness, so a few % of drop brightness is a large change
  of contrast. 24 rows made the steps smaller, they are still steps.
- Fix (patch, 2026-12-10 late, release NoFlyBy `5347c9f0`, not yet checked in game): offset the tap pattern per pixel by a static screen-space dither (interleaved gradient
  noise, 0..1 row): each pixel flips at another camera height, so the screen average follows the real sky fraction
  continuously and a drop no longer jumps as a whole.
- Then 48 taps instead of 24 (user: go for the look): 3.4 % of the sky light per tap and pixel, a closer estimate
  of small sky patches (gaps between roofs). The dither is not rounded (rounding to 8 levels would keep the
  depth reads cache-friendly, 8 x 48 distinct texels). Cost not measured (24 more point taps per drop pixel; measure
  before the release).
- In-game 2026-12-10 late (user, NoFlyBy `15c7115d`, riding through a town street): tilting / the trot bob now
  practically without flicker; turning (vertical edges moving sideways) still flickered. Cause (code): the x of the
  taps followed the golden ratio, whose gaps are uneven (0.012-0.031 of the width for 48 taps) while the x dither
  shifted by only 0.019, and x and y shared one noise value (an edge at 45 degrees would see no dither). Fix: rook
  pattern, column `(29 i) mod 48` (one tap per row and per column, even 1/48 spacing), x dither from its own noise
  (IGN of the swapped screen position), 0..1 column. Release NoFlyBy `eb1b359c`, not yet checked in game.

## 16. Drops change colour at the hill silhouette: the sky backdrop was binary (2026-12-10, Nexus report on 1.3.0 with three screenshots; code analysis, dev build not yet checked in game)
- Report: at the horizon one and the same drop is split into two colours along the hills' silhouette, light above
  (sky), dark grey in front of the far hills; the reporter saw it in older versions too.
- Not a missing skybox: the drop colour never reads the pixel behind it (only global values: avgLum, the sky estimate,
  the bloom tap, which is ~0), and a hole without geometry would have far-plane depth and count as sky (lifted).
- Cause (code): the sky backdrop of §5 weighs by `skyW = saturate((depth / far - 0.9) × 10)`, practically binary. In
  front of the sky the drop is lifted to `MR_SKY_LIFT × skyEst` at `MR_SKY_ALPHA`; in front of the far hills it keeps
  its normal colour, which sits between ground and sky and reads dark against hills the rain haze makes nearly as
  bright as the sky. Before 1.2.0 (no backdrop) the drops were dark against the sky instead, so the seam moved, it
  did not appear.
- Dev build `8e640722` (from `work/`, on top of §15): backdrop weight `hazeW = max(skyW, 1 - exp(-depth /
  MR_SKY_FOG_DIST))`, new tuning value `MR_SKY_FOG_DIST` 1500 m (0 = old binary test; tuner range 0-8000). At 1500 m:
  50 m 0.03, 200 m 0.12, 1 km 0.49, 3 km 0.86. `skyW` stays for `litW` (`MR_LIT_SKY_DIM`). Debug row 5 now: depth at
  the crosshair (km), far plane (km), `hazeW` at the crosshair, `skyEst / avgLum`. The start value is a guess: the
  far plane and the distance of the hills were not measured yet (read them in row 5).
- In-game check 2026-12-10 evening (user, release NoFlyBy `cd1dd336` from the patch = §15 + §16, `MR_SKY_FOG_DIST`
  1500): village street in heavy rain, house wall, tree and far hazy treeline / church on screen, camera panned from
  the ground up to the sky (four shots). No drop changes colour on its way across a silhouette; the drop brightness
  reads right. While panning, how strongly the drops show still differs by region (light against dark walls and
  trees, faint against the bright sky, as designed by the backdrop); not distracting. The report's spot was not
  found, so this scene stands in for it. Decision: fix done at 1500 m. Save of the scene and angle kept locally
  (`notes/sky_tilt_2026-12-09/save/`).

## 17. Near drops on "preferred places / threads" (F0d): the column hash is world-fixed (2026-12-10 night 10, code reading of `work/PostEffectsGame.cfx`, not yet checked in game)
- User (night-9 tour, `MR_NEAR_BOOST` 0.3): the near drops seem to fall on preferred places, like threads.
- `SampleRainColumns`: each of the four column grids (22 / 17 / 27 / 31 columns per tile, one tile = 1 / 2.1 m, so a
  column is 1.5-2.7 cm wide) hashes its column index with the layer seed: `hc = RainHashU(col * ... ^ useed ^ g)`.
  The column index comes from the world-anchored wall coordinate (`u` in the VS, repeating after `K * 64` columns),
  the seed from the layer and sector (`IN.baseTC2.y + kmod * 0.0731 + sl * 0.37`). So every column keeps for ever:
  its fall speed `j` (5-11, 0.625x-1.375x), the streak length factor that follows it (`pow(j / 8, 1.5)` = 0.49x-1.61x)
  and its fall phase offset. Every drop of a column also sits at nearly the same x (`xp` 0.18-0.82 of a 2 cm column).
- Read on screen: with a still camera a fast column draws long streaks again and again at the same screen x, a slow
  column short ones; a column with several drops in a row reads as a string of beads falling in lockstep. Far away
  the mip blur and the small drops hide it; `MR_NEAR_BOOST` scales size and length (`sizeK`, `lenK` x `nearK`) of
  exactly the near drops, so the fixed per-column length contrast becomes visible: the "threads".
- Fix candidates (not built): (a) take the length spread from the drop (`hd`) instead of the column near the camera:
  `lenSpeed = lerp(pow(j / 8, 1.5), 1, nearW * MR_NEAR_EVEN)`, cost nil; (b) add a per-drop x jitter of a few column
  widths near the camera (breaks the beads; the gaussian must then be evaluated for neighbour columns, cost up);
  (c) re-roll a column's speed per fall period (`hc ^ floor(phase cycle)`) would pop at the wrap: not usable.
  (a) is the first test: one clip A/B with `MR_NEAR_BOOST` 0.3, `k_treeline` 13 h.

## 18. Light only: drops that only add light, no sky estimate (2026-12-11 night 11, MoodyBot `reports/night11/`, `experiments/rain_steady.py`; code in `work/` only, not in the patch)
- Order (user): in towns the drops should keep one look while the camera turns and tilts; "why do we need the sky
  estimate at all, shouldn't the exposure be enough?" Answer: the estimate exists because the rain is alpha blended
  (`a x drop + (1 - a) x background`), so a drop darker than the sky behind it pulls the sky down (§5). If a drop
  can never darken its background, the exposure alone is enough.
- T1 (2026-12-11 04:16): `SrcBlend = One; DestBlend = One; AlphaBlendEnable = true` in the `SceneRain` pass has no
  effect (the meter bars stay opaque against the sky): the engine's C++ state wins over the `.cfx` pass states.
- T2 (04:21): `Texture2D rnSceneTex : register(t6) = $SceneTarget;` in the rain pass makes the whole pass disappear
  (no drops, no dev view): the engine binds only its own slots and skips a draw whose shader asks for more. The rain
  pass cannot read the scene behind a drop.
- Additive without the blend state ("pseudo-additive", `MR_LIGHT_MODE` 1): output alpha `min(a, MR_ADD_EPS)` (0.02)
  and colour × `a / alpha`, so the engine's blend gives `background x (1 - alpha) + a x drop`: the drop adds its light
  and darkens the background by at most 2 %. No sky estimate, no 48 depth taps, no backdrop.
- Exposure (mod tools `imageLib.cfi`, `ComputeExposure`): `1 / (1.2 x 2^EV100)` with EV100 = log2(illuminance x c)
  minus a mild key compensation (`(clamp(log10(E c + 1), 0.1, 5.2) - 3) x 0.5 x hdrEyeAdaptation.z`), clamped: the
  exposure is about 1 / adapted **illuminance** (`rnHDRToneMapTex.y`), not 1 / luminance (`.x`, `avgLum`). The meter
  reads illuminance / luminance 29-66 depending on the view (street 29-41, treeline 43-66). A drop colour in avgLum
  units therefore still changes on screen with the view; `MR_ADD_UNIT` 1 uses `illum / MR_ADD_ILLUM_REF` (40), which
  keeps a drop at one screen brightness up to the key compensation.
- Meter (dev view 7, bar lengths): street 13 h sky share 0.11-0.17, `skyEst / avgLum` 7.4-12.9, treeline 0.31,
  8.4-20. In the OBS clip one meter unit is 3 px (`CV_ScreenSize` is not the 2560x1440 output: the unit
  `floor(CV_ScreenSize.y / 540)` came out 3, not 2), so dev-view layouts in pixels use `HPosition` directly.
- Rain contrast (temporal std / mean of 1.5 s still clips on the rigid pixels of a no-rain pass, frames with
  lightning dropped, median of 12 town views, dark / mid / bright third, relative to today): light only in avgLum
  units, gain 1: 0.92 / 1.30 / 1.38; illuminance units gain 0.5: 0.59 / 0.99 / 0.83; 0.35: 0.37 / 0.61 / 0.48.
  Noise: the same build differs up to 40 % per view between runs, and gain 0.7 measured below 0.5; hence the
  checkerboard A/B (`MR_SPLIT 2`, 64 px tiles, today and candidate in the same frames).
- New dial `MR_ADD_HAZE`: the added light in front of the sky / far haze × this share, weighted per pixel by its own
  depth (the backdrop's `hazeW` with `MR_SKY_FOG_DIST`): a per-pixel property, no screen estimate, so it does not
  depend on where the camera looks.
- **Screen brightness of a drop while the camera moves** (meter clips of build e1us, the meter in the half drawn with
  today's model; real 20 s yaw turns and 16 s pitch sweeps -20..+60 deg; drop colour x exposure, exposure taken as
  1 / illuminance; spread p95 / p5 of the readable frames): today street 13 h yaw 1.52x, pitch 2.15x; street 18.3 h
  yaw 3.70x, pitch 2.25x; treeline yaw 1.15x, pitch 1.83x. Light only in avgLum units would be worse (2.00x / 2.47x /
  4.11x / 2.47x / 1.41x / 4.23x); in illuminance units (`MR_ADD_UNIT` 1) 1.00x by construction, up to the key
  compensation of `ComputeExposure`. This is the user's "drops change while turning in town", measured. Two clocks:
  in the street-18 turn the sky share rises at once while the adapted illuminance first keeps falling and then
  climbs over ~1 s (MoodyBot `notes/night11/steady/meter_street18_yaw.png`); light only reads the same adapted value
  the exposure uses, so it has one clock.
- Look level (median of 12 town views vs today, dark / mid / bright third): avgLum unit gain 1 0.92 / 1.30 / 1.38;
  illuminance unit gain 0.5 0.59 / 0.99 / 0.83, 0.35 0.37 / 0.61 / 0.48; gain 0.85 haze 0.6 (e1h_a) 0.93 / 1.13 /
  0.90; 0.85 / 0.8 0.96 / 1.17 / 1.04; 1.0 / 0.5 0.64 / 0.88 / 0.67. The absolute level carries about ±30 % noise
  between runs (rain strength, wind); the balance inside a run (bright / dark) is robust: today 0.21, no haze dial
  0.29-0.31 (sky too strong), haze 0.5-0.8 0.20-0.22 = today's balance.
- Checkerboard A/B (`MR_SPLIT 2`, 64 px tiles of `HPosition`): no tile signature at all in the clips (neither the
  rain contrast nor the darkening only today's model can cause), cause open; the half split (`MR_SPLIT 1`) did show.
- Blind reviews (Fable, 9 pairs each: 5 tour rain views, 4 town views, sides random): e1h_a (haze 0.6) 5 : 4 for
  the candidate (Carbon on 4 of the pairs 2 : 2, its "dark streaks on the candidate" not found in a 1:1 crop); e1h_d
  (haze 0.4) 4 : 2. Every defect the reviewers named in round 2 was today's model: dark streaks against the bright
  sky and too-white blobs. Candidate weakness: at dusk / night the haze dimming also hid the drops against the dark
  sky -> `MR_ADD_HAZE_NIGHT` (0: the dimming scales with dayW).
- Trot (gate 4, night 11 r7: `k_ride` mounted, w only, 18 h `foggy_storm` rain 0.6, 15 s OBS clips; rain energy per
  frame = mean positive residual of the frame minus a 15 px box blur in the sky band, detrended): today (`eb1b359c`,
  with the §15 dither) cv 0.040, light only (e1h_a) 0.038; neither has a peak at the trot rhythm (largest 0.8-4 Hz
  line 5 % of the power in both). No new flicker.
- Blind round 3 (Fable, fresh, same 9 views): e1h_e (gain 0.85, `MR_ADD_HAZE` 0.4, `MR_ADD_HAZE_NIGHT` 0) preferred
  5 : 0 (one high), 4 without preference (pairs from two runs differ in cloud cover / rain amount); every defect named
  is today's (dark streaks on the bright sky, oversized white streaks). Look level vs today: town 0.98 / 1.17 /
  0.93, tour views 1.05 / 0.94 / 0.96.
- In Kutna Hora itself (night 11 r9, city cams `k_city_lane` / `k_city_market` / `k_city_square` from an OBS street
  probe; meter clips, p95 / p5 of today's on-screen drop brightness): lane by the church 13 h yaw 1.76x, pitch 1.57x;
  market with arcades 13 h 1.29x / 1.48x; square with gabled houses 18.3 h rain 0.6 3.67x / 1.21x. Light only in
  illuminance units: 1.00x by construction.
- Kutna Hora stills (Fable blind, 8 pairs): e1h_e preferred 4 : 2 (2 none); today's defects dark streaks on the sky
  and white blobs on roof silhouettes; e1h_e once drew thick, too-white streaks on a grey wall and flecks at a roof
  edge (big near drops, 13 h rain 1.0): additive light from large near drops can read as snow. Open tuning point.
- Near-drop cap `MR_ADD_AMAX` (the alpha that sets a drop's added light, capped): e1h_f (e1h_e + 0.35) vs today,
  Kutna Hora 0.99 / 0.79 / 1.09, tour views 1.01 / 0.87 / 1.25; blind round 5 (Fable, 5 town + 4 tour pairs) 6 : 2 for
  e1h_f (two high, three med; today's two low), every named defect today's (dark streaks on the sky, snow-like
  flecks at roof edges). The candidate's snow flaw is gone. Left: at night it is a bit weaker than today (today's
  backdrop lifts drops against the night sky too); a night gain would be the dial. Candidate for the user: e1h_f
  (`74b3c492`, NoFlyBy dev pak in `notes/night11/paks/e1h_f/`), code in `work/` only.
- Night gain `MR_ADD_GAIN_NIGHT` (gain x lerp(night, 1, dayW)): e1h_g = e1h_f + 1.6 built (`d23bf46e`); night stills
  (village street, Kutna Hora at 21.5 h) were spoiled by attacks on the hidden player in town; the usable pairs show
  no clear difference at sheet scale. Open: judge night rain by eye in play.

## 19. Bright drops below roof and crown edges: the bloom term (2026-12-11 night 12, MoodyBot `reports/night12/`, `experiments/rain_steady.py --set edge`; code in `work/` only)
- User (play test of e1h_f, 16:45): at roof edges and tree-crown edges, standing still, drops get brighter / darker
  with the vertical angle; in town the "bright" drops fall ~50 cm below the edge, then darken into the rest.
- Cause: light only still lit the drops with the bloom texture (`relN = bloomL / bloomAvg`, bloom at the drop over
  the mean of 5 fixed screen taps; `litCol = unitL x (tint x relN x (MR_LIT_BASE + MR_LIT_GAIN x litW) + amb)`). The
  bloom of the bright sky spreads a few dozen pixels below every edge, and its screen mean follows the pitch.
  Dev view 8 (false colour per drop, red = relN / 4) shows redder drops next to the roof edge and the bright upper
  wall than low in the street.
- New dials: `MR_ADD_BLOOM` (weight of the bloom term in light only; 1 = night 11, 0 = every drop lit alike) and
  `MR_ADD_BLOOM_T` (only the bloom above T x the screen mean lights a drop: lamps, fire).
- Measured (edge set: Kutna Hora lane, village street, treeline, 13 h rain 1.0, yaw 0 / 180, pitch -10 / 10 / 30 / 50;
  `edge_profile`: rain contrast in 0-14 px below the sky edge over 60-120 px below, 640 px frames; median of views with
  >= 80 edge columns): e1h_f rebuilt (fref) **2.13**, bloom 0 (b0) **0.55**, b0 + haze 1 (b0h1) 0.57. Single views
  3.8 / 5.3 / 3.7 -> 0.6 / 0.8 / 0.3. Crop of the village street at pitch +10: bright dense drops in front of the
  dark thatch just below the sky edge with fref, even drops with b0. The band is the bloom term.
- On-screen drop light (95th percentile over time minus the median per pixel, 90th percentile over non-sky pixels,
  nits) still differs 2-4x over the pitch ladder with b0 (fref 2-5x): the drop colour no longer depends on the
  screen, the rest is geometry (looking down shows more near drops against the ground). The wall-contrast metric
  (`dark` third) is confounded by the pitch (another third of the picture at every step).
- Lamp-only bloom `MR_ADD_BLOOM_T` 4 (bt4): median 0.66, but looking down the band is back (lane 2.9 / 2.1 / 2.8,
  street 1.4 / 1.9 at pitch -10): with little sky on screen the screen mean drops and the sky's bloom below an edge
  passes 4x the mean. A threshold on the screen mean cannot tell sky spill from a lamp; bloom 0 (b0) is the
  candidate, the lamp light needs its own test at night (R12).
- Dev view 9 (grey level per drop = log2(bloom / adapted illuminance), -16..+4): by day every drop reads white (above
  +4: the bloom texture and `rnHDRToneMapTex.y` are on different scales), at night dark grey; the scale needs a
  wider range before it can tell sky spill from a lamp. Not pursued (night 12).
- Night (tour night street, Kutna Hora lane / square 21.5 h rain 0.8), fref vs b0: rain contrast alike (street
  0.040 / 0.038, square 0.040 / 0.041 / 0.055 / 0.062 dark third; one fref lane view 1.4 = a passing light), the
  stills alike at sheet scale; no lantern or torch next to the drops in these views, so the lamp light of the bloom
  term (R12) stays unjudged. Candidate: b0 = e1h_f + `MR_ADD_BLOOM` 0 (`83aff309`, `notes/night12/paks/b0/`).

## 20. Fly-by as a slant of the falling drops (motion slant, `MR_MOVE_TILT`) (2026-12-11 night 12, MoodyBot `experiments/flyby_cam.py` / `flyby_speed.py`, `reports/night12/sbs_flycam_*.mp4`; code in `work/` only)
- User (16:45): the fly-by drops draw over the falling drops, two noise layers (vertical rain, horizontal fly-bys);
  ideal: the drops that were falling turn towards the camera; subtle at every speed, none on foot, running, trotting.
- New: `MR_MOVE_TILT` / `MR_MOVE_START` / `MR_MOVE_FULL` (7 / 16): the VS shears the rain cylinder towards the
  camera's direction of travel by tilt x smoothstep(start, full, spd) per metre of height (spd = displacement per
  frame x 100, as the fly-by); the PS rain-shadow reconstruction gets the same shear. Drops ahead of the camera lean
  along the view axis (little change in the centre), drops to the sides lean towards the centre top: the rain comes
  at the camera, no second layer.
- Gate: measured ~80 rendered fps in the dolly runs (spd = 1.25 x true m/s): walk 1.5 / trot 3.5 / run 5 m/s give
  spd 1.9 / 4.4 / 6.3 < 7 = no slant; gallop 7 m/s 8.8 (smoothstep 0.10), boosted 11.5 m/s 14.4 (0.92). At 60 fps
  a trot is spd 5.8 (none) and a gallop 11.7 (0.53). (Corrected 2026-12-12: the first version had 0.03 / 0.84 / 0.38.)
- **Probably too timid** (computed 2026-12-12; the user has not ridden with hm3 yet): with tilt 0.3 that is a slant of 1.8 deg at a 7 m/s
  gallop (80 fps) and 15 deg boosted; with the in-game values of CLAUDE.md section 3 (gallop 6.6, boosted 11.5) it is
  0 and 8.5 deg, so a normal gallop shows nothing. Next: start 5, full 10, tilt 0.5 (about 7 deg at 6.6, 27 deg boosted).
- Free camera flight 2 m over the meadow, pitch 12, rain 1.0 (`flyby_cam.py`, sky behind the drops), streak picture
  (max - median of 10 frames): NoFlyBy = falling streaks with the wind slant; today's fly-by layer adds long thin
  radial lines over them (the two layers); tilt 0.3 / 0.5 at 11.5 m/s: the side streaks lean more, no extra lines.
  Builds: fly `bfe605bc`, mt3 `b65f0e70`, mt5 `1673a0d9`, mt5f `6c909176` (0.5 + fly-by P 0.03, not compared yet).
  Judging needs the eye on the clips (2x2: NoFlyBy | fly-by / tilt 0.3 | tilt 0.5 at 7 / 11.5 / 14 m/s).
- Not usable: the dolly ride from `kutna_ride` (into trees within 4 s at 11.5 m/s), a structure-tensor streak angle
  (reads branches and cloud layering, not the rain).
- Per-frame speed has no frame-time constant: frame-time jitter moves the slant (+-8 % at 80 fps); not seen in the
  clips, watch for it in play.

## 21. Light only without bloom in play: steady, but no rain against the sky (2026-12-12, user on hm3 `cbbf961c`)
- User: beautiful, no flicker, the same at every angle; but the rain cannot be told from the sky, looking up shows
  practically none, and it reads weaker overall.
- Edge set (section 19, 19 views, medians), rain contrast dark / mid / bright third: fref 0.094 / 0.026 / 0.009, b0
  0.105 / 0.026 / 0.007, b0h1 (`MR_ADD_HAZE` 1) 0.109 / 0.026 / 0.008. The bright third hardly moves when the light in
  front of the sky goes up 2.5x, so it is the noise floor of the metric: it cannot judge rain against the sky.
- Computed from the tuning values (day, hm3): a drop adds at most min(a, 0.35) x 1.3 x 0.85 x 0.4 x 1.9 x illum / 40 =
  0.007 x illum; an overcast sky is illum / (pi 5^s) = 0.19 / 0.11 x illum at sky share 0.33 / 0.67: 4-7 % for the
  strongest drops. 0.6 of that loss is our own `MR_ADD_HAZE` 0.4, chosen from blind stills reviews.
- The test views read 3 nits on the dark third and 81 on the bright one (medians): one fixed drop light cannot show on
  both. The weight in front of the sky has to come from the pixel's own depth (`hazePx`), which does not move with the
  camera; what it can bring back is a change of strength where a drop crosses an edge. Above 1 not tried yet.
- Test builds (2026-12-12 13:50, `notes/night12/paks/`, all without the bloom term, gain 0.85 -> 1.05, motion slant tilt
  0.5 / start 5 / full 10): sky10 `e35c809f` (`MR_ADD_HAZE` 1.0), sky15 `860d13d3` (1.5), sky20 `5b4b7ab1` (2.0).
  Against hm3 the drop light is 1.24x in front of walls and 3.1x / 4.6x / 6.2x in front of the day sky; at night the
  dial has no effect (`MR_ADD_HAZE_NIGHT` 0). Installed for the user's eye: sky15. Question: is the change of
  strength at a roof edge visible, and which step reads right against the sky. Not judged yet.
- **User on sky15 in play (2026-12-12 evening): "exactly what I wished for"; the change of strength at edges is
  invisible.** So a per-pixel weight in front of the sky above 1 (`MR_ADD_HAZE` 1.5) solves the conflict of this
  section. sky10 / sky20 were not needed. The ride (motion slant) was not mentioned.
- Wish: about 10 % more rain overall. Build sky15p `9fc9b713` (18:19, installed 18:20) = sky15 with density x1.10 at
  all five levels (0.1155 / 0.22 / 0.286 / 0.352 / 0.55) and `MR_ADD_GAIN` 1.05 -> 1.10; size, length, caps unchanged so
  near drops do not turn into snow. Computed about +15 % added light in total (1.10 x 1.048), by night too.
- **User on sky15p (2026-12-12, play 18:30-21:53): rain practically gone, only faint drops on the darkest surfaces.**
  Back to sky15 at 21:57. The pak is not the cause: the pixel shader binaries the game ran (user cache, hm3 / sky15 /
  sky15p) were unpacked and disassembled; sky15p differs from sky15 only in the density constants (log2 of 0.1155 /
  0.352 / 0.55 ...) and the gain (1.05 -> 1.10, in front of the sky too). In the same scene it can only show more rain.
  - What differed is the weather: that session had showers (`cloudy_frequent_showers_B` / `cloudy_frequent_showers`,
    usually rain 0.06-0.25) from 05:47 and a storm that had only begun to blend in at 10:46 (play ended 11:19). The rain
    intensity is not in the log, so this is the likely reason, not a proven one.
  - 22:01 the same storm (exit save, day 77 11:58, `foggy_storm_B`) loaded with sky15: rain there at once and clearly
    visible. Then sky15p
    in the same storm after the same load (22:04 exit save): rain there at once too. **User decision: sky15p stays.** So the pak was not
    what took the rain away; restart + load brought it back. All four rain shaders of the cache (scene rain and occlusion,
    VS and PS) are equal between the two paks except for the density and gain constants above. Before the restart NPCs
    complained about rain that was not there under a storm sky: that is the known picture of an engine rain at or below
    0.01 (drawn as nothing, NPCs still comment; MoodyWeather FINDINGS sections 11 and 17: rain follows the cloud field
    overhead, a storm without a cloud rebuild rains late; a load builds the clouds new and rain is there in seconds).
    Likely, not measured: the intensity of that session is not in the log.
- How to check what the game runs: the user cache file `cgpshaders/posteffectsgame@scenerainps` is `CPCK`, u32 10, u32
  1, u32 packed size, u32 unpacked size, then classic LZSS (4096 ring, start 0xFEE, 3-18 byte matches); unpacked: 12
  bytes + a DXBC container that `dxcompiler.dll` disassembles. Between dev builds the `posteffectsgame.cfxb` differs only
  in stamps (90 bytes); the tuning values are in `moodyraintuning.cfib`.
- **Adopted into the patch (2026-12-12 22:09)**: sky15p values are the release values; `NoFlyBy` also sets `MR_MOVE_TILT`
  0. Check: the disassembled scene rain and occlusion shaders (PS + VS) that ShaderCacheGen wrote for the main build have
  0 differing lines against the binaries the game ran with sky15p (the compiler's own output lies in the mod tools'
  `USER_ShaderCacheGen/shaders/cache/d3d12/cg?shaders/`, so a release build can be compared with a dev build without the
  game). NoFlyBy has not been seen in game. Cost of the new look not measured (no 48 depth taps any more, so it should
  not be higher).
- **Release build 1.4.0 (2026-12-12 22:13)**: the four scene rain shaders of the main build are again DXIL-identical to
  the user cache of the play install (sky15p `9fc9b713`).

## 22. Lamp light without the edge band: warm part of the bloom (2026-12-13, offline study on the OBS PQ clips of nights 9-12 + dev build; code in `work/` only, not yet judged in play)
- User: the light of lanterns, windows and fire on the drops is missed since `MR_ADD_BLOOM` 0 (section 19); bring the
  bloom back filtered, without the band below roof edges.
- **The bloom texture is in scene units** (corrects "bloom / avgLum = 0.000" and the "different scales" of section 19).
  `HDRPostProcess.cfx` blends `lerp(scene, bloom)` before the exposure; no threshold in that blend or in the blur
  pass. Check from the dev view 9 clips (drop = 0.2 x illuminance x level): log2(bloom / illuminance) read back about
  -4.2 at a roof edge by day (expected from the picture -3.4) and -4.7 at lit windows at night (expected about -3):
  within about 1-2 stops, not orders of magnitude. View 9 looked white by day because its grey is as bright as the sky.
- So no screen mean is needed. The mean was the second cause of section 19's failure: it follows the pitch, and looking
  down it fell so far that the sky spill passed `MR_ADD_BLOOM_T`.
- **Filter**: bloom is a sum of sources, so the neutral part is subtracted, not compared:
  `lamp = max(R - MR_LAMP_WARM x max(G, B), 0)`. A lamp next to the sky keeps its own light, the sky alone gives 0.
- Measured on blurred linear frames (640 px, two Gaussians 2 / 6 px as a stand-in for the bloom; graded picture, so
  R / G is approximate). R / G: grey day sky 0.9-1.0, pink dusk sky in rain 1.1-1.3, ochre and red walls up to 2.4,
  torches / windows at night 4-13, deep red dawn 2.6 (fog, no rain).
- Drop light from lamps in units of the drop's own light (gain 3, cap 32; p99.9 / p99 of the picture):

  | view | warm 2.0 | warm 2.5 | warm 3.0 |
  |---|---|---|---|
  | night street (windows) | 4.0 / 2.0 | 3.5 / 1.6 | 3.0 / 1.2 |
  | night lane, torch | 6.4 / 3.8 | 5.7 / 3.6 | 5.0 / 3.2 |
  | night square, stalls | 5.0 / 4.4 | 4.9 / 4.0 | 4.7 / 3.8 |
  | night lane, no lamp | 0.36 / 0.01 | 0.25 / 0 | 0.13 / 0 |
  | 13 h roof edges (9 views, sky / tree included) | 0 | 0 | 0 |
  | 13 h market, red wall | 0.08 / 0.02 | 0.03 / 0 | 0 |
  | 18.3 h, pink sky (8 views) | <= 0.16 / 0.06 | <= 0.06 / 0 | 0 |
  | red dawn in fog, no rain | 2.5 / 2.2 | 1.1 / 0.3 | 0 |

  Chosen 2.5: a deep red sky during rain is the only case left that could light an edge; 3.0 removes it and costs
  10-25 % of the window light.
- A sky-edge detection for the bloom (the user's other idea) was not needed: the colour alone gives 0 at every edge
  measured in rain, and an edge test would dim a lantern that hangs near a roof edge.
- By day and at dusk a lamp adds next to nothing: in scene units it is weak against the daylight. Physically right;
  if lamps should show at dusk, the gain is the dial.
- Dials: `MR_LAMP_GAIN` 3 (0 = off), `MR_LAMP_WARM` 2.5, `MR_LAMP_CAP` 32, `MR_LAMP_GOLD` 0.35 (least green, so a deep red glow
  reads orange). `MR_ADD_BLOOM` stays 0.
- Builds (`notes/lamp_2026-12-13/paks/`): off `c02724c8` (gain 0; its scene rain PS has 0 differing lines against the
  one the game ran with sky15p), lamp3 `0463e876` (one more texture sample, +280 bytes), lamp6 `f3b4efc6` (gain 6).
  **Installed for play: lamp3** (2026-12-13 00:3x). Questions for play: lamps strong enough, colour right, edges still even, also
  at dusk. Cost not measured (one sample, only on pixels with a drop).

## 23. Cost anatomy and two cost levels (2026-12-14, MoodyBot night 13 block O; Nexus report from a GTX 1060; code in `work/` only)
- **Report** (Nexus comments 2026-12-12 / 13, GTX 1060 6 GB, i7-7700, "same location during rainy weather"):
  vanilla 31 fps, MoodyClouds only 29, MoodyRain only 20, both 18. In frame time: rain +17.7 ms, clouds +2.2 ms,
  both +23.3 ms over vanilla. Versions, resolution, preset and upscaler not given. On our system (2560x1440, RTX
  5070 Ti class) the rain costs ~1.1 ms and the clouds 2-4 ms: the ratio is reversed.
- **Anatomy (code)**: per pixel of every rain layer 2 sector slots x 4 column grids x 3 cells; per grid ~9 integer
  hashes (`RainHashU`, 2 multiplies each, `RainRand` +1), per cell 2 and 7 more when the cell holds a drop: ~150
  hashes, ~450 32-bit integer multiplies per pixel and layer. Pascal (GTX 10xx) has no full-rate 32-bit IMUL (it is
  built from ~3 XMAD instructions), Turing and later run it at full rate: a likely reason why the rain is so much
  dearer on that card. The sector blend weight of the second slot is 0 on ~60 % of the pixels, yet its drops were
  generated and multiplied by 0.
- **Measured** (MoodyBot night 13 O1; K2, refocused, Trosky `t_castle_glade` 13 h, `foggy_storm` rain 1.0, paired
  `r_Rain` 0 -> 2, two runs per view, one launch per build; ms, mean of the two runs, mixed / sky):

  | build | what | mixed | sky |
  |---|---|---|---|
  | vanilla rain | pak off | 0.11 | 0.13 |
  | ruler | `MR_RULER` 1: no drop generation, everything else on | 0.12 | 0.08 |
  | base | work = 1.4.0 + lamp light (`MR_LAMP_GAIN` 3) | 1.10 | 1.17 |
  | base again | drift check, last launch | 1.10 | 1.16 |
  | rel | = 1.4.0 (lamp off) | 1.08 | 1.19 |
  | slot | `MR_OPT_SLOT` 1 (exact) | 0.84 | 0.96 |
  | hash | `MR_OPT_HASH` 1 | 0.83 | 0.97 |
  | **l1** | slot + hash | **0.72** | **0.78** |
  | nosh | `MR_SHADOW` 0 | 1.04 | 1.14 |
  | occ1 | `MR_OCC_TAPS` 1 | 1.05 | 1.20 |
  | g3 | l1 + `MR_GRIDS` 3 | 0.58 | 0.64 |
  | g2 | l1 + `MR_GRIDS` 2 | 0.52 | 0.50 |
  | c2 | l1 + `MR_CELLS` 2 | 0.65 | 0.70 |
  | e45 | l1 + `MR_SEC_EDGE` 0.45 | 0.62 | 0.62 |
  | **lite** | l1 + grids 2, cells 2, edge 0.45, no shadow, 1 occlusion tap, no lamp, no curtains | **0.35** | **0.35** |
  | lite1 | lite + 1 grid | 0.22 | 0.27 |

- So ~90 % of the rain's cost is the drop generation (base - ruler = 1.0 ms); the lighting, occlusion (5 taps cost
  nothing measurable), rain shadow (0.06 ms) and the lamp sample (~0) are small. Level 1 (`MR_OPT_SLOT` exact,
  `MR_OPT_HASH` same statistics) takes a third off (-0.38 ms); on Pascal the hash part should weigh more. Lite takes
  70 % off. Launch spread: base and base again within 0.01 ms.
- Rough transfer to the reporter's card (his +17.7 ms for our ~1.1 ms, factor ~16, a guess): level 1 ~11 ms, Lite
  ~5.5 ms, lite1 ~4 ms, vanilla rain ~1.8 ms. Not measured on Pascal.
- Next (night 13): `MR_OPT_NOISE` (one-multiply hash for the smooth noises, ~40 % of the hashes left after l1),
  `MR_DROP_FAR` (far layers as a veil only) for Lite; look A/B of l1 and Lite (O2).
- **O1b** (same conditions, 06:20-07:05): `l1n` (l1 + `MR_OPT_NOISE`) 0.70 / 0.78 (= l1: nothing on this GPU), `litn`
  (lite + noise) 0.37 / 0.34, `litf` (litn + `MR_DROP_FAR` 10 m + `MR_VEIL` 0.03) 0.37 / 0.33, `litf6` (6 m, veil
  0.04) 0.31 / 0.32. The far-layer cut saves nothing measurable: the cost sits in the near layers (they cover the
  screen), or the clip w is not the layer distance. Lite floor on this GPU ~0.35 ms (ruler 0.1 + generation 0.25).
- **Look of the cost builds (O2, 2026-12-14 07:03-08:15)**: `rain_steady.py` town set (Kutna Hora outskirts, 12
  stops, 13 h rain 1.0 / 18.3 h rain 0.6) per build. Rain contrast (temporal std / mean of 1.5 s still clips, median
  of 12 views, dark / mid / bright third, x base): l1n 0.97 / 1.00 / 1.14, litf 1.08 / 1.62 / 1.08, vanilla rain
  1.03 / 1.28 / 1.05. Streak pictures (per pixel max - median of 12 frames, `MoodyBot/notes/night13/streaks.py`), 5
  views x 4 builds, blind sheet to a Fable subagent and to agy Gemini 4 Carbon (medium): both picked vanilla as the
  one different tile in every row (longer, softer, wider streaks, no fine far drops) and found base = l1n = litf;
  borderline only "litf slightly sparser" (both) in one view and "l1n fainter far drops on one roof" (Carbon) /
  "a touch dimmer" (Fable) in another, read by both as clip variation. **Level 1 = l1n** (`MR_OPT_SLOT`,
  `MR_OPT_HASH`, `MR_OPT_NOISE`), 0.70 / 0.78 ms instead of 1.10 / 1.17. Lite in stills is close to the full look;
  its sector seams (`MR_SEC_EDGE` 0.45) and the missing curtains need a check in motion.

## 24. A rainbow in the rain (2026-12-14, MoodyBot night 13 block X; code in `work/` only)
- The tester's hint "look at Red Dead Redemption 2": no public source explains RDR2's falling rain; the one Rockstar
  talk (SIGGRAPH 2019, sky / clouds / fog) is summarised as a rain map next to the cloud map, rain fog under dense
  clouds and **rainbows as a light source scaled by the droplet density** (MoodyBot `notes/night13/rdr2_rain.md`).
  The other leads are already in MoodyRain (light-only drops, curtains, veil) or MoodyClouds (rain shafts).
- `MR_BOW` (strength, 0 = off): every pixel of a rain layer (not only the drops) adds
  `RainBowColour(angle from the antisolar point) x sun luminance (CV_SunColor, x sun above the horizon) x layer rain
  density x fade`; primary bow 40.5 (violet) - 42.5 deg (red), secondary 50 - 53.5 deg reversed (`MR_BOW_SECOND`),
  a glow inside the primary (`MR_BOW_INNER`); occluded like the drops (centre occlusion tap); dev view 10 draws it at
  a fixed strength. View direction from the cylinder coordinates (`sceneRainMtx x baseTC`).
- In game (X1, Kutna Hora `k_treeline` spot, `cloudy_frequent_showers` rain 0.6 at 17.5 and 18.5 h, four headings):
  facing away from the sun both bows appear where they belong (the geometry of dev view 10 matches); facing the sun
  nothing. `MR_BOW` 1 subtle, 4 strong. Flaws: the bow runs down over the grass right in front of the player (the
  nearest layers), the inner glow lays a grey veil on the ground at 4, the secondary is nearly as strong as the
  primary. Pass 2 (`bow2n` / `bow3n`): secondary 0.3, inner glow 0.03, faded in over the nearest 12 / 20 m
  (`MR_BOW_NEAR`). Only sunlit showers show it: in storm and overcast rain the sun colour is ~0.

## 25. Lamp light in game: the warm test is too strict (2026-12-14, MoodyBot night 13 block L)
- L1 (no lamp / lamp3 / lamp6, `rain_steady.py` night + city sets): the lights in the night views are mostly torches
  carried by walking NPCs, so launches are not comparable by eye. Drop energy (max - median luminance, nits) next to
  a static lit window in `k_street_night_rain`: lamp3 0.0080, lamp6 0.0086, i.e. no lamp light on the drops there.
- Dev view 11 (new: every drop drawn opaque, red by its lamp share, grey without) at `MR_LAMP_WARM` 2.5 (shipped
  candidate) and 1.5, share of moving (drop) pixels that come out red-dominant (R > 3 G) in 1.5 s PQ clips:

  | view | warm 2.5 | warm 1.5 |
  |---|---|---|
  | street with lit windows | 0.19 | 0.31 |
  | lane with a torch | 0.56 | 0.90 |
  | town square, stalls | 0.07 | 0.93 |
  | square, other way (lanterns) | 0.00 | 0.81 |

  (Torch flames themselves count where they move.) At 2.5 the lamp term almost never acts in game: lantern and window
  light in the game's bloom is not red enough (the 2.5 came from graded OBS frames, section 22). At 1.5 the drops near
  lanterns and in the lit square pick it up.
- Candidate for the winner: `MR_LAMP_WARM` 1.5 with gain 3 (`win` = level 1 + warm 1.5). Before it can stay: the
  roof-edge band by day (section 19) must not come back (W1: edge set win vs base).
- Rainbow pass 2 (X2, 13:15-13:29): `bow2n` / `bow3n` (secondary 0.3, inner glow 0.03, near fade 12 / 20 m) are calmer
  and the ground veil is gone, but they show the real fault: besides the big arc in the sky there are short bright arcs
  low beside the trees, lower than the sky arc. The direction came from the raw cylinder coordinates, while the
  vertex shader shears the cylinder by the wind slant (and motion slant, wobble): for the near layers (radius of a few
  metres, height of several) that is metres, many degrees of bow. Fix: the direction from the drop's world position as
  the VS builds it (the same terms as the rain shadow); `bow2s`, X3.
- X3 (14:20-14:26, `bow2s`: direction from the sheared world position): nearly unchanged. The short bright arcs low
  beside the trees stay, and they also show facing 90 deg away from the antisolar point, where a 42 deg bow cannot be
  in view: they are wrong geometry from the nearer layers (the big arc high in the sky at 18.5 h is plausible). Cause
  not found (the cylinder may not be centred on the camera, or its coordinates are not plain metres for the inner
  layers). X4: the bow on far layers only (`MR_BOW_NEAR` 60 m, `bow2f`). Further idea: the view direction from the
  pixel's screen position (inverse view-projection) instead of the cylinder coordinates.
- **W1 (13:53-14:20), winner `win` = level 1 + `MR_LAMP_WARM` 1.5, at roof and crown edges by day** (`rain_steady.py
  --set edge`, 13 h rain 1.0, pitch ladder; `--edge` band profile): median `band_ratio` (rain contrast in the first 14
  px below a sky edge / 60-120 px) win 0.53 over 15 views, base (warm 2.5) 0.52 over 16; the section-19 band was 2.13.
  So the lower warm threshold does not bring the edge band back by day. `win` (`0f3490d1`) is the rain winner of the
  night.
- Cost of `win` (W2, with clouds sc7, 2 runs): storm mixed +0.79 / +0.71, sky +0.78 / +0.75 ms (base 1.10 / 1.17):
  level 1 holds with the lamp at warm 1.5.
- X4 (15:10-15:17, `bow2f`: far layers only, `MR_BOW_NEAR` 60 m): the big arc high in the sky disappears, the arcs low
  beside the trees stay (fainter). So the low pair is the far layers' bow: with the sun 25-35 deg high the primary
  (42 deg) and secondary (51 deg) stand low and meet the horizon to the side of the antisolar point, where their legs
  come down in front of the near trees and grass as two parallel coloured strips (as real rainbow legs do in front of
  near ground). The big sky arc came from the near layers and is the wrong one; the earlier reading was reversed.
  Not in the winner (an experiment for the user's eye): `bow2f` `3ec1797a` to try. Open: why the near layers put the
  bow elsewhere (their cylinder coordinates); the screen-position direction would settle it.
- **X5 (15:28-15:34, `bow2v`: view direction from the pixel's screen position through `CV_InvViewProj`)**: every layer
  now draws the same bow: a full double rainbow (primary and the fainter reversed secondary) across the sky with its
  legs down to the ground, facing away from the sun in sunlit showers. The cylinder coordinates were the fault (inner
  layers). At `MR_BOW` 3 it is very saturated; `bow15v` (`d55a0c1c`, on top of the night winner, strength 1.5) is the
  pak to try in play (`MoodyBot/notes/night13/winner/try_rainbow/`). Cost not measured (it runs on every layer pixel
  only while the sun shines and the bow is in view).

## 26. Lamp light stronger: gain 5, then 10 (2026-12-19, user in the in-game tour; code in `work/` only)
- User, after the night rain stops (Kutna Hora square, lanterns, `win` = gain 3 at warm 1.5): the light of lamps on the
  rain may be a bit stronger. In town the user has to carry a torch because of the guards, on thieving tours it is
  fully dark: both cases count.
- Build `d1596e12` = `win` with `MR_LAMP_GAIN` 5 (lamp part x1.67, cap 32 unchanged; the code differs from `win` only
  inside the rainbow branch, which is off). Installed for play 16:14-16:59.
- A series of stills at the lanterns was useless (passers-by with torches and the player's torch moved through the
  picture). Compared on a save of the user at a quiet spot instead (wall torch, window, candle; 02:20, `foggy_storm`,
  rain 0.8, OBS PQ clips, with and without the player's torch). Paks and build scripts: `notes/lamp_2026-12-19/`.
- **Gain 5 is not visibly different from 3**: two launches with gain 3 differ as much as 3 and 5 (mostly 10-25 %).
- Sweep build (gain 0 / 3 / 5 / 10 / 20, 1.5 s each, in one clip; drop energy of one-frame events, order of the steps
  fitted, both clips agree on the phase), window + candle region:

  | | 0 | 3 | 5 | 10 | 20 |
  |---|---|---|---|---|---|
  | no torch | 5.1 | 6.3 | 7.4 | 7.4 | 8.8 |
  | player's torch | 8.5 | 13.0 | 13.2 | 19.0 | 23.0 |

  The dark side away from the lamps stays at 1.2-1.4 for every gain without a torch. Each step is one short window, so
  single values are good to about 10-20 %.
- **The look is not decided.** The first comparison sheet (maximum of 24 frames, 6 nits shown as white) was made to find
  the drops and is far overexposed; more lit drops at gain 10 show there. In single frames at normal exposure (OBS SDR
  tone map, `MoodyBot/notes/lamp19/lampen_echt.png`) the rain is hardly visible at this spot with 3 or 10, and the two
  cannot be told apart. Only play in HDR and motion can judge it.
- **Gain 10 installed for play** (`fcb64bb3`, 2026-12-19 16:59), on the measured steps above, not on a look verdict. Stills in a lane at 13 h and 20:48 and against a red sky at 20:36: no bright band at roof edges or
  crowns seen. The sweep clips by day were too noisy to measure it.
- **Adopted into the patch as 1.5.0 (2026-12-20)**: the values of `fcb64bb3` (level 1, `MR_LAMP_WARM` 1.5, `MR_LAMP_GAIN` 10), which the user
  played with since 2026-12-19. Check: the four scene rain shaders in the user cache of the play install are DXIL-identical to the
  release build. `NoFlyBy` of 1.5.0 not seen in game. Cost: `win` (gain 3) of section 25, gain 10 not measured on its own.

## 26. Lite on 1.5.0 (2026-12-21, MoodyBot night 14 X9, dev pak `e60105bd`, nothing measured for cost)
- 1.5.0 + `MR_GRIDS` 2, `MR_CELLS` 2, `MR_SEC_EDGE` 0.45, `MR_SHADOW` 0, `MR_OCC_TAPS` 1, `MR_CURTAIN` 0 (lamp light kept).
  Tour stills (`k_treeline_downpour`, `k_street_night_rain`) against the installed full build, blind (Fable): in the
  downpour the Lite take showed more visible streaks than the full take (take variance of the weather, the full build
  draws more drops); the night street too dark to judge at sheet size. No visible loss found. Test pak and note in
  MoodyBot `notes/night14/lite/`.
- Release-style build since 2026-12-22: variant `Lite` in `tools/build.py` (`dist/MoodyRain-1.5.0-Lite.zip`, pak `d06a13ba`), shader
  code and values equal to `e60105bd`. Not run in game as this build. Open before a release: cost on 1.5.0, night rain at
  lamps, page text.

## 27. Lite in motion against 1.5.0 (2026-12-23 11:08-11:48, MoodyBot night 15 block C3, clouds Lite in the same takes)
- Downpour at the tree line (17.6 h, rain 1.0) and the village street (20.6 h, rain 0.7), OBS PQ clips, frames side by side: Lite
  (`d06a13ba`) and the full build could not be told apart; the one guess was wrong. In the street the rain is hardly visible in either
  build at that light (window lamps only, no street lamp in view), so night rain at lamps was taken
  again the same day: two fixed lanterns in Kuttenberg (22 h, rain 0.8, OBS PQ clip, brightened frames side by side): no difference between Lite and
  the full build, glow on the wet ground and around the lanterns the same; single drops are hard to see in both.

## 28. Cost of 1.5.0 and Lite (2026-12-23 12:29-13:37, MoodyBot night 15 block D, user's go)
`clouds_cost.py --cvar r_Rain --weather foggy_storm --runs 2`, refocused state, Trosky `t_castle_glade`, 13 h, rain 1.0, clouds 1.2.0, RTX 5070 Ti,
2560x1440; ms per frame, rain on minus off, mean of two runs (mixed / sky):
- vanilla 0.20 / 0.13, **1.5.0 0.61 / 0.67, Lite 0.26 / 0.28**. So 1.5.0 costs about 0.45 ms more than the game's rain, Lite about 0.1 ms.
- 1.5.0 is cheaper than 1.4.0 in night 13 (1.01-1.18, section 23) and than its own dev winner (0.71-0.79, section 25). The page says "about
  0.75 ms in a storm, vanilla about 0.1": still on the safe side.
- The two vanilla runs in the mixed view differ by 0.19 ms (0.29 / 0.10), so differences below 0.2 ms mean nothing here.
