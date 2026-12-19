# Build the live image

Use a regular account on amd64 Linux with Docker, Git, Python 3.11 or later, `gpgv`, `dpkg-deb` and `flock`. Keep this checkout on a Linux filesystem with at least 120 GB free. Kali's builder mounts a chroot inside its container. A Windows shared folder cannot hold that filesystem.

1. From the repository root, run `bash packaging/container.sh`. Keep the printed local key fingerprint. For a workflow build, extract the full repository artifact into `image/work/repo/` and use the fingerprint from the same workflow log.
2. Set `TIGER_ARCHIVE_KEY` to those 40 uppercase hexadecimal characters and export it. This is the public fingerprint. No private signing key is needed on the image builder.
3. Run `bash image/build.sh`. The signed package list, package hashes, architecture, versions and Kali snapshot are checked before the build. A moved `kali-last-snapshot` stops the build. Keep a copy of the pinned mirror for later rebuilds.
4. The ISO, exact byte count (`.size`) and installed versions (`.packages`) appear in `image/output/` after the second snapshot and version checks. The upstream build log stays in the per-build directory under `image/work/`. Keep the files together for release. This command does not write a USB stick.

The boot menu uses the supplied Kalo wallpaper, tiger and Phosphor glyphs. Run `python image/boot_art.py` with Pillow and PySide6 to regenerate those PNGs after artwork changes. The builder converts Geist to GRUB fonts inside the container. Older BIOS computers use the same choices with one help line for the selected entry.
