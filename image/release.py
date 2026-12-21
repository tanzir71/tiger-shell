"""Assemble and publish one version. No credentials, private key or image enter the site."""
import hashlib
from http.client import IncompleteRead
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory, NamedTemporaryFile
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import PIN, versions

REPO = "tanzir71/tiger-shell"
SITE = HERE.parent / "docs/data"
VERSION = PIN["version"]
TAG = f"v{VERSION}"
STEM = f"tiger-shell-{VERSION}-amd64"
OUT = HERE / "output"
ISO = OUT / f"{STEM}.iso"
FOLDER = OUT / f"release-{VERSION}"
SUMS = FOLDER / "SHA256SUMS"
SIG = FOLDER / "SHA256SUMS.sig"
KEY = FOLDER / "tiger-shell.asc"
NOTES = FOLDER / "release-notes.md"
TORRENT = FOLDER / (ISO.name + ".torrent")
MANIFEST = OUT / f"{STEM}.packages"


def check(ok, message):
    if not ok:
        sys.exit(message)


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def public_image():
    base = os.getenv("TIGER_PUBLIC_BASE", "").rstrip("/")
    check(re.fullmatch(r"https://[A-Za-z0-9.-]+(?:/[A-Za-z0-9_.~-]+)*", base)
          and ".." not in base, "Set TIGER_PUBLIC_BASE to the public HTTPS directory on R2.")
    return f"{base}/{ISO.name}"


def image_data(url):
    # BEP 3 single-file metadata with a BEP 19 web seed. No private tracker or local paths.
    size = ISO.stat().st_size
    check(size > 0 and str(size) == ISO.with_suffix(".size").read_text().strip(), "The ISO size changed.")
    digest = hashlib.sha256()
    piece_size = 4 * 1024 * 1024
    pieces = bytearray()
    with ISO.open("rb") as stream:
        while piece := stream.read(piece_size):
            digest.update(piece)
            pieces.extend(hashlib.sha1(piece, usedforsecurity=False).digest())

    def string(value):
        return str(len(value)).encode() + b":" + value

    info = (b"d6:lengthi" + str(size).encode() + b"e4:name" + string(ISO.name.encode())
            + b"12:piece lengthi" + str(piece_size).encode() + b"e6:pieces" + string(bytes(pieces)) + b"e")
    torrent = b"d4:info" + info + b"8:url-list" + string(url.encode()) + b"e"
    return size, digest.hexdigest(), torrent


def notes(revision, digest):
    roadmap = json.loads(command("git", "show", revision + ":docs/data/roadmap.json"))
    rows = []
    seen = set()
    for entry in roadmap["log"]:
        if entry["state"] in ("done", "tested") and entry["id"] not in seen:
            seen.add(entry["id"])
            rows.append(f"- {entry['text']}")
        if len(rows) == 12:
            break
    check(rows, "The image revision has no completed roadmap entries.")
    return (f"# Tiger Shell {VERSION} for amd64\n\nKali snapshot: {PIN['date']}. Source: `{revision}`.\n\n"
            f"Image: {public_image()}\n\nSHA-256: `{digest}`\n\n"
            "[Check the signature](https://tanzir71.github.io/tiger-shell/manual/security/) "
            "before writing the image. Use only on systems you own or have permission to work on.\n\n"
            "## Recent changes\n\n" + "\n".join(rows) + "\n")


def signer():
    expected = os.getenv("TIGER_SIGNER", "")
    check(re.fullmatch(r"[A-F0-9]{40}|[A-F0-9]{64}", expected), "Set the trusted primary fingerprint in TIGER_SIGNER.")
    check(KEY.read_bytes().startswith(b"-----BEGIN PGP PUBLIC KEY BLOCK-----"), "Supply the exported public key.")
    with TemporaryDirectory() as home:
        gpg = ["gpg", "--no-options", "--homedir", home, "--batch", "--no-auto-key-retrieve"]
        listing = command(*gpg, "--with-colons", "--show-keys", KEY).splitlines()
        check(sum(row.startswith("pub:") for row in listing) == 1
              and not any(row.startswith(("sec:", "ssb:")) for row in listing)
              and next((row.split(":")[9] for row in listing if row.startswith("fpr:")), "") == expected,
              "The public key does not match the trusted primary fingerprint.")
        subprocess.run([*gpg, "--import", KEY], check=True)
        # Only export verified public packets, even if the supplied file contained extra data.
        public = subprocess.check_output([*gpg, "--armor", "--export-options", "export-minimal", "--export", expected])
        check(public and public == KEY.read_bytes(), "Supply the minimal public export from release.sh sign.")
        status = command(*gpg, "--status-fd", "1", "--verify", SIG, SUMS)
        valid = [row.split() for row in status.splitlines() if row.startswith("[GNUPG:] VALIDSIG ")]
        check(len(valid) == 1 and expected in (valid[0][2], valid[0][-1])
              and not re.search(r"\[GNUPG:\] (?:EXPKEYSIG|EXPSIG|REVKEYSIG|BADSIG|ERRSIG)", status),
              "The release signature is missing, expired or made by another key.")
    return expected


def assets():
    return {"torrent": TORRENT, "checksums": SUMS, "signature": SIG,
            "publicKey": KEY, "packages": MANIFEST, "notes": NOTES}


def publish(revision, url, size, digest):
    remote = os.getenv("TIGER_R2_DEST", "").rstrip("/")
    check(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*:[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", remote)
          and ".." not in remote, "Set TIGER_R2_DEST to the configured rclone remote and bucket directory.")
    check(command("gh", "repo", "view", REPO, "--json", "visibility", "--jq", ".visibility") == "PUBLIC",
          "Check the GitHub account and repository.")
    tags = json.loads(command("gh", "api", f"repos/{REPO}/git/matching-refs/tags/{TAG}"))
    check(not any(t["ref"] == "refs/tags/" + TAG for t in tags), "This tag exists. Use verify for an existing release.")
    subprocess.run(["rclone", "copyto", "--immutable", ISO, f"{remote}/{ISO.name}"], check=True)
    verify_public(url, size, digest)
    subprocess.run(["gh", "release", "create", TAG, "--repo", REPO, "--target", revision,
                    "--title", f"Tiger Shell {VERSION}", "--notes-file", NOTES, *assets().values()], check=True)


def verify_public(url, size, digest):
    # Retry the stable, anonymous URL so the host can issue a fresh redirect.
    check(urlsplit(url).scheme == "https", "Expected HTTPS for public downloads.")
    total, actual = 0, hashlib.sha256()
    for attempt in range(4):
        headers = {"Accept-Encoding": "identity"}
        if total:
            headers["Range"] = f"bytes={total}-"
        try:
            with urlopen(Request(url, headers=headers), timeout=120) as response:
                check(urlsplit(response.url).scheme == "https", f"Unavailable: {url}")
                if response.status == 200:
                    # A host may ignore Range and return the entire file.
                    total, actual = 0, hashlib.sha256()
                else:
                    check(total and response.status == 206 and
                          response.headers.get("Content-Range") == f"bytes {total}-{size-1}/{size}",
                          f"Unexpected byte range: {url}")
                while data := response.read(1024 * 1024):
                    total += len(data)
                    check(total <= size, f"Unexpected download length: {url}")
                    actual.update(data)
                if total == size:
                    break
                raise OSError("Short download")
        except (OSError, IncompleteRead):
            check(attempt < 3 and total < size, f"Download interrupted at {total} bytes: {url}")
            print(f"Retrying {url} after {total} bytes.", flush=True)
            time.sleep(5 * (attempt + 1))
    check(total == size and actual.hexdigest() == digest, f"Public bytes differ: {url}")
    print(f"Verified {url}")


def build_revision():
    check(re.fullmatch(r"\d+\.\d+\.\d+", VERSION) and PIN["architecture"] == "amd64", "Check image/pin.toml.")
    for path in (ISO, MANIFEST, ISO.with_suffix(".size"), ISO.with_suffix(".commit")):
        check(path.is_file() and not path.is_symlink(), f"Build the image first. Missing regular file: {path.name}")
    revision = ISO.with_suffix(".commit").read_text().strip()
    check(re.fullmatch("[0-9a-f]{40}", revision) and
          command("git", "show", revision + ":image/pin.toml") == (HERE / "pin.toml").read_text().strip(),
          "Check the source commit and image pins.")
    versions(MANIFEST.read_text(), PIN["packages"] | PIN["local"])
    size = ISO.stat().st_size
    check(size > 0 and str(size) == ISO.with_suffix(".size").read_text().strip(), "The ISO size changed.")
    return revision


def main(stage):
    revision = build_revision()
    url = public_image()
    size, digest, torrent = image_data(url)
    content = {SUMS: f"{digest}  {ISO.name}\n".encode(), TORRENT: torrent, NOTES: notes(revision, digest).encode()}
    if stage == "prepare":
        FOLDER.mkdir(mode=0o700)
        for file, data in content.items():
            file.write_bytes(data)
        print(f"Prepared {FOLDER}. Check the ISO independently, then sign SHA256SUMS offline.")
        return
    check(not FOLDER.is_symlink() and all(p.is_file() and not p.is_symlink() for p in assets().values()),
          "Prepare the files and return the public key and detached signature first.")
    check(all(file.read_bytes() == data for file, data in content.items()),
          "The prepared files, image or web seed changed. Review the release again.")
    fingerprint = signer()
    if stage == "publish":
        publish(revision, url, size, digest)
    release = json.loads(command("gh", "release", "view", TAG, "--repo", REPO, "--json", "isDraft,publishedAt"))
    check(not release["isDraft"] and release["publishedAt"], "The release is still a draft.")
    check(command("gh", "api", f"repos/{REPO}/commits/{TAG}", "--jq", ".sha") == revision,
          "The release tag points to a different commit.")
    links = {}
    for key, file in assets().items():
        links[key] = f"https://github.com/{REPO}/releases/download/{TAG}/{file.name}"
        verify_public(links[key], file.stat().st_size, hashlib.sha256(file.read_bytes()).hexdigest())
    if stage == "verify":
        verify_public(url, size, digest)
    data = dict(schema=1, available=True, version=VERSION, date=release["publishedAt"][:10],
                size=f"{size / 1e9:.2f} GB", bytes=size, file=ISO.name, url=url, sha256=digest,
                fingerprint=fingerprint, **links)
    write_listing(data)


def write_listing(data):
    with NamedTemporaryFile("w", encoding="utf-8", dir=SITE, delete=False) as output:
        json.dump(data, output, indent=1)
        output.write("\n")
        output.flush()
        os.fsync(output.fileno())
    os.chmod(output.name, 0o644)
    os.replace(output.name, SITE / "release.json")
    print("Verified all public files. Publish docs/data/release.json with the release commit.")


if __name__ == "__main__":
    try:
        stage, = sys.argv[1:]
        check(stage in ("prepare", "publish", "verify"), "Use image/release.sh.")
        main(stage)
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as error:
        sys.exit(f"Release stopped: {error}. The download listing has not changed.")
