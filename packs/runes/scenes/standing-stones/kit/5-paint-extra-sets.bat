@echo off
setlocal
cd /d "%~dp0"
call "%~dp0kit\paths.bat"
title Runes kit - 5 gouache and loose watercolour (1080p)
echo Paints the finished 3D pictures in out\3d as two more sets, in 1080p:
echo   out\gouache\  and  out\loose-watercolour\
echo Nothing is rendered again. It uses all processor cores.
echo.
echo Installing cairo for the gouache brush strokes (only needed once) ...
"%BPY%" -m pip install --quiet --no-deps --target "%~dp0kit\pylib" pycairo
echo.
"%BPY%" "%~dp0kit\render_set.py" --blender "%BLENDER%" --paint-only gouache,loose-watercolour
start "" "%~dp0out\sheets"
echo.
pause
