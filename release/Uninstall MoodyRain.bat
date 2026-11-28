@echo off
setlocal
rem MoodyRain uninstaller - run from the Kingdom Come: Deliverance II game folder.
cd /d "%~dp0"
if not exist "Data\pak.cfg" (
  echo [MoodyRain] Data\pak.cfg not found - run this from the KCD2 game folder.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$cfg = 'Data\pak.cfg'; $lines = [IO.File]::ReadAllLines($cfg) | Where-Object { $_.Trim() -ine 'engine\MoodyRain.pak' };" ^
  "[IO.File]::WriteAllLines($cfg, [string[]]$lines);" ^
  "if (Test-Path 'Engine\MoodyRain.pak') { Remove-Item 'Engine\MoodyRain.pak' }" ^
  "Write-Host '[MoodyRain] removed. The game rebuilds its original rain shaders on the next start.'"
pause
