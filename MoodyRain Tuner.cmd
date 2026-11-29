@echo off
rem MoodyRain dev tuner (sliders + dev build). Not part of the release zip.
start "" pythonw -I "%~dp0tools\tuner.py" %*
