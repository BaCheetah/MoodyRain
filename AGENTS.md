# MoodyRain — Agent Context & Architecture Reference

## 1. Project Overview
- **Project**: **MoodyRain**, a rain overhaul for *Kingdom Come: Deliverance II* (PC, CryEngine / D3D12): reworked `SceneRain` shader (`PostEffectsGame.cfx`) with procedural rain drops (no textures).
- **Active Git Repository Path**: `<repo>`
- **GitHub URL**: `https://github.com/BaCheetah/MoodyRain`
- **Nexus Mods**: Kingdom Come: Deliverance II → MoodyRain (manual install, see `release/README.txt`)
- **Communication Language**: German (concise, GitHub-flavored Markdown, clickable file links).

## 2. Copyright Rule (IMPORTANT)
- **Never commit Warhorse source or game files** (no `.cfx`, `.cfxb`, `.dds` from the game, no paks). The shader change lives only in `src/shader/SceneRain.patch.json` (positions + SHA-256 of the vanilla file + MoodyRain lines). `tools/make_patch.py` asserts this structure.
- Built paks / zips (`dist/`) contain the patched Warhorse shader and are only distributed through Nexus Mods as a mod, never committed or attached to GitHub releases.

## 3. How the Mod Works
- KCD2 loads engine paks listed in `Data\pak.cfg` (pak root is always `engine\`); a pak listed after `engine\shadersbin.pak` overrides `Engine.pak` / `Shaders.pak` / `ShadersBin.pak` entries. `Mods\` folder paks are `data\`-rooted and cannot override engine files → install = `Engine\MoodyRain.pak` + one line `engine\MoodyRain.pak` in `pak.cfg` (manual, see `release/README.txt`; no .bat/.ps1 in the zip: Nexus auto-flagged 1.0.1 for its PowerShell installer).
- Pak contents: `Shaders/HWScripts/CryFX/PostEffectsGame.cfx` (patched), optional `Shaders/Cache/D3D12/posteffectsgame.cfxb` (compiled by ShaderCacheGen). No textures: the drops are procedural (`SampleRainColumns`). The vanilla `rainfall_diff` / `rainfall_ddn` stay bound but are not sampled.
- The game compiles mismatching shaders itself at runtime into `%USERPROFILE%\Saved Games\kingdomcome2\shaders\cache\d3d12` (it ships `dxcompiler.dll`), so `ShaderCache.pak` being opened later does not matter.
- Vanilla `SceneRain`: one cylinder mesh drawn per layer (`sceneRainParams0.w` = radius, `.z` = height), two planar projections (cone.y plane at 1.5×, cone.x plane at 3×). Those world-axis projections leak forward motion into sideways drift on diagonals, so MoodyRain passes the raw cylinder coordinates (`baseTC.xyz`, metres) and `baseTC2` = (`frac(R/8)` fall phase, layer seeds). The PS projects onto 32 world-fixed sectors (each onto its own tangent, even/odd slots, `RAIN_S` = 2.1 tiles/m) and anchors with `dot(camP, tangent)`. That is safe because the tangent is constant per sector; a per-pixel tangent (cylindrical unwrap) is not. Never change the `vtxOutRain` struct.
- Drops: columns (four overlapping grids with K = 22/17/27/31 per tile, so no vertical strip is fed by a single speed stream) × cells (C=6 per tile), at most one drop per cell, integer hash (`RainHashU`). The fall offset jumps by the integer `j` when `fallPhase = frac(R/8)` wraps, so every per-cell hash must be periodic in `C*j` cells or drops pop. Same for the world anchor: horizontal offsets wrap every `RAIN_WRAP` = 64 tiles and the column hash is periodic in `K*64` columns; vertical offsets are not wrapped. A `frac()` wrap of 1 tile re-rolls all drops (dev v18: drops jumped back and forth).
- Day/night: `dayW` comes from the adapted luminance (`rnHDRToneMapTex.x`, `(log2 + 5) / 4`, squared). The visibility boost and opacity lerp between night and day values. `rnHDRFinalBloomTex` is blurred, so the "lens" only bends the light lookup; it cannot refract the scene itself.
- Rain intensity: `sceneRainParams1.y` (engine rain brightness factor, vanilla multiplies the rain colour with it) is >= 4 in full rain and decays roughly exponentially when the rain ends; the engine then cuts the rain. `rainFade = saturate(p1.y / 0.35)` thins the drops (`dens`) and fades alpha; /3 and /1 ended the visuals 8 / 4 s before the rain sound.
- Fly-by: speed = |camP - `CV_WorldViewPositionPrevWH`| per frame × 100 (no frame time constant, ~100 fps assumed). `CV_CameraFrontVector` points **backwards** (measured: forward motion gives dot = -1). Measured (×100): trot ~3.5, gallop ~6.6, boosted gallop ~11.5. Effect from 4.5 to 11, `pFly` = 0.12 (accent only).
- Debugging: drawing parameter bars into the top-left corner of `SceneRainPS` (opaque output where `tcProj` is in a small rect) works well; the rain covers the screen while it rains.
- Do **not** use a cylindrical (`atan2`) unwrap with world anchoring: `dot(cameraPos, tangent)` has an angular derivative of `|cameraPos|` → the pattern collapses (tried in dev v4, rain vanished).

## 4. Build Pipeline
```powershell
python -I tools/build.py --game "E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2" --modtools "E:\SteamLibrary\steamapps\common\KCD2Mod"
```
- Output: `dist\package\` + `dist\MoodyRain-<VERSION>.zip` (Nexus upload).
- `--modtools` needs the KCD2 Mod Tools with game paks linked (`Tools\ModdingWorkspaceSetup\WorkspaceSetup.exe`, admin, Symlink). The build swaps in `tools/shadercachegen_system.cfg`, writes `USER_ShaderCacheGen\shaders\ShaderList.txt` (16 `posteffectsgame` entries) and runs `ShaderCacheGen.exe /PrecacheShaderList -remoteShaderCompilerIp 127.0.0.1` in the mod tools root (Smart App Control must allow it).
- **Shader changes**: edit a full local copy of the patched `.cfx`, then regenerate the patch: `python -I tools/make_patch.py <vanilla.cfx> <modded.cfx>`. Comments in new lines start with `MoodyRain:`.
- **After a game patch**: if `build.py` reports a SHA-256 mismatch, extract the new vanilla `PostEffectsGame.cfx` from `Engine\Shaders.pak`, re-apply the changes manually and regenerate the patch.

## 5. Version Bump & Release Rules
- **Last Released Version / Tag**: `v1.0.1`
- **Version Bump Checklist**: `VERSION`, `CHANGELOG.md` (new `## X.Y.Z` at the top), `README.md` (features), rebuild.
- **Rule 1 — Normal changes**: end the reply with an extremely short `Commit Title:` (≤ 60 chars) and a 1–2 line `Commit Description:`. No release notes unless a release is requested.
- **Rule 2 — Releases**: tag `vX.Y.Z`, title strictly `vX.Y.Z — <Feature 1>, <Feature 2> & <Feature 3>`, notes = bullet list of all changes since the last release. GitHub release = source only (link to Nexus); upload `dist\MoodyRain-X.Y.Z.zip` to Nexus.
