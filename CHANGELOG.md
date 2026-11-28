# Changelog

## 1.0.0
- **New Streak Texture**:
  - 197 streaks in three classes (faint mist, soft mid streaks, few wide translucent near drops) with a minimum sideways gap, so tiled copies never merge into thick lines; fine vertical haze and a matching refraction normal map.
- **Parallel Rain**:
  - All rain layers now lean in the same direction with a third of the vanilla wobble (vanilla gave every layer its own slant, making the layers readable as separate planes).
  - Removed the vanilla sideways texture drift that made the layers rotate around the player like walls.
- **World-Anchored Parallax & Depth Field**:
  - The streak texture is anchored in world space, so drops pass you when walking sideways.
  - Each layer acts as a slice through a world-fixed rain volume: walking or riding forward, drops fade in and out instead of walking along with you.
- **Independent Drops**:
  - Narrow texture columns with their own fall speed (0.625×–1.375×), phase and brightness, cross-faded without seams; chain breaking against dotted lines; empty columns; slow fade-in/out near the camera; per-layer offset and ±12 % layer speed.
- **Atmospheric Distance**:
  - Distant layers are softly blurred and slightly denser for a hazy background.
