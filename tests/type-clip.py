"""Paste a line from Nabbit, as from the clipboard panel. Used by tests/type-qa.sh.

Copies the line, copies the old text back over it, then presses Paste on the line's clip. The words go to the
window that was in front, and the clipboard should hold the old text afterwards.

    python3 -Es tests/type-clip.py LINE OLD
"""
import asyncio
from hashlib import sha1
import json
import subprocess
import sys
import time

sys.path.insert(0, "/src/desk")

from tigershell.cli import Request, encode, invoke  # noqa: E402
from tigershell.controls import ControlError  # noqa: E402


def copy(text):
    # wl-copy leaves a child serving the clipboard; it must not hold the caller's output open.
    subprocess.run(["wl-copy"], input=text.encode("utf-8"), check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    time.sleep(1.5)


async def main(line, old):
    copy(line)
    copy(old)
    key = sha1(line.encode("utf-8"), usedforsecurity=False).hexdigest()
    state = {}
    for _ in range(10):
        state = await invoke(Request("State", ("clips",), 4))
        if any(clip["id"] == key for clip in state.get("clips", [])):
            break
        await asyncio.sleep(.5)
    else:
        sys.exit("Nabbit did not list the clip: " + json.dumps(state, ensure_ascii=False)[:240])
    answer = await invoke(Request("Act", ("clips", "paste", encode({"id": key, "target": state["target"]})), 4))
    print(answer.get("message", answer) if isinstance(answer, dict) else answer)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        asyncio.run(main(sys.argv[1], sys.argv[2]))
    except ControlError as error:
        sys.exit(str(error))
