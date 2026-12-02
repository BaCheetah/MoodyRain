MoodyRain - rain that falls like rain, for Kingdom Come: Deliverance II
https://github.com/BaCheetah/MoodyRain

Best together with its sister mods MoodyWeather (weather changes and drizzle on grey days) and
MoodyClouds (volumetric clouds). All three work on their own:
https://github.com/BaCheetah/MoodyWeather
https://github.com/BaCheetah/MoodyClouds

INSTALL
  1. Extract this zip into your KCD2 game folder (the folder that contains Bin, Data and Engine),
     e.g. ...\steamapps\common\KingdomComeDeliverance2
     -> the file ends up as Engine\MoodyRain.pak
  2. Open Data\pak.cfg with Notepad. Directly below the line
         engine\shadersbin.pak
     add this new line and save:
         engine\MoodyRain.pak
  3. Start the game. The first start after installing compiles the rain shaders once (a short hitch at most).

UNINSTALL
  Remove the line "engine\MoodyRain.pak" from Data\pak.cfg and delete Engine\MoodyRain.pak.
  The game rebuilds its original rain shaders on the next start.

AFTER A GAME UPDATE
  Steam may restore Data\pak.cfg - just add the line again.
  If a game patch changes the rain shader, wait for a MoodyRain update (the old one simply stops applying
  or rain may look off; uninstalling always restores vanilla).

NOTES
  - Not a Mods\ folder mod: it overrides engine files, so Vortex / the in-game mod list cannot load it.
    Install manually as described above.
  - The line must come after engine\shadersbin.pak, otherwise the vanilla shader wins.
  - Do not combine with other mods that replace the rain shader or PostEffectsGame (e.g. "Better Rain").
