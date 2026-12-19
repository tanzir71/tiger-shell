"""Check the signed local package set and the exact Kali snapshot around a live build."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
PIN = tomllib.loads((HERE / "pin.toml").read_text(encoding="utf-8"))


def snapshot():
    # The Kali alias can advance between releases. Fail closed if it moves.
    url = f"{PIN['mirror']}/dists/{PIN['suite']}/InRelease"
    with urlopen(url, timeout=45) as response:
        data = response.read(1024 * 1024)
    if hashlib.sha256(data).hexdigest() != PIN["inrelease"]:
        sys.exit(f"The Kali mirror differs from {PIN['date']}. Use the matching snapshot or review the pins.")


def versions(text, expected):
    installed = {}
    for line in text.splitlines():
        name, version = line.split()
        installed[name.removesuffix(":amd64")] = version
    missing = [f"{key}: expected {v}, found {installed.get(key, 'no package')}"
               for key, v in expected.items() if installed.get(key) != v]
    if missing:
        sys.exit("\n".join(missing))
    print(f"{len(expected)} pinned versions confirmed.")


def stage(repo, destination, finger):
    key = repo / "tiger-archive-keyring.gpg"
    if not re.fullmatch(r"[0-9A-F]{40}", finger):
        sys.exit("Set TIGER_ARCHIVE_KEY to the fingerprint printed by the package build.")
    signed = subprocess.check_output(["gpgv", "--status-fd", "1", "--keyring", str(key),
                                      str(repo / "SHA256SUMS.sig"), str(repo / "SHA256SUMS")], text=True)
    if f"[GNUPG:] VALIDSIG {finger} " not in signed:
        sys.exit("The local package signing key changed.")
    pending = PIN["local"].copy()
    destination.mkdir()
    for line in (repo / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", 1)
        file = (repo / name).resolve(strict=True)
        if not file.is_relative_to(repo / "pool") or not file.is_file():
            sys.exit("Expected a package inside the local repository pool.")
        target = destination / file.name
        shutil.copyfile(file, target)
        with target.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                sys.exit(f"Package changed: {file.name}")
        info = subprocess.check_output(["dpkg-deb", "-f", str(target), "Package", "Version", "Architecture"],
                                       text=True)
        fields = dict(row.split(": ", 1) for row in info.splitlines())
        package, arch = fields["Package"], fields["Architecture"]
        if (arch not in ("all", PIN["architecture"]) or not target.name.endswith(f"_{arch}.deb")
                or pending.pop(package, None) != fields["Version"]):
            sys.exit(f"Unexpected local package: {file.name}")
    if pending:
        sys.exit("Build the complete package set first. Missing: " + ", ".join(pending))
    print(f"Staged {len(PIN['local'])} signed local packages.")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["pins"]:
            snapshot()
            for key in ("builder", "commit", "mirror", "suite", "version", "architecture", "inrelease"):
                print(PIN[key])
        case ["builder"]:
            versions(sys.stdin.read(), PIN["builder_packages"])
        case ["stage", repo, destination, fingerprint]:
            stage(Path(repo).resolve(), Path(destination), fingerprint)
        case ["finish", manifest]:
            snapshot()
            versions(Path(manifest).read_text(encoding="utf-8"), PIN["packages"] | PIN["local"])
        case _:
            sys.exit("Use image/build.sh to build the stick.")
