MoodyRain - rain that falls like rain, for Kingdom Come: Deliverance II
https://github.com/BaCheetah/MoodyRain

INSTALL
  1. Extract this zip into your KCD2 game folder (the folder that contains Bin, Data and Engine),
     e.g. ...\steamapps\common\KingdomComeDeliverance2
  2. Run "Install MoodyRain.bat" (adds one line "engine\MoodyRain.pak" to Data\pak.cfg, backup is kept
     as Data\pak.cfg.moodyrain_backup)
  3. Start the game. The first start after installing compiles the rain shaders once (a short hitch at most).

UNINSTALL
  Run "Uninstall MoodyRain.bat" from the game folder.

AFTER A GAME UPDATE
  Steam may restore Data\pak.cfg - just run "Install MoodyRain.bat" again.
  If a game patch changes the rain shader, wait for a MoodyRain update (the old one simply stops applying
  or rain may look off; uninstalling always restores vanilla).

NOTES
  - Not a Mods\ folder mod: it overrides engine files, so Vortex / the in-game mod list cannot load it.
    Install manually as described above.
  - Do not combine with other mods that replace the rain shader or PostEffectsGame (e.g. "Better Rain").
