# MoodyRain — Agent Context & Architecture Reference

## 1. Project Overview
- **Project**: **MoodyRain**, a rain overhaul for *Kingdom Come: Deliverance II* (PC, CryEngine / D3D12): new rain streak texture + reworked `SceneRain` shader (`PostEffectsGame.cfx`).
- **Active Git Repository Path**: `<repo>`
- **GitHub URL**: `https://github.com/BaCheetah/MoodyRain`
- **Nexus Mods**: Kingdom Come: Deliverance II → MoodyRain (manual install, see `release/README.txt`)
- **Communication Language**: German (concise, GitHub-flavored Markdown, clickable file links).

## 2. Copyright Rule (IMPORTANT)
- **Never commit Warhorse source or game files** (no `.cfx`, `.cfxb`, `.dds` from the game, no paks). The shader change lives only in `src/shader/SceneRain.patch.json` (positions + SHA-256 of the vanilla file + MoodyRain lines). `tools/make_patch.py` asserts this structure.
- Built paks / zips (`dist/`) contain the patched Warhorse shader and are only distributed through Nexus Mods as a mod, never committed or attached to GitHub releases.

## 3. How the Mod Works
- KCD2 loads engine paks listed in `Data\pak.cfg` (pak root is always `engine\`); a pak listed after `engine\shadersbin.pak` overrides `Engine.pak` / `Shaders.pak` / `ShadersBin.pak` entries. `Mods\` folder paks are `data\`-rooted and cannot override engine files → install = `Engine\MoodyRain.pak` + one line `engine\MoodyRain.pak` in `pak.cfg` (`release/Install MoodyRain.bat`).
- Pak contents: `EngineAssets/Textures/Rain/rainfall_diff.dds` (BC1 sRGB 256², 7 mips), `rainfall_ddn.dds` (BC5 SNORM 256², 7 mips), `Shaders/HWScripts/CryFX/PostEffectsGame.cfx` (patched), optional `Shaders/Cache/D3D12/posteffectsgame.cfxb` (compiled by ShaderCacheGen).
- The renderer binds `rainfall_diff` / `rainfall_ddn` (not `rainfall.tif` as written in the shader). The game compiles mismatching shaders itself at runtime into `%USERPROFILE%\Saved Games\kingdomcome2\shaders\cache\d3d12` (it ships `dxcompiler.dll`), so `ShaderCache.pak` being opened later does not matter.
- Vanilla `SceneRain`: one cylinder mesh drawn per layer (`sceneRainParams0.w` = radius, `.z` = height), two planar projections (`baseTC.xy` = cone.y plane at 1.5×, `baseTC.zw` = cone.x plane at 3×, weights `blendWeights.xy`). `baseTC2` is unused by the vanilla PS → MoodyRain uses it for `frac(R/8)` fall phase, layer seeds and a depth coordinate (`blendWeights.w` = second depth coordinate). Never change the `vtxOutRain` struct.
- Do **not** use a cylindrical (`atan2`) unwrap with world anchoring: `dot(cameraPos, tangent)` has an angular derivative of `|cameraPos|` → texture collapses (tried in dev v4, rain vanished).

## 4. Build Pipeline
```powershell
python -I tools/build.py --game "E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2" --modtools "E:\SteamLibrary\steamapps\common\KCD2Mod"
```
- Output: `dist\package\` + `dist\MoodyRain-<VERSION>.zip` (Nexus upload).
- `--modtools` needs the KCD2 Mod Tools with game paks linked (`Tools\ModdingWorkspaceSetup\WorkspaceSetup.exe`, admin, Symlink). The build swaps in `tools/shadercachegen_system.cfg`, writes `USER_ShaderCacheGen\shaders\ShaderList.txt` (16 `posteffectsgame` entries) and runs `ShaderCacheGen.exe /PrecacheShaderList -remoteShaderCompilerIp 127.0.0.1` in the mod tools root (Smart App Control must allow it).
- **Shader changes**: edit a full local copy of the patched `.cfx`, then regenerate the patch: `python -I tools/make_patch.py <vanilla.cfx> <modded.cfx>`. Comments in new lines start with `MoodyRain:`.
- **After a game patch**: if `build.py` reports a SHA-256 mismatch, extract the new vanilla `PostEffectsGame.cfx` from `Engine\Shaders.pak`, re-apply the changes manually and regenerate the patch.

## 5. Version Bump & Release Rules
- **Last Released Version / Tag**: `v1.0.0`
- **Version Bump Checklist**: `VERSION`, `CHANGELOG.md` (new `## X.Y.Z` at the top), `README.md` (features), rebuild.
- **Rule 1 — Normal changes**: end the reply with an extremely short `Commit Title:` (≤ 60 chars) and a 1–2 line `Commit Description:`. No release notes unless a release is requested.
- **Rule 2 — Releases**: tag `vX.Y.Z`, title strictly `vX.Y.Z — <Feature 1>, <Feature 2> & <Feature 3>`, notes = bullet list of all changes since the last release. GitHub release = source only (link to Nexus); upload `dist\MoodyRain-X.Y.Z.zip` to Nexus.
