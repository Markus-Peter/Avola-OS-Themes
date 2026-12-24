# Avola OS start-up look – generated, do not edit by hand

Made by `tools/avola.py` from `branding/avola/` (Markus's picks, 19 Dec 2026).
These belong to the **image** (Avola-OS-KDE). Themes don't change them, except the login, which a theme may replace.

| Folder | Install to | What it is |
|---|---|---|
| `logo/*.svg` | `/usr/share/avola/logo/` | Logo, logo + tagline, mark (Doorway) and app icon; dark and light |
| `logo/hicolor/` | `/usr/share/icons/hicolor/` | `avola-os.png` app icon, 16–512 px |
| `logo/png/` | `/usr/share/avola/logo/` | Logo PNGs for About pages (48 px and 96 px tall) |
| `grub/avola/` | `/usr/share/grub/themes/avola/` (+ `GRUB_THEME`) | Boot menu, layout A; `theme-sb.txt` + `logo-sb.jpg` + `hint-sb.jpg` = the Secure Boot version (built-in font, 1024×768) |
| `plymouth/avola/` | `/usr/share/plymouth/themes/avola/` | Boot splash, layout A (`plymouth-set-default-theme avola`) |
| `sddm/avola/` | `/usr/share/sddm/themes/avola/` | Login, layout A (`[Theme] Current=avola`) |
| `wallpapers/avola-*/` | `/usr/share/wallpapers/` | 4 wallpapers, dark + light, 5 screen shapes; default: `avola-arches` |
| `lookandfeel/avola-afterlogin/` | `/usr/share/plasma/look-and-feel/avola-afterlogin/` | Splash after login (`ksplashrc` `[KSplash] Theme=avola-afterlogin`) |
| `image-wallpapers` | `/usr/share/avola/image-wallpapers` | their order for the shell's ◀ ▶ arrows |
| `installer/` | the installer ISO (build chat) | Installer web UI header logo `installer-logo-{light,dark}.svg` (light = for a light header), favicon `installer-favicon.svg` + 32/16 px PNG, app icon `avola-installer.svg` + `avola-installer-symbolic.svg` (replaces Fedora's Anaconda icon), Secure Boot key window icon `avola-secureboot-key.svg`; `installer/hicolor/` PNGs 16–256 px of both icons |

The installer ISO reuses `grub/avola/` (boot menu) and `plymouth/avola/` (splash) as they are.

Boot menu fonts: GRUB needs these as `.pf2` in the theme folder or `/boot/grub2/fonts/`
(`grub2-mkfont -s <size> -o … AdwaitaSans-Regular.ttf`; bold from AdwaitaSans-Bold, or Inter as a stand-in):
"Adwaita Sans Regular 30", "Adwaita Sans Bold 30", "Adwaita Sans Regular 20".
The login uses the font family "Adwaita Sans" (Fedora's default UI font).
