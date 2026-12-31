MoodyRain
=========
Vanilla rain is a pattern around your head. This is rain.


INSTALL
-------
  1. Extract the zip into your game folder, the one that contains Bin, Data and Engine.
     Everything lands in Engine.
  2. Open Data\pak.cfg in Notepad. Directly below the line engine\shadersbin.pak add this
     line and save.

         engine\MoodyRain.pak

  3. Start the game. The first start compiles the rain shaders once (a short hitch at most).
  Rain looks like before? Then the line in pak.cfg is missing or sits above
  engine\shadersbin.pak.

TWO FILES
---------
  - Main file: the rain leans towards you when you gallop
  - No Fly-By Drops: the same mod, the rain looks the same at every speed

GOOD TO KNOW
------------
  - Manual install, about two minutes. It replaces an engine file, so Vortex and the in-game
    mod list cannot load it. You copy one file and add one line.
  - One rain shader at a time. Does not work together with mods that replace
    PostEffectsGame, such as Better Rain or Rain Lighting Fix.
  - It costs GPU time, but only while it rains: about 0.75 ms per frame in a storm (RTX 5070
    Ti, 2560x1440, DLSS upscaling), vanilla rain about 0.1 ms.
  - Older cards pay much more. A player with a GTX 1060 went from 31 to 20 fps in the rain
    with an earlier version. 1.5.0 costs about a third less on an RTX 5070 Ti; on an old
    card that is not measured.
  - Below about 80 rendered fps the rain leans earlier and stronger when you ride (generated
    frames do not count). Too much? Take the No Fly-By Drops file.
  - Works with every regular Mods folder mod.

UNINSTALL
---------
  Remove the line engine\MoodyRain.pak from Data\pak.cfg and delete Engine\MoodyRain.pak and
  the two Engine\MoodyRain_ text files. The game rebuilds its own rain on the next start.

UPDATE
------
  - Updating or switching files: extract the new zip over the old one, the pak.cfg line
    stays.
  - Still the old look after an update? Clear the shader cache: close the game and delete
    the folder Saved Games\kingdomcome2\shaders\cache in your Windows user folder; the game
    builds it again (the first minutes can stutter). On AMD also reset the driver's cache:
    AMD Software, Settings, Graphics, Advanced, Reset Shader Cache.
  - After a game update: Steam may restore pak.cfg, just add the line again. If a patch
    changes the rain shader, wait for an update of MoodyRain.
  - Coming from 1.0.x: old versions left files in the game folder itself. You can delete
    MoodyRain_README.txt, MoodyRain_CHANGELOG.md, Install MoodyRain.bat, Uninstall
    MoodyRain.bat, Data\pak.cfg.moodyrain_backup, and README.txt / CHANGELOG.md if they
    start with "MoodyRain".

LINKS
-----
  MoodyRain     https://www.nexusmods.com/kingdomcomedeliverance2/mods/4064
  Source        https://github.com/BaCheetah/MoodyRain
  MoodyClouds   https://www.nexusmods.com/kingdomcomedeliverance2/mods/4106
  MoodyWeather  https://www.nexusmods.com/kingdomcomedeliverance2/mods/4108
  MoodyLUT      https://www.nexusmods.com/kingdomcomedeliverance2/mods/4188
  MoodyLight    https://www.nexusmods.com/kingdomcomedeliverance2/mods/4319
