# Signing key for theme downloads

`allowed_signers` holds the **public** key that signs theme files and the theme list (`ssh-keygen -Y`, namespace
`avola-theme`, identity `themes@avola`; the old namespace `gladsheim-theme` is still allowed for files signed before 19 Dec 2026). The Avola image ships the same line as
`/usr/share/avola/keys/allowed_signers`. The private key exists only as the GitHub secret `THEME_SIGNING_KEY`
(environment `theme-release`). A second line may be added here (and in the image) to change keys.

Check a file: `ssh-keygen -Y verify -f keys/allowed_signers -I themes@avola -n avola-theme -s <file>.sig < <file>`
(older files: `-n gladsheim-theme`, same identity).
