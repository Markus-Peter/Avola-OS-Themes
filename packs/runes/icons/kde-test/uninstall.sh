#!/usr/bin/env bash
plasma-apply-desktoptheme default
/usr/libexec/plasma-changeicons breeze-dark
rm -rf ~/.local/share/plasma/desktoptheme/runes-test ~/.local/share/icons/runes-dark-test ~/.local/share/icons/runes-light-test
echo "Back to Breeze."
