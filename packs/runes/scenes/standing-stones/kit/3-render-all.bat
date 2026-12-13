@echo off
setlocal
cd /d "%~dp0"
call "%~dp0kit\paths.bat"
title Runes kit - 3 the whole set
if not exist "%~dp0kit\pylib\scipy" (
  echo The Python libraries are missing. Run 1-setup.bat first, then start this again.
  pause
  exit /b 1
)
echo The whole set: 4 seasons x 48 pictures (every 30 minutes), 3D and ink and watercolour in 4K, gouache and loose watercolour in 1080p.
echo You can close this window at any time - start it again and it continues where it stopped.
echo.
"%BPY%" "%~dp0kit\render_set.py" --blender "%BLENDER%" --night %NIGHT%
start "" "%~dp0out\sheets"
echo.
pause
