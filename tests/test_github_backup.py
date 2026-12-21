"""Exercise the unsigned path with small local files. No requests or uploads."""
import hashlib
import importlib.util
from io import BytesIO
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

IMAGE = Path(__file__).resolve().parents[1] / "image"
spec = importlib.util.spec_from_file_location("github_backup", IMAGE / "github_backup.py")
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)
rel = backup.rel
REV = "a" * 40


def test_offline_manual_sections(tmp_path):
    subprocess.run([sys.executable, "-I", str(IMAGE.parent / "desk/offline.py"), str(tmp_path)], check=True)
    manual = tmp_path / "manual"
    page = (manual / "security/index.html").read_text(encoding="utf-8")
    assert 'href="../connect-your-phone/index.html#grapheneos"' in page
    for article in manual.glob("*/index.html"):
        for target, section in re.findall(r'href="\.\./([a-z0-9-]+)/index\.html#([a-z0-9-]+)"',
                                          article.read_text(encoding="utf-8")):
            assert f'id="{section}"' in (manual / target / "index.html").read_text(encoding="utf-8")


@pytest.fixture
def files(tmp_path, monkeypatch):
    image = tmp_path / "tiger-shell-0.1.0-amd64.iso"
    image.write_bytes(bytes(range(256)) * 9 + b"tail")
    manifest = image.with_suffix(".packages")
    manifest.write_bytes(b"test\t1.0\n")
    for key, value in (("ISO", image), ("MANIFEST", manifest), ("OUT", tmp_path)):
        monkeypatch.setattr(rel, key, value)
    monkeypatch.setattr(backup, "DEST", tmp_path / "backup")
    monkeypatch.setattr(backup, "PART_SIZE", 1000)
    # Match the production chunk loop even in tiny fixtures.
    monkeypatch.setattr(backup, "BLOCK", 137)
    backup.prepare(REV)
    return image, backup.DEST


def test_split_and_recheck(files):
    image, folder = files
    digest, assets = backup.verify_local(REV)
    assert digest == hashlib.sha256(image.read_bytes()).hexdigest()
    assert len(assets) == 9
    assert (folder / (image.name + ".003")).stat().st_size == 308
    assert b"unsigned" in (folder / "release-notes.md").read_bytes()
    with pytest.raises(SystemExit):
        backup.prepare(REV)
    path = folder / (image.name + ".001")
    path.write_bytes(b"z" * 1000)
    with pytest.raises(SystemExit, match="Combined parts"):
        backup.verify_local(REV)
    path.unlink()
    with pytest.raises(SystemExit, match="Missing"):
        backup.verify_local(REV)


@pytest.mark.parametrize("shell,script", [("bash", "join-iso.sh"), ("pwsh", "join-iso.ps1")])
def test_join(files, shell, script):
    if (sys.platform == "win32" and shell == "bash") or not shutil.which(shell):
        pytest.skip(f"{shell} not available on this test host")
    image, folder = files
    cmd = ["bash", script] if shell == "bash" else ["pwsh", "-NoProfile", "-File", script]
    output = folder / image.name
    subprocess.run(cmd, cwd=folder, check=True)
    assert image.read_bytes() == output.read_bytes()
    assert subprocess.run(cmd, cwd=folder).returncode != 0
    assert image.read_bytes() == output.read_bytes()
    output.unlink()
    part = folder / (image.name + ".002")
    part.write_bytes(b"broken")
    assert subprocess.run(cmd, cwd=folder).returncode != 0
    assert not output.exists()
    part.unlink()
    assert subprocess.run(cmd, cwd=folder).returncode != 0
    assert not output.exists()


def test_draft_and_public_verification(files, monkeypatch):
    _, folder = files
    digest, assets = backup.verify_local(REV)
    public = "https://example.org/release"
    remote = {"tag_name": rel.TAG, "target_commitish": REV, "name": backup.TITLE, "draft": True,
              "body": (folder / "release-notes.md").read_text(encoding="utf-8"),
              "prerelease": True, "id": 123, "assets": [], "html_url": public, "published_at": "2026-12-20"}
    for name, value in assets.items():
        remote["assets"].append({"name": name, "digest": "sha256:" + value,
                                 "size": (folder / name).stat().st_size, "state": "uploaded",
                                 "browser_download_url": f"{public}/{name}"})
    first = remote["assets"].pop()
    with pytest.raises(SystemExit, match="missing"):
        backup.check_assets(remote, assets, True)
    monkeypatch.setattr(backup, "request", lambda path: {"visibility": "public", "sha": REV}
                        if not path or path.startswith("/commits/") else
                        {"object": {"sha": REV}} if path.startswith("/git/ref/") else remote)
    monkeypatch.setattr(backup, "find_release", lambda: remote)
    calls = []

    def run(args, **kw):
        calls.append(args[2])
        if args[2] == "upload":
            assert Path(args[4]).name == first["name"]
            remote["assets"].append(first)
        else:
            assert len(remote["assets"]) == len(assets)
            remote["draft"] = False
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", run)
    backup.publish(REV, assets)
    assert calls == ["upload", "edit"]
    monkeypatch.setattr(rel, "SITE", folder.parent)
    downloads = []
    monkeypatch.setattr(rel, "verify_public", lambda *args: downloads.append(args))
    backup.verify_public(REV, digest, assets, "")
    listing = folder.parent / "release.json"
    data = json.loads(listing.read_text())
    assert data["signed"] is False and data["backup"] == public and data["parts"] == 3
    assert not data["url"] and not data["signature"]
    mirror = f"https://huggingface.co/buckets/example/test/resolve/0.1.0/{rel.ISO.name}"
    backup.verify_public(REV, digest, assets, mirror)
    assert downloads[-1] == (mirror, rel.ISO.stat().st_size, digest)
    assert json.loads(listing.read_bytes())["url"] == mirror
    backup.verify_public(REV, digest, assets, "")
    assert downloads[-1][0] == mirror
    before = listing.read_bytes()
    with pytest.raises(SystemExit, match="permanent"):
        backup.verify_public(REV, digest, assets, mirror + "?temporary=1")
    assert listing.read_bytes() == before
    first["digest"] = "sha256:" + "0" * 64
    with pytest.raises(SystemExit, match="remote asset"):
        backup.verify_public(REV, digest, assets, "")
    assert listing.read_bytes() == before


@pytest.mark.parametrize("second", ["partial", "restart", "wrong range", "corrupt"])
def test_interrupted_public_download(monkeypatch, second):
    url = "https://example.org/iso"
    expected = hashlib.sha256(b"abcdef").hexdigest()
    requests = []

    def fetch(request, timeout):
        assert request.full_url == url
        requests.append(request.get_header("Range"))
        if len(requests) == 1:
            data, status = b"ab", 200
        elif second == "restart":
            data, status = b"abcdef", 200
        else:
            data, status = (b"cdef" if second != "corrupt" else b"cdeX"), 206
        response = BytesIO(data)
        response.url = "https://cdn.example.org/file"
        response.status = status
        response.headers = {"Content-Range": "bytes 1-5/6" if second == "wrong range" else "bytes 2-5/6"}
        return response

    monkeypatch.setattr(rel, "urlopen", fetch)
    monkeypatch.setattr(rel.time, "sleep", lambda _: None)
    if second in ("wrong range", "corrupt"):
        with pytest.raises(SystemExit, match="Unexpected byte range|Public bytes differ"):
            rel.verify_public(url, 6, expected)
    else:
        rel.verify_public(url, 6, expected)
    assert requests == [None, "bytes=2-"]
