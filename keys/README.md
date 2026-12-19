# Signing key for theme downloads

`allowed_signers` holds the **public** key that signs theme files and the theme list (`ssh-keygen -Y`, namespace
`gladsheim-theme`, identity `themes@gladsheim`). The Avola image ships the same line as
`/usr/share/avola/keys/allowed_signers`. The private key exists only as the GitHub secret `THEME_SIGNING_KEY`
(environment `theme-release`). A second line may be added here (and in the image) to change keys.

**Rename to Avola (planned):** once the image's line reads `themes@avola namespaces="avola-theme,gladsheim-theme"`,
this file and the release workflow switch to `themes@avola` / `avola-theme`. Until then everything stays `gladsheim-theme`.

Check a file: `ssh-keygen -Y verify -f keys/allowed_signers -I themes@gladsheim -n gladsheim-theme -s <file>.sig < <file>`
