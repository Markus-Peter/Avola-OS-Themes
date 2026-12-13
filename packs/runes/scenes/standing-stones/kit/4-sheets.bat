@echo off
setlocal
cd /d "%~dp0"
call "%~dp0kit\paths.bat"
title Runes kit - overview sheets
"%BPY%" "%~dp0kit\render_set.py" --blender "%BLENDER%" --sheets
start "" "%~dp0out\sheets"
pause
