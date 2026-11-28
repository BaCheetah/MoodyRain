@echo off
setlocal
rem MoodyRain installer - run from the Kingdom Come: Deliverance II game folder
rem (the folder that contains Bin, Data and Engine).
cd /d "%~dp0"
if not exist "Data\pak.cfg" (
  echo [MoodyRain] Data\pak.cfg not found.
  echo Extract the MoodyRain zip into your KCD2 game folder ^(the one with Bin, Data and Engine^) and run this again.
  pause
  exit /b 1
)
if not exist "Engine\MoodyRain.pak" (
  echo [MoodyRain] Engine\MoodyRain.pak not found - extract the whole zip into the game folder.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$cfg = 'Data\pak.cfg'; $lines = [IO.File]::ReadAllLines($cfg);" ^
  "if ($lines -contains 'engine\MoodyRain.pak') { Write-Host '[MoodyRain] already installed.'; exit 0 }" ^
  "if (-not (Test-Path 'Data\pak.cfg.moodyrain_backup')) { Copy-Item $cfg 'Data\pak.cfg.moodyrain_backup' }" ^
  "$out = New-Object System.Collections.Generic.List[string]; $done = $false;" ^
  "foreach ($l in $lines) { $out.Add($l); if (-not $done -and $l.Trim() -ieq 'engine\shadersbin.pak') { $out.Add('engine\MoodyRain.pak'); $done = $true } }" ^
  "if (-not $done) { Write-Host '[MoodyRain] could not find engine\shadersbin.pak in pak.cfg - nothing changed.'; exit 1 }" ^
  "[IO.File]::WriteAllLines($cfg, $out); Write-Host '[MoodyRain] installed. Start the game and enjoy the rain.'"
pause
