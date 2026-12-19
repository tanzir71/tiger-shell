"""User preferences and private, whole-file writes."""
from collections.abc import Mapping
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import tomllib

from . import paths


def write_private(path: Path, content: str | bytes) -> None:
    """Create a private sibling, flush it, then atomically replace the destination."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    data = content.encode("utf-8") if isinstance(content, str) else content
    temp = NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False)
    try:
        with temp:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def read() -> dict:
    try:
        with paths.SETTINGS.open("rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        return {}
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"Check settings.toml: {error}") from error


def write(settings: Mapping) -> None:
    try:
        import tomlkit
    except ImportError as error:
        raise OSError("Saving settings needs the Kali package python3-tomlkit.") from error
    text = tomlkit.dumps(dict(settings))
    tomllib.loads(text)
    write_private(paths.SETTINGS, text)
