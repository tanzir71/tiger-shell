"""One private picture review at a time. Only a new notice action can start a transfer."""
import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from PIL import Image

from .. import redaction
from ..controls import ControlError
from ..portal import require_unlocked
from . import capture, phone, phonefiles

_host = None
_current = None
_ready = {}
_lock = asyncio.Lock()
_ERRORS = (OSError, ValueError, SyntaxError, Image.DecompressionBombError, OverflowError)


@dataclass
class Review:
    files: list
    pending: list
    recipient: str
    credentials: tuple
    remote: bool
    id: str = ""
    preview: dict = field(default_factory=dict)
    result: tuple | None = None
    task: asyncio.Task | None = None
    timer: asyncio.TimerHandle | None = None


def bind(host):
    global _host
    _host = host


def state():
    return {}


def _end(key):
    global _current
    if _current and _current.id == key:
        if _current.task:
            _current.task.cancel()
        if _current.timer:
            _current.timer.cancel()
        _current = None
        _host.Changed("cover")


async def _scan(key, path, stamp):
    try:
        result = await asyncio.to_thread(redaction.scan, path, stamp)
    except _ERRORS + (ControlError,):
        result = None
    if _current and _current.id == key:
        info = _current.preview
        _current.result = result or ([], [redaction.rectangle(0, 0, info["width"], info["height"])])
        _host.Changed("cover")


async def _show(review):
    global _current
    index = review.pending[0]
    path, stamp = review.files[index]
    preview = await asyncio.to_thread(redaction.read, path, stamp)
    await require_unlocked(_host.bus)
    if review.timer:
        if review is not _current:
            raise ControlError("This review has expired.")
        review.timer.cancel()
    review.preview = preview
    review.id = uuid4().hex
    review.result = None
    review.timer = asyncio.get_running_loop().call_later(600, _end, review.id)
    _current = review
    review.task = asyncio.create_task(_scan(review.id, path, stamp))


def _check(files):
    entries = []
    pictures = []
    for i, value in enumerate(files):
        path = Path(value)
        entries.append((path, redaction.identity(path)))
        if redaction.picture(path):
            pictures.append(i)
    return entries, pictures


async def begin(files, recipient="", *, remote=False):
    """Return False for an ordinary file transfer. A batch stays together until the final choice."""
    try:
        entries, pictures = await asyncio.to_thread(_check, files)
        if not pictures:
            return False
        async with _lock:
            if _current:
                _host.ShowWindow("cover:" + _current.id)
                raise ControlError("Finish the open picture first, then choose the new files again.")
            credentials = await phonefiles._identity(recipient) if recipient else ()
            await _show(Review(entries, pictures, recipient, credentials, remote))
            _host.ShowWindow("cover:" + _current.id)
            return True
    except _ERRORS as error:
        raise ControlError("Could not open this picture. Choose a still PNG or JPEG.") from error


async def _finish(review, boxes):
    index = review.pending[0]
    path, stamp = review.files[index]
    if boxes is not None:
        path = await asyncio.to_thread(redaction.save, path, stamp, boxes, capture.folder(False))
        stamp = redaction.identity(path)
        capture._arrived(path)
    elif not review.recipient or redaction.identity(path) != stamp:
        raise ControlError("Choose a picture to cover.")
    await require_unlocked(_host.bus)
    if review is not _current:
        raise ControlError("This review has expired.")
    review.files[index] = (path, stamp)
    review.pending.pop(0)
    if review.pending:
        try:
            await _show(review)
        except Exception:
            _end(review.id)
            raise
        return {"ok": True, "next": review.id}
    _end(review.id)
    actions = []
    if phone.phone_link.enabled() and "phone" in _host.areas.modules:
        actions.append(("send", "Send to phone"))
    if len(review.files) > 1:
        title = f"{len(review.files)} files reviewed"
        detail = "Send the whole selection, including any originals you chose."
    elif boxes is None:
        title = "Send the original picture?"
        detail = "It includes all private details and file information."
    else:
        title = "A covered copy is ready"
        detail = ("1 place is" if len(boxes) == 1 else f"{len(boxes)} places are") + " gone from it, and its details too."
    actions.append(("open", "Open"))
    if boxes is not None:
        actions.append(("keep", "Keep in notes"))
    token = await capture._result(path, "reviewed", stamp, title, detail, actions,
                                  icon="tiger-shield-check" if boxes else "tiger-warning")
    if actions[0][0] == "send":
        while len(_ready) >= 128:
            _ready.pop(next(iter(_ready)))
        _ready[token] = review.files, review.recipient, review.credentials, review.remote
        asyncio.get_running_loop().call_later(300, _ready.pop, token, None)
    return {"ok": True}


async def send(token):
    record = _ready.pop(token, None)
    if not record:
        raise ControlError("Choose the picture again before sending.")
    files, recipient, credentials, remote = record
    if any(redaction.identity(path) != stamp for path, stamp in files):
        raise ControlError("A reviewed file changed. Choose the files again.")
    if recipient and credentials != await phonefiles._identity(recipient):
        raise ControlError("The phone changed. Choose the picture again.")
    if remote:
        await phone.authorized(recipient, "commands")
    elif recipient and "phonefiles" in _host.areas.modules:
        props = await phone._properties(phone._path(recipient), phone.DEVICE)
        if props.get("isPaired") and not props.get("isReachable"):
            entries = [(path, list(stamp)) for path, stamp in files]
            phonefiles._queue(recipient, "to", entries, credentials, reviewed=True)
            return {"ok": True, "message": "Waiting for the phone."}
    return await phone.send_reviewed(files, recipient)


async def act(action, args):
    async with _lock:
        review = _current
        if not review or review.id != args.get("id"):
            raise ControlError("This review has expired. Choose the picture again.")
        if action == "cancel":
            _end(review.id)
            return {"ok": True}
        await require_unlocked(_host.bus)
        if review is not _current:
            raise ControlError("This review has expired. Choose the picture again.")
        if action == "read":
            boxes, warnings = review.result or ([], [])
            return dict(ok=True, **review.preview, boxes=boxes, warnings=warnings, reading=review.result is None,
                        sharing=bool(review.recipient), remaining=len(review.pending))
        if review.result is None:
            raise ControlError("Wait until the picture has been checked.")
        try:
            if action == "save":
                if not args.get("boxes"):
                    raise ControlError("Cover at least one place.")
                return await _finish(review, args["boxes"])
            if action == "original" and review.recipient:
                return await _finish(review, None)
        except _ERRORS as error:
            raise ControlError("Check the picture and the space in Captures.") from error
        raise ControlError("Choose a picture action.")


async def watch():
    try:
        await asyncio.Future()
    finally:
        if _current:
            _end(_current.id)
        _ready.clear()
