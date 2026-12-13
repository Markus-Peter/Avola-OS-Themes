#!/usr/bin/env bash
# Runes KDE test: installs into your user folders only (nothing system-wide). Undo with ./uninstall.sh
set -e; cd "$(dirname "$0")"
mkdir -p ~/.local/share/plasma/desktoptheme ~/.local/share/icons
cp -r plasma/desktoptheme/runes-test ~/.local/share/plasma/desktoptheme/
cp -r icons/runes-dark-test icons/runes-light-test ~/.local/share/icons/
plasma-apply-desktoptheme runes-test
/usr/libexec/plasma-changeicons "${1:-runes-dark-test}"
echo "Done. Pin Konsole, System Settings, System Monitor, Files (Nautilus) and Virtual Machines to the panel."
echo "Light icons:  /usr/libexec/plasma-changeicons runes-light-test"
