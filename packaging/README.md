# Build the packages

On an amd64 Linux machine with Docker access, run `bash packaging/container.sh` as a regular user. The builder checks the Kali snapshot before installing dependencies. It builds the six desktop packages, the three KDE Connect binaries, Slate, Ingle, SayDraft and the small multilingual model. `JOBS=2` is the default.

The complete local source is `image/work/repo/`. The build prints its public key fingerprint. Keep that fingerprint with the build log. The temporary private key stays inside the container and is removed when the build ends. The release signing key stays offline. The manual **Tiger Shell packages** workflow produces the same repository as a seven-day artifact.

`bash packaging/container.sh --desk-only` builds the six repository packages into `image/work/desk-repo/`. This leaves an existing full repository alone. The image builder needs the full set.

For an existing Plasma account run `desk setup` in Terminal. Use `desk setup --undo` before removing the packages. New accounts receive a one-time Plasma autostart entry. Setup records the former unit states, KWin script preferences, panel layout and shortcut owners. The command leaves personal files and app preferences in place. Checkout installs have their own installer and uninstaller; remove those before switching to packages.
