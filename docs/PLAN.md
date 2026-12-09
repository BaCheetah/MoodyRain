# MoodyRain — Plan

Measured facts live in [FINDINGS.md](FINDINGS.md); this file holds what is open.

## Next: look ideas after the five rain levels (night-8 review, 2026-12-08)
The five look levels at the steps of the rain sound (`RainLevelW` / `RainCurve5`, `MR_STEP_SHARP`, findings §12) and
the gentler slant are in `## Unreleased`. What comes next, each behind its own `MR_*` value (0 = today's look) so an
A/B shows it:

- **R5 Near drops in the top levels**: the nearest rain layer (`fFar` near 0) gets bigger, longer drops at strong rain
  and downpour (`MR_NEAR_BOOST`). Changes the approved downpour, so it starts off.
- **R7 Veil as drifting sheets**: a faint veil in the drop colour, only at the top levels (`rainLv.z²`, zero up to
  moderate rain), modulated by the curtain noise so it reads as passing sheets, at most 0.015-0.02. The earlier even
  veil was rejected as a grey wash. Rain curtains *in the distance* are not this: they belong to MoodyClouds (its
  PLAN, rain curtains), because the scene rain is only drawn around the camera and only while it rains there.
- **R9 Speed tiers**: the fast drop columns only fill in with the level, so light rain falls visibly slower
  (the fall speed per column is fixed, the columns are gated instead; needs a density renormalisation).
- **R11 Curtain strength per level**: `MR_CURTAIN` scaled with the level, so drizzle is even instead of near-empty
  bands and the passing sheets become one more sign of heavy rain.

## Cost, turned into look
The rain costs about 1.0 ms in a downpour. Savings go first into the look ideas above:

- **R8 Early-out**: pixels without a drop skip the lighting block (bloom taps, `skyFrac` depth taps, tone map
  taps). Estimate 0.1-0.3 ms. Vanilla lines between must not use implicit gradients.
- **R12 Bloom terms**: `relN`, `litW` and `tint` barely act (`rnHDRFinalBloomTex` ~0). Test at night next to a fire
  and a lantern with `MR_LIT_GAIN` / `MR_LIT_BASE` 0 against the release; if nothing changes, drop the 6 taps per
  drawn pixel.

## Tools
- **R10 Dev view row 6**: the rain level (0-4 and the blend) as a readout in the debug view, for calibration.
