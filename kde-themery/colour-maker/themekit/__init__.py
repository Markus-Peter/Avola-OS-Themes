"""themekit – the colour-maker and style kit of KDE-Themery.

Standard library only, so the Avola engine can run it on a user's machine. Given a theme's style settings
(theme.json "style") and one colour preset (ours or an own mix), it writes every part whose colours are baked into
text files: the KDE colour scheme, the Plasma style, the window border (Aurorae), the app controls (Kvantum) and the
folder icons. The build-time generators call the same code for every preset, so one code path serves both.
"""
__version__ = "4"   # 2: job key "panels"; 3: "intensity" (glow reach, light bleeding) + "radius" (corners); 4: colour lists ("surface" + "accent") + pointers from a template ("pointer")
