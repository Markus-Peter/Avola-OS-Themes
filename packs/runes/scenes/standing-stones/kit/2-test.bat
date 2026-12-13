@echo off
setlocal
cd /d "%~dp0"
call "%~dp0kit\paths.bat"
title Runes kit - 2 test (3 pictures)
echo Test: 3 pictures in 4K (summer 14:00, winter 22:00, autumn 16:00), 3D and painted.
echo.
"%BPY%" "%~dp0kit\render_set.py" --blender "%BLENDER%" --night %NIGHT% --test
start "" "%~dp0out\test"
echo.
pause
