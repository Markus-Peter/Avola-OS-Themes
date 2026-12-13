@echo off
setlocal
cd /d "%~dp0"
call "%~dp0kit\paths.bat"
title Runes kit - 3 the whole set
echo The whole set: 4 seasons x 48 pictures (every 30 minutes), 3D and painted, in 4K.
echo You can close this window at any time - start it again and it continues where it stopped.
echo.
"%BPY%" "%~dp0kit\render_set.py" --blender "%BLENDER%"
start "" "%~dp0out\sheets"
echo.
pause
