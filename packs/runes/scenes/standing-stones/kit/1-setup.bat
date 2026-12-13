@echo off
setlocal
cd /d "%~dp0"
call "%~dp0kit\paths.bat"
title Runes kit - 1 setup
if not exist "%BLENDER%" (
  echo Blender was not found here: %BLENDER%
  echo Open kit\paths.bat in Notepad and correct the Blender folder.
  pause
  exit /b 1
)
echo [1/3] Getting pip for Blender's own Python ...
"%BPY%" -m ensurepip --upgrade
echo.
echo [2/3] Installing scipy and OpenCV into the kit folder ...
"%BPY%" -m pip install --upgrade --no-deps --target "%~dp0kit\pylib" scipy opencv-python-headless pycairo
echo.
echo [3/3] Checking the packages and the graphics card ...
"%BPY%" "%~dp0kit\render_set.py" --blender "%BLENDER%" --check
echo.
pause
