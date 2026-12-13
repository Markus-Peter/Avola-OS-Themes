RUNES - STANDING-STONES WALLPAPER KIT (Gladsheim-KDE, Runes theme)
===================================================================

What it makes
  4 seasons x 48 pictures (one every 30 minutes) = 192 pictures per set:
    3D                    4K     out\3d\<season>\        e.g. summer-1430.png
    ink and watercolour   4K     out\painted\<season>\
    gouache               1080p  out\gouache\<season>\
    loose watercolour     1080p  out\loose-watercolour\<season>\
  Results go into the folder "out" next to this file:
    out\sheets\            one overview picture per season and style
    out\timing.csv         how long each picture took
    out\logs\, out\errors.txt   only needed if something goes wrong

Before you start
  - Update the NVIDIA driver (GeForce Experience / NVIDIA app, or nvidia.com).
  - Blender 5.3.1 is expected in C:\Blender\blender-5.3.1-windows-x64.
    If it is somewhere else, open kit\paths.bat in Notepad and change the folder.
  - If Windows says "Windows protected your PC" for a .bat file:
    click "More info" and then "Run anyway".

Steps
  1-setup.bat       Once. Installs scipy and OpenCV into kit\pylib (about 100 MB, needs internet)
                    and checks that Blender sees the RTX card. The last line should say "All good".
  2-test.bat        Draws 3 test pictures into out\test and opens the folder.
                    Upload the 6 .jpg files and out\timing.csv to Claude to check.
  3-render-all.bat  The whole set. Best overnight:
                      - power cable plugged in
                      - Windows: Settings > System > Power > Power mode: Best performance
                      - Armoury Crate: Performance or Turbo
                      - laptop on a hard, flat surface (air must get in)
                    The script keeps Windows from going to sleep while it runs.
                    You can close the window any time; start it again to continue.
  4-sheets.bat      Only makes the overview sheets again.
  5-paint-extra-sets.bat
                    Paints the finished 3D pictures as gouache and loose watercolour (1080p).
                    Nothing is rendered again; takes a few minutes. (3-render-all.bat already
                    makes these two sets too for any pictures it renders from now on.)

Afterwards
  Copy the folder "out" to the USB stick (about 6 GB with all four sets; use exFAT or NTFS).

If something goes wrong
  - Look in out\errors.txt and the matching file in out\logs.
  - Too slow or the laptop gets too hot: open 3-render-all.bat in Notepad and add
    "--parallel 1" at the end of the line that starts with "%BPY%".
  - Want it faster for a first look: add "--samples 48" the same way.
