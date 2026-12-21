# Build the live image

Use a regular account on amd64 Linux with Docker, Git, Python 3.11 or later, `gpgv`, `dpkg-deb` and `flock`. Keep this checkout on a Linux filesystem with at least 120 GB free. Kali's builder mounts a chroot inside its container. A Windows shared folder cannot hold that filesystem.

1. From the repository root, run `bash packaging/container.sh`. Keep the printed local key fingerprint. For a workflow build, extract the full repository artifact into `image/work/repo/` and use the fingerprint from the same workflow log.
2. Set `TIGER_ARCHIVE_KEY` to those 40 uppercase hexadecimal characters and export it. This is the public fingerprint. No private signing key is needed on the image builder.
3. Run `bash image/build.sh`. The signed package list, package hashes, architecture, versions and Kali snapshot are checked before the build. A moved `kali-last-snapshot` stops the build. Keep a copy of the pinned mirror for later rebuilds.
4. The ISO, exact byte count (`.size`) and installed versions (`.packages`) appear in `image/output/` after the second snapshot and version checks. The upstream build log stays in the per-build directory under `image/work/`. Keep the files together for release. This command does not write a USB stick.

The boot menu uses the supplied Kalo wallpaper, tiger and Phosphor glyphs. Run `python image/boot_art.py` with Pillow and PySide6 to regenerate those PNGs after artwork changes. The builder converts Geist to GRUB fonts inside the container. Older BIOS computers use the same choices with one help line for the selected entry.

## Publish an unsigned preview with a GitHub backup

The preview keeps the signed package repository, the pinned Kali snapshot and the version checks. It does not use a release signing key. Run the following commands from the checkout with Python 3.11 or later and GitHub CLI authenticated for this repository. On Linux use `python3` if needed.

```
python -I image/github_backup.py prepare
python -I image/github_backup.py check
python -I image/github_backup.py publish
```

Preparation keeps the original ISO and its three build records in `image/output/`. Allow space for a second ISO. The `github-VERSION` folder holds numbered parts of at most 1,000,000,000 bytes, checksums, a package list, release notes and self-contained Windows and Linux/macOS join scripts. Each script validates the parts and the final file. A checksum detects damaged files but cannot establish who made the build.

Publishing creates a draft for the source commit. A retry resumes the matching draft and leaves existing assets untouched. An unexpected asset, digest, tag or build revision stops publication. Once GitHub reports matching sizes and SHA-256 digests for the complete set, the draft becomes a public unsigned prerelease. The website listing changes locally only after anonymous downloads verify. Review the listing and commit it separately. No ISO or numbered part belongs in Git.

If a public download fails, run `python -I image/github_backup.py verify` to repeat verification. When you have chosen a permanent public host, upload the unchanged ISO there. Add `--mirror https://HOST/PATH/IMAGE.iso` to the verification command. The new address must return the complete ISO over HTTPS. The GitHub backup remains available.

## Release a signed build with a web seed

Publishing is the final M9 step. Keep the release key offline. The temporary package key cannot sign a release. Keep all remote settings in your local environment and rclone configuration.

1. On the release host, keep the ISO and its `.size`, `.packages` and `.commit` files in `image/output/`. Export `TIGER_PUBLIC_BASE` as the public HTTPS directory served by R2. Run `bash image/release.sh prepare`. It reads the whole ISO, makes `SHA256SUMS`, a single-file torrent with an HTTPS web seed, and notes from the build commit’s roadmap. The new folder is `image/output/release-VERSION/`. An existing folder stops preparation.
2. On the offline signer, use a trusted copy of `release.sh`. Check the image independently. Set `TIGER_VERIFIED_SHA256` to its verified lowercase SHA-256 and `TIGER_SIGNER` to the full uppercase fingerprint of your primary release key. Export both. Copy only `SHA256SUMS` into a clean directory and run `bash image/release.sh sign DIRECTORY`. Return `SHA256SUMS.sig` and the public `tiger-shell.asc` to the prepared folder. Never move the private key.
3. On the release host, set `TIGER_SIGNER` from your trusted record. Export `TIGER_R2_DEST` as `remote:bucket/directory` matching the public base. Check that `gh` can create releases for `tanzir71/tiger-shell`. Run `bash image/release.sh publish`. It checks the signature and the prepared files, uploads the ISO with `rclone --immutable`, then verifies the whole public download. It creates a GitHub release tagged `vVERSION` with the small files. Allow for one full download in addition to the upload.
4. Once all public files match, review and ship `docs/data/release.json` in M9-09. If GitHub has already published the release but a link failed, correct the hosting problem and run `bash image/release.sh verify`. This repeats all public downloads without uploading again. A failed check leaves the previous listing intact.
