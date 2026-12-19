"""Accept .markdown wherever Slate's local desktop pipeline requires .md."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
for module, names in {
    "core": ("launchAction", "wikiCompletion"),
    "storage": ("fileIO", "fileSpace", "replaceBatch", "tidyBatch"),
    "ui": ("native/nativeLaunchSource", "browser/editorSheetPath", "browser/workspaceStore",
           "browser/workspacePalette", "search/searchResults", "search/WorkspaceSearchDialog"),
}.items():
    for name in names:
        file = root / "packages" / module / "src" / (name + (".tsx" if name.endswith("Dialog") else ".ts"))
        text = file.read_text(encoding="utf-8")
        if r"\.md$/i" not in text:
            sys.exit(f"Recheck Markdown handling in {name}.")
        file.write_text(text.replace(r"\.md$/i", r"\.(?:md|markdown)$/i"), encoding="utf-8")

for name, var in (("apps/desktop/src-tauri/src/spaces/associations.rs", "ext"),
                  ("crates/slate-core/src/lib.rs", "extension")):
    file = root / name
    text = file.read_text(encoding="utf-8")
    old = f'{var}.eq_ignore_ascii_case("md")'
    if old not in text:
        sys.exit(f"Recheck Markdown handling in {name}.")
    file.write_text(text.replace(old, f'{old} || {var}.eq_ignore_ascii_case("markdown")'), encoding="utf-8")
