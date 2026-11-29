# Changelog

## 1.0.0
- **Procedural Rain Drops**:
  - The tiled streak texture is replaced by drops generated in the shader. Every drop has its own random position, length, width and brightness; nothing repeats sideways and there are no dotted lines.
  - Streak length follows the fall speed (motion blur). Far drops are widened to the pixel size instead of flickering.
- **Parallel Rain**:
  - All rain layers now lean in the same direction with a third of the vanilla wobble (vanilla gave every layer its own slant, making the layers readable as separate planes).
  - Removed the vanilla sideways drift that made the layers rotate around the player like walls.
- **World-Anchored Parallax & Depth Field**:
  - The rain is anchored in world space, so drops pass you when walking sideways.
  - Each layer acts as a slice through a world-fixed rain volume: walking or riding forward, drops fade in and out instead of walking along with you.
- **Independent Columns**:
  - Narrow columns with their own fall speed (0.625×–1.375×), per-layer seeds and ±12 % layer speed.
- **Light, Day & Night**:
  - Drops act as small lenses (brighter core lit from above, darker rim) instead of using the vanilla refraction texture.
  - Drops are lifted above the background brightness so rain stays visible in daylight; the boost fades at dusk and night.
- **Atmospheric Distance**:
  - Distant drops are softer and slightly denser for a hazy background.
- **Rain That Ebbs & Fly-By Drops**:
  - When the rain ends, the drops thin out and fade with the engine's rain intensity instead of being cut off.
  - Running or galloping forward, a few drops stream past the camera from the point of travel (subtle, grows with speed).
