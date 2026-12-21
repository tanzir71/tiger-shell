"""Publish the explicitly unsigned split preview. The signed release path stays separate."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release as rel
from release import check

PART_SIZE = 1_000_000_000
BLOCK = 4 * 1024 * 1024
API = f"repos/{rel.REPO}"
DEST = rel.OUT / f"github-{rel.VERSION}"
TITLE = f"Tiger Shell {rel.VERSION} for amd64 (unsigned preview)"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def split(image, folder, limit=PART_SIZE):
    """Stream from the original once. Write fixed-size, zero-padded parts."""
    size = image.stat().st_size
    check(0 < limit < 2**31 and 0 < size <= 994 * limit, "Check the part size or ISO length.")
    checks, whole = {}, hashlib.sha256()
    with image.open("rb") as source:
        for number, start in enumerate(range(0, size, limit), 1):
            target = folder / f"{image.name}.{number:03d}"
            remaining = min(size - start, limit)
            digest = hashlib.sha256()
            with target.open("xb") as out:
                while remaining:
                    data = source.read(min(remaining, BLOCK))
                    check(data, "The source ISO was truncated.")
                    digest.update(data)
                    whole.update(data)
                    out.write(data)
                    remaining -= len(data)
            checks[target.name] = digest.hexdigest()
        check(not source.read(1), "The source ISO grew.")
    return whole.hexdigest(), checks


def contents(image, manifest, revision, digest, parts):
    hashes = "\n".join(f"    '{value}'" for value in parts.values())
    files = {
        "SHA256SUMS": f"{digest}  {image.name}\n",
        "PARTS.sha256": "".join(f"{value}  {name}\n" for name, value in parts.items()),
        manifest.name: manifest.read_text(encoding="utf-8"),
        "release-notes.md": f"""# {TITLE}

This preview is **unsigned**. Checksums detect damaged downloads. They cannot authenticate the publisher.
Testing on physical computers and phones is still pending.
UEFI Secure Boot support is limited. The build includes a signed shim, but the Kali snapshot did not supply signed GRUB.

See the [Tiger Shell download page](https://tanzir71.github.io/tiger-shell/download/) for the full ISO and USB instructions.
The GitHub backup contains **{len(parts)} numbered parts** of one ISO ({image.stat().st_size:,} bytes).
Allow twice that amount of free space. Use a filesystem that supports large files.

1. Download every file from `{image.name}.001` to `{image.name}.{len(parts):03d}` into one folder.
2. Download the matching join script into that folder. On Windows run `.\\join-iso.ps1` in PowerShell. On Linux or macOS run `bash join-iso.sh`. Both check each part and the finished image. Alternatively, use 7-Zip to extract the first part.
3. Compare the SHA-256 of `{image.name}` with `{digest}`. Write only the complete ISO to a USB stick. Writing it erases the stick.

Kali snapshot {rel.PIN['date']}. Built from [`{revision[:12]}`](https://github.com/{rel.REPO}/commit/{revision}).
Use only on systems you own or have permission to work on.
""",
    }
    for name in ("join-iso.sh", "join-iso.ps1"):
        template = (rel.HERE / name).read_text(encoding="utf-8")
        files[name] = template.replace("@IMAGE@", image.name).replace("@SHA256@", digest).replace("@HASHES@", hashes)
    return {name: value.encode("utf-8") for name, value in files.items()}


def prepare(revision):
    check(not DEST.exists() and not DEST.is_symlink(), f"Already prepared at {DEST}.")
    check(shutil.disk_usage(rel.OUT).free > rel.ISO.stat().st_size, "Make room for a second copy of the ISO.")
    with tempfile.TemporaryDirectory(dir=rel.OUT) as work:
        folder = Path(work) / "backup"
        folder.mkdir()
        digest, parts = split(rel.ISO, folder, PART_SIZE)
        for name, data in contents(rel.ISO, rel.MANIFEST, revision, digest, parts).items():
            (folder / name).write_bytes(data)
        folder.rename(DEST)
    print(f"Prepared {len(parts)} parts. Original ISO retained at {rel.ISO}.")


def verify_local(revision):
    check(DEST.is_dir() and not DEST.is_symlink(), "Prepare the backup first.")
    size = rel.ISO.stat().st_size
    parts = {}
    whole = hashlib.sha256()
    for i, start in enumerate(range(0, size, PART_SIZE), 1):
        path = DEST / f"{rel.ISO.name}.{i:03d}"
        check(not path.is_symlink() and path.is_file() and path.stat().st_size == min(PART_SIZE, size - start),
              f"Missing or incorrectly sized part {path.name}.")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            while data := stream.read(BLOCK):
                whole.update(data)
                digest.update(data)
        parts[path.name] = digest.hexdigest()
    expected = sha(rel.ISO)
    check(whole.hexdigest() == expected, "Combined parts differ from the original ISO.")
    files = contents(rel.ISO, rel.MANIFEST, revision, expected, parts)
    for name, content in files.items():
        path = DEST / name
        check(not path.is_symlink() and path.is_file() and path.read_bytes() == content, f"Check {name}.")
    assets = {**parts, **{k: hashlib.sha256(v).hexdigest() for k, v in files.items()}}
    check({p.name for p in DEST.iterdir()} == assets.keys(), "Unexpected files in backup directory.")
    print(f"Verified {len(parts)} parts against {rel.ISO.name} ({expected}).", flush=True)
    return expected, assets


def request(path):
    return json.loads(rel.command("gh", "api", API + path))


def find_release():
    # Include drafts, which cannot reliably be found through the public tag endpoint.
    matches = [item for item in request("/releases?per_page=100") if item["tag_name"] == rel.TAG]
    check(len(matches) <= 1, "Duplicate releases for this tag.")
    return matches[0] if matches else None


def check_release(item, revision):
    check(item and item["name"] == TITLE and item["target_commitish"] == revision and item["prerelease"],
          "Expected an unsigned preview for this exact build revision.")
    check(item["body"].replace("\r\n", "\n").strip() ==
          (DEST / "release-notes.md").read_text(encoding="utf-8").strip(), "Check the release notes.")


def check_assets(item, assets, complete=False):
    remote = {}
    for asset in item["assets"]:
        name = asset["name"]
        check(name in assets and name not in remote and asset["state"] == "uploaded" and
              asset["size"] == (DEST / name).stat().st_size and asset["digest"] == "sha256:" + assets[name],
              f"Unexpected or incomplete remote asset {name}. Inspect the release before retrying.")
        remote[name] = asset["browser_download_url"]
    if complete:
        check(remote.keys() == assets.keys(), "Some release assets are missing.")
    return remote


def publish(revision, assets):
    check(request("")["visibility"] == "public", "Check the repository visibility.")
    check(request("/commits/" + revision)["sha"] == revision, "Push the source revision first.")
    item = find_release()
    if not item:
        tags = request("/git/matching-refs/tags/" + rel.TAG)
        check(not any(t["ref"] == "refs/tags/" + rel.TAG for t in tags), "This tag already exists.")
        subprocess.run(["gh", "release", "create", rel.TAG, "--repo", rel.REPO, "--target", revision,
                        "--draft", "--prerelease", "--title", TITLE, "--notes-file", DEST / "release-notes.md"],
                       check=True)
        item = find_release()
    check_release(item, revision)
    check(item["draft"], "Already public. Run verify instead.")
    existing = check_assets(item, assets)
    for name in assets:
        if name in existing:
            continue
        print(f"Uploading {name}", flush=True)
        for attempt in range(3):
            upload = subprocess.run(["gh", "release", "upload", rel.TAG, DEST / name, "--repo", rel.REPO])
            if upload.returncode == 0:
                break
            time.sleep(5 * (attempt + 1))
            if name in check_assets(request(f"/releases/{item['id']}"), assets):
                break
        else:
            sys.exit(f"Upload stopped at {name}. The draft remains private.")
    item = request(f"/releases/{item['id']}")
    check_release(item, revision)
    check(item["draft"], "The draft status changed.")
    check_assets(item, assets, complete=True)
    subprocess.run(["gh", "release", "edit", rel.TAG, "--repo", rel.REPO, "--draft=false",
                    "--prerelease", "--latest=false"], check=True)


def verify_public(revision, digest, assets, mirror):
    item = request("/releases/tags/" + rel.TAG)
    check_release(item, revision)
    check(not item["draft"] and request("/git/ref/tags/" + rel.TAG)["object"]["sha"] == revision,
          "Check the published tag.")
    links = check_assets(item, assets, complete=True)
    for name, url in links.items():
        rel.verify_public(url, (DEST / name).stat().st_size, assets[name])
    size = rel.ISO.stat().st_size
    listing = rel.SITE / "release.json"
    if not mirror and listing.is_file():
        previous = json.loads(listing.read_text(encoding="utf-8"))
        if previous.get("sha256") == digest and previous.get("backup") == item["html_url"]:
            mirror = previous.get("url", "")
    if mirror:
        url = urlsplit(mirror)
        check(url.scheme == "https" and url.hostname and not (url.username or url.password or url.fragment or url.query),
              "Use a permanent public HTTPS file URL without credentials.")
        rel.verify_public(mirror, size, digest)
    rel.write_listing(dict(schema=1, available=True, signed=False, version=rel.VERSION,
                           date=item["published_at"][:10], size=f"{size / 1e9:.2f} GB", bytes=size,
                           file=rel.ISO.name, url=mirror, sha256=digest, backup=item["html_url"],
                           parts=sum(name.startswith(rel.ISO.name + ".") for name in assets),
                           partChecksums=links["PARTS.sha256"],
                           checksums=links["SHA256SUMS"], packages=links[rel.MANIFEST.name],
                           notes=links["release-notes.md"], torrent="", signature="", publicKey="", fingerprint=""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "check", "publish", "verify"))
    parser.add_argument("--mirror", default="", help="Optional permanent public URL for the complete ISO")
    args = parser.parse_args()
    revision = rel.build_revision()
    if args.stage == "prepare":
        prepare(revision)
    digest, assets = verify_local(revision)
    if args.stage == "publish":
        publish(revision, assets)
    if args.stage in ("publish", "verify"):
        verify_public(revision, digest, assets, args.mirror)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as error:
        sys.exit(f"Backup stopped: {error}. No download listing was written.")
