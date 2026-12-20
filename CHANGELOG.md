# Changelog

## 1.5.0
- **Lamps Light the Rain Again**: at night, drops near lanterns, torches, fires and lit windows pick up their warm light again, stronger with your own torch. Only warm light counts, so the bright band below roof edges that 1.4.0 removed does not come back. By day lamps add next to nothing.
- **Rain Costs a Third Less**: the drops are generated with far less arithmetic and drops that would not be visible are skipped. A storm costs about 0.75 ms instead of 1.1 to 1.2 ms (RTX 5070 Ti, 2560 × 1440); in blind comparisons the rain looked the same. Older cards such as the GTX 10 series should gain the most, but that is not measured (thanks for the performance report on Nexus).

## 1.4.0
- **Steady Rain When You Look Around**: tilting or turning the camera made the rain brighten and fade, and drops just below roof edges and treetops lit up. Drops now only add light to what is behind them, and their brightness follows the game's exposure alone instead of what happens to be on screen, so the rain keeps its look at every angle, also with the bobbing camera of a trotting horse.
- **Rain You Can See Against the Sky**: drops in front of the bright day sky are lifted by their own distance weight, so you see the rain when you look up, without a visible step at roof edges. Far hills in the rain haze count nearly as sky, so drops no longer change colour at the horizon (thanks for the report and the screenshots on Nexus).
- **Rain That Leans When You Gallop**: instead of a second layer of drops streaming past the camera, the falling drops themselves now lean towards you at a gallop, a little at normal speed and clearly at full speed. The *No Fly-By Drops* version keeps the rain the same at every speed.
- **A Little More Rain**: about 10 % more drops at every rain level.
- **Lamps and Fires**: they no longer brighten the drops around them; the same light also caused the bright band below roof edges.

## 1.3.0
- **Rain That Looks Like It Sounds**: the game's rain sound steps up at fixed rain strengths (first drops, light rain, rain, the full body of heavy rain, the hiss of a downpour), but the picture reached its "heavy" look already at light rain and then hardly changed. The drops now go through five levels placed where the sound steps: light rain is lighter than before, and every audible step up is a visible one, up to the downpour, which looks as before.
- **Gentler Rain Angles**: the rain leans less in the wind (a storm about 20° instead of 33°), the angles of the single streaks spread less in strong wind, and heavy rain leans a little more than light rain.
- **More Highlight Streaks in Heavy Rain**: the rare long bright streaks grow with the rain level.
- **Cheaper Rain**: pixels without a drop now skip the rain lighting and the roof / wall shelter test; the picture stays the same and a storm costs about 0.075 ms less (of about 1.2 ms).

## 1.2.0
- **Rain in the Wind**: the rain leans with the real wind strength (the engine tilts it only 2–11° at normal winds), swings with slow gusts, every streak grid gets its own slightly different angle, and faint curtains drift through the rain. Cost about 0.15–0.25 ms.
- **Light Rain Against the Sky**: drops in front of the sky are no longer darker than the sky (they read as dark, dirty streaks); they stay light and subtle, as against trees and walls. The sky brightness now comes from the game's own light measurement, so the drops look right in town at dusk too.
- **Rain Shadow**: drops below roofs and in the lee of walls fade out, so slanted rain no longer seems to come out of house walls or fall under porch roofs.
- **Calmer Drizzle, Softer Storm Angle**: drizzle leans much less in the wind and is drawn a little stronger (it nearly vanished with the lighter drops against the sky), and the strongest slants are pulled in a little. With MoodyWeather the slant follows the weather.

## 1.1.1
- **Version Without Fly-By Drops**: a second download, *MoodyRain - No Fly-By Drops* (`MoodyRain-<version>-NoFlyBy.zip`), is the same mod without the drops that stream past the camera when you gallop. Their amount depends on the rendered frame rate, so with frame generation or below ~100 fps they can be much stronger than intended. Both versions install the same `Engine\MoodyRain.pak`: extract the other zip to switch.
- **Links**: the readme points to the Nexus pages of MoodyRain, MoodyClouds and MoodyWeather, and credits [KCD2 - Native DLSS Frame Generation](https://www.nexusmods.com/kingdomcomedeliverance2/mods/3942) by chronicallybored, which the Moody mods are developed and tested with.
- **Install with an AI assistant**: [AGENT_INSTALL.md](AGENT_INSTALL.md) guides an AI assistant through installing, updating and removing MoodyRain, MoodyClouds and MoodyWeather from the Nexus zips; the readme gives the sentence to hand it.

## 1.1.0
- **Sky-Lit Drops**:
  - Drops are lit by the sky instead of being lifted to a flat grey: the brightness of the sky is estimated from the scene, independent of where you look, so the rain looks the same looking up or ahead.
  - The drop brightness sits between the dark ground and the bright sky: drops show as light streaks against trees and as darker streaks against the sky, instead of a grey veil.
  - Fires, lamps and other bright lights still pick out the drops around them.
  - Day and night now follow the real scene brightness (1.0.2 kept every rainy day at the night look).
- **Drizzle to Downpour**:
  - The look follows the engine's rain intensity on three steps (drizzle, light rain, downpour): drizzle is sparse, fine and short, a downpour dense with bigger drops and longer streaks. Heavy rain is less overloaded than before.
  - The lowest intensities the game draws are now real drizzle, made for [MoodyWeather](https://github.com/BaCheetah/MoodyWeather), which adds drizzle to grey days.
- **Even Rain at Every View Angle**:
  - Vanilla faded the rain towards the top of its cylinders, so drops thinned out when you looked up. The rain now has the same strength in every direction and only fades at the very top edge.
- **No Rain Indoors Around Windows**:
  - Inside houses the rain no longer bleeds around windows and doors onto the walls.
- **No Repeating Drops**:
  - Every drop column used to come back as the same pattern after 2.4-5 m of fall (about every 0.6-0.7 s in heavy rain), so big drops showed up again and again at the same spot. The pattern now repeats only after 16 times that distance, well beyond what you can see.
- **Fly-By Drops**:
  - Drops streaming at the camera now start at a faster gallop and build up gently: only a few at a normal gallop, the full effect at top speed (before: from a fast trot on, rising evenly).
- **Performance**:
  - Rain pixels hidden behind geometry skip the drop generation.
- **Tidy Install**:
  - The readme and changelog now sit next to the pak (`Engine\MoodyRain_README.txt`, `Engine\MoodyRain_CHANGELOG.md`) instead of the game folder. Files older versions left in the game folder can be deleted (see the readme, "Updating from 1.0.x").
- **Sister Mods**:
  - Best together with [MoodyWeather](https://github.com/BaCheetah/MoodyWeather) (weather changes, drizzle) and [MoodyClouds](https://github.com/BaCheetah/MoodyClouds) (volumetric clouds); all three work on their own.

## 1.0.2
- **No Installer Scripts**:
  - The zip no longer contains `Install MoodyRain.bat` / `Uninstall MoodyRain.bat` (they were flagged by the Nexus Mods virus scan). Install by adding one line to `Data\pak.cfg`, see `README.txt`.
  - The rain itself is unchanged from 1.0.1.

## 1.0.1
- **Procedural Rain Drops**:
  - The tiled streak texture of 1.0.0 is replaced by drops generated in the shader. Every drop has its own random position, length, width and brightness; nothing repeats sideways and there are no dotted lines.
  - Streak length follows the fall speed (motion blur). Far drops are widened to the pixel size instead of flickering.
- **World-Anchored Parallax & Depth Field**:
  - The rain is anchored in world space on 32 sectors around the player, so walking forward no longer drifts the drops sideways.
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
