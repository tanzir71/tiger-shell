"""Stage selected local reference pages for tealdeer 1.9 at package time."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from urllib.request import urlopen
from zipfile import ZipFile

# The v2.3 release assets get refreshed. Pin the source revision of the tag instead.
REVISION = "3b17800dbd75c5e19287e2f955c5886c446d2ec3"
ARCHIVE = "https://codeload.github.com/tldr-pages/tldr/zip/" + REVISION
DIGEST = "72feb7da27d34c16442a38f251a1029d081d69d0e94bd302cda7c13abc3e6282"


def stage(destination):
    with urlopen(ARCHIVE, timeout=60) as response:
        payload = response.read(20 * 1024 * 1024)
    if sha256(payload).hexdigest() != DIGEST:
        sys.exit("The tldr-pages archive differs from the pinned source. No pages installed.")
    names = (Path(__file__).parent / "registry/tldr.txt").read_text(encoding="utf-8").split()
    if len(names) != len(set(names)) or not all(n and n[0].isalnum() and
            all(c.isalnum() or c in ".+_-" for c in n) for n in names):
        sys.exit("Check for duplicate or invalid command names in tldr.txt.")
    prefix = f"tldr-{REVISION}/"
    pages = {}
    with ZipFile(BytesIO(payload)) as archive:
        files = set(archive.namelist())
        for name in names:
            for platform in ("linux", "common"):
                leaf = f"{platform}/{name}.md"
                path = prefix + "pages/" + leaf
                if path in files:
                    pages[leaf] = archive.read(path)
                    break
            else:
                sys.exit(f"Missing tldr page: {name}")
        license_text = archive.read(prefix + "LICENSE.md")
    for leaf, content in pages.items():
        target = destination / "tldr-pages/pages.en" / leaf
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    (destination / "LICENSE.md").write_bytes(license_text)
    (destination / "SOURCE").write_text(
        f"From tldr-pages, CC BY 4.0\nhttps://github.com/tldr-pages/tldr/tree/{REVISION}\n"
        "English pages selected for Tiger Shell. Examples are shortened for display.\n", encoding="utf-8")
    print(f"Installed {len(pages)} offline command pages.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: fetch_tldr.py STAGING_DIRECTORY")
    stage(Path(sys.argv[1]))
