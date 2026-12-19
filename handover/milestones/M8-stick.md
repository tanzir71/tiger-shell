# M8 The stick

Write all of this anywhere. Building it needs Linux: a container with `docker.io/kalilinux/kali-rolling`. Packages can be built by a GitHub workflow in that container. The image can't: it needs about 120 GB, so it is built on the owner's Linux computer (`OWNER.md`). If there is none, write everything, check what can be checked, `ship` the scripts, and say in the note that the image itself has not been built.

### M8-01 Packages
Files: `packaging/debian/`, `packaging/build.sh`, `.github/workflows/packages.yml` (by hand only: `workflow_dispatch`).

Five packages from this repository, plus the ones from `tools/`. `tiger-shell` depends on all the others and on `kwin-wayland`, `kwin-style-aurorae`, `appmenu-gtk3-module`, `wl-clipboard`, `brightnessctl`, `tealdeer`, `keepassxc`, `fcitx5`, `fcitx5-m17n`, `tesseract-ocr-ben`, `python3-pyside6.qtquick`, `qml6-module-org-kde-layershell`, `kdeconnect (>= 26.08.3-1+tiger1)`. Installing turns the desk on for new users. For a user who exists, `desk setup` does it, and `desk setup --undo` takes them back to stock Kali. `build.sh` makes a signed local package source with `reprepro` in `image/work/repo`.

### M8-02 An image with every Kali tool
Files: `image/build.sh`, `image/pin.toml`, `image/variant-tiger/`.

Kali's own builder does the work: `https://gitlab.com/kalilinux/build-scripts/kali-live`, at a fixed commit. Our script clones it into `image/work/`, copies `variant-tiger/` to `kali-config/variant-tiger/`, puts our packages in its `packages.chroot/`, and runs `./build-in-container.sh --variant tiger`. The variant's `package-lists/kali.list.chroot`:

```
kali-linux-core
kali-desktop-live
kali-desktop-kde
kali-linux-everything
kali-linux-labs
tiger-shell
```

`auto/config` copies a variant's whole folder over the common one, so our boot menu, hooks and `includes.chroot/` all go in there. Fixed mirror snapshot and versions in `pin.toml`, so anyone can make the same image. Write the size and the package list beside the result.

### M8-03 Three ways to start
Files: `image/variant-tiger/bootloaders/grub-pc/{grub.cfg,theme/}`, `image/variant-tiger/bootloaders/syslinux_common/`. Picture: `6.1-start`.

| Name | Line under it | Boot options |
|---|---|---|
| My desk | Opens your saved work. Asks for your passphrase | `persistent=cryptsetup persistence-encryption=luks persistence` |
| Leave no trace | Nothing is saved. Good for a borrowed computer | `systemd.swap=no` (M9-07: never swap onto the computer's disk) |
| Touch nothing | Never opens this computer's own drives | `noswap noautomount systemd.swap=no` |

Keep Kali's `@KERNEL_LIVE@`, `@APPEND_LIVE@` and `@INITRD_LIVE@` marks. Ten seconds, first entry chosen. Our dark colour, Geist turned into a GRUB font with `grub-mkfont`, the tiger above. Remove the beep. Kali's other entries go under **More**. The bar says which of the three you are in. Manual page: `three-ways-to-start`.

### M8-04 Save your work, locked
Files: `desk/tigershell/stick.py`, `desk/tigershell/areas/stick.py`, `desk/polkit/`, `desk/ui/Stick.qml`.

`desk stick setup`, also the window: finds the stick the desk started from (`findmnt -no SOURCE /run/live/medium`, then its parent disk), shows its maker, size and free room, and asks once, with the name typed out. Then, through one small admin helper that does only this: a new partition in the free space after the last one, `cryptsetup luksFormat --type luks2`, `mkfs.ext4 -L persistence`, and `persistence.conf` with `/ union`. Restart into My desk.

It must refuse: any disk that isn't the one the desk is running from, a disk with no free room after the image, a partition labelled `persistence` that exists already. It never shrinks, moves or erases a partition. Read the plan back from the helper before doing it, and show that, not what we meant to do.

`desk stick` shows what fills it. **Make a copy** writes the encrypted partition to a file or a second stick. Manual page: `save-your-work`.

### M8-05 Your first ten minutes
File: `desk/ui/Welcome.qml`. Shown once. Five small steps, each can be skipped: language and keyboard (English, Bangla, and the layouts Probhat and Khipro), theme, save your work (M8-04), connect your phone (M7-02), one thing to try ("Ask the launcher: what is on my network"). Ends with "Meta and Space finds everything else." Manual page: `first-ten-minutes`.

### M8-06 The manual, offline
Write every page in `docs/data/manual.json` that still says `written: false` for an item that is built. Ship `docs/manual/` in `tiger-shell-core`, opened by Help in the bar, with links that stay on the stick. Check that each command on each page exists in the contracts.

### M8-07 Signed downloads
Files: `image/release.sh`, `docs/data/release.json`.

Makes `SHA256SUMS` and `SHA256SUMS.sig`, a torrent with the download address as a web seed, and release notes from the log in `roadmap.json`. Uploads the image to R2 with `rclone` (the owner's settings, never in the repository), the small files to a GitHub release, then writes `release.json`. From then on the download page and the main buttons change by themselves. Publish the public key on the Security page. `available` becomes true only when every address answers.
