MoodyRain - rain that falls like rain, for Kingdom Come: Deliverance II
Nexus:  https://www.nexusmods.com/kingdomcomedeliverance2/mods/4064
Source: https://github.com/BaCheetah/MoodyRain

Best together with its sister mods MoodyWeather (weather changes and drizzle on grey days) and
MoodyClouds (volumetric clouds). All three work on their own:
MoodyWeather: https://www.nexusmods.com/kingdomcomedeliverance2/mods/4108
MoodyClouds:  https://www.nexusmods.com/kingdomcomedeliverance2/mods/4106

INSTALL
  1. Extract this zip into your KCD2 game folder (the folder that contains Bin, Data and Engine),
     e.g. ...\steamapps\common\KingdomComeDeliverance2
     -> everything lands in the Engine folder: MoodyRain.pak, plus MoodyRain_README.txt and
        MoodyRain_CHANGELOG.md next to it. Nothing is added to the game folder itself.
  2. Open Data\pak.cfg with Notepad. Directly below the line
         engine\shadersbin.pak
     add this new line and save:
         engine\MoodyRain.pak
  3. Start the game. The first start after installing compiles the rain shaders once (a short hitch at most).

TWO VERSIONS
  Main file:     MoodyRain-x.y.z.zip          with fly-by drops (drops streaming past the camera
                                              when you gallop)
  Optional file: MoodyRain-x.y.z-NoFlyBy.zip  the same mod without fly-by drops
  Both install the same Engine\MoodyRain.pak: to switch, extract the other zip and let it overwrite
  the pak (the pak.cfg line stays). The fly-by drops are tuned for ~100 rendered fps; with frame
  generation or a lower frame rate they come earlier and stronger.

UNINSTALL
  Remove the line "engine\MoodyRain.pak" from Data\pak.cfg and delete Engine\MoodyRain.pak
  (and Engine\MoodyRain_README.txt / Engine\MoodyRain_CHANGELOG.md).
  The game rebuilds its original rain shaders on the next start.

UPDATING FROM 1.0.x
  Extract the new zip as above and let it overwrite Engine\MoodyRain.pak; the pak.cfg line stays.
  Older versions put their files into the game folder itself. You can delete them there:
    MoodyRain_README.txt, MoodyRain_CHANGELOG.md                     (1.0.2)
    README.txt, CHANGELOG.md (only if they start with "MoodyRain"),
    Install MoodyRain.bat, Uninstall MoodyRain.bat,
    Data\pak.cfg.moodyrain_backup                                    (1.0.0 and 1.0.1)

AFTER A GAME UPDATE
  Steam may restore Data\pak.cfg - just add the line again.
  If a game patch changes the rain shader, wait for a MoodyRain update (the old one simply stops applying
  or rain may look off; uninstalling always restores vanilla).

NOTES
  - Not a Mods\ folder mod: it overrides engine files, so Vortex / the in-game mod list cannot load it.
    Install manually as described above.
  - The line must come after engine\shadersbin.pak, otherwise the vanilla shader wins.
  - Do not combine with other mods that replace the rain shader or PostEffectsGame (e.g. "Better Rain").
  - Developed and tested with "KCD2 - Native DLSS Frame Generation" by chronicallybored
    (recommended for FPS headroom):
    https://www.nexusmods.com/kingdomcomedeliverance2/mods/3942
    Fly-by drops are tuned for ~100 rendered fps; generated frames do not count
    (too many? take the NoFlyBy version, see TWO VERSIONS).
