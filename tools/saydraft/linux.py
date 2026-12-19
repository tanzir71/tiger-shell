"""Linux entry point for SayDraft. The desk owns keys, capture and paste."""
import argparse
import asyncio
import ctypes
import io
import json
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import sys
import wave

BUS = "io.github.tanzir71.TigerShell"
OBJECT = "/io/github/tanzir71/TigerShell"
MODELS = Path("/usr/share/saydraft/models")
RATE = 16_000
LIMIT = 120 * RATE * 2 + 4096
PHONE_LIMIT = 16 * 1024 * 1024


def sentences(samples):
    """Treat a pause as a new language decision, keeping short breaths intact."""
    from saydraft.audio.vad import SilenceTrimConfig, SpeechFrameDetector

    detector = SpeechFrameDetector(SilenceTrimConfig())
    start = end = None
    step = 480
    for pos in range(0, len(samples) - step + 1, step):
        if detector(samples[pos:pos + step]):
            if start is None:
                start = max(0, pos - 4 * step)
            end = pos + step
        if start is not None and (pos - end >= 22 * step or pos - start >= 27 * RATE):
            if end - start >= 10 * step:
                yield samples[start:min(end + 4 * step, pos + step)]
            start = end = None
    if start is not None and end - start >= 10 * step:
        yield samples[start:end + 4 * step]


def load():
    from saydraft.asr.whisper_ct2 import WhisperCT2Engine, WhisperEngineConfig
    from saydraft.stt.whisper_engine import _import_whisper_model

    for size in ("large", "medium", "small"):
        folder = MODELS / size
        if all((folder / f).is_file() for f in ("model.bin", "config.json", "tokenizer.json", "vocabulary.txt")):
            break
    else:
        raise FileNotFoundError("Install saydraft-model-small.")
    model = _import_whisper_model(suppress_ipv6_probe=True)
    engine = WhisperCT2Engine(WhisperEngineConfig(model_size=str(folder), local_files_only=True,
                                                   silence_trim=False), model_factory=model)
    engine.prepare()
    return engine


def phone_pcm(payload):
    """Decode only mono Opus inside the offline worker. Count decoded samples, not tags."""
    import av

    pcm = bytearray()
    convert = av.AudioResampler(format="s16", layout="mono", rate=RATE)

    def append(frame):
        for block in convert.resample(frame):
            if len(pcm) + block.samples * 2 > 300 * RATE * 2:
                raise ValueError("Recording too long.")
            pcm.extend(block.to_ndarray().tobytes())

    with av.open(io.BytesIO(payload), mode="r", format="ogg") as media:
        if len(media.streams) != 1 or len(media.streams.audio) != 1:
            raise ValueError("Expected one voice recording.")
        stream = media.streams.audio[0]
        if stream.codec_context.name not in ("opus", "libopus") or stream.codec_context.channels != 1:
            raise ValueError("Expected mono Opus.")
        for frame in media.decode(audio=0):
            if frame.layout.nb_channels != 1:
                raise ValueError("Expected mono Opus.")
            append(frame)
        append(None)
    if not pcm:
        raise ValueError("Empty recording.")
    return pcm


def recording(payload):
    if payload.startswith(b"OggS"):
        return phone_pcm(payload)
    if len(payload) > LIMIT:
        raise ValueError("Recording too long.")
    with wave.open(io.BytesIO(payload), "rb") as source:
        if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, RATE):
            raise ValueError("Use a mono 16 kHz WAV file.")
        frames = source.readframes(RATE * 120 + 1)
    if len(frames) > RATE * 120 * 2:
        raise ValueError("Recording too long.")
    return frames


def recognize(engine, frames):
    import numpy as np

    samples = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    parts = []
    for segment in sentences(samples):
        _, _, probabilities = engine._load_model().detect_language(audio=segment)
        scores = dict(probabilities)
        engine.set_language(max(("en", "bn"), key=lambda lang: scores.get(lang, 0.0)))
        words = engine.transcribe(segment)
        if words:
            parts.append(words)
    return " ".join(parts)


def serve(private):
    # Refuse a regular file or a client socket, even on direct invocation.
    listener = socket.socket(fileno=0)
    if listener.family != socket.AF_UNIX or not listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN):
        return 4
    if not private:
        # Some user managers silently ignore IPAddressDeny. Require the unit's
        # socket filter too, or return to the wrapper for a private namespace.
        for family in (socket.AF_INET, socket.AF_INET6):
            try:
                with socket.socket(family):
                    return 4
            except OSError:
                pass
        parent = os.getppid()
        if ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0) or os.getppid() != parent:
            return 4
    from saydraft.privacy.netguard import NetworkGuard
    from saydraft.privacy.telemetry import configure_process_privacy

    NetworkGuard.install()
    configure_process_privacy()
    listener.settimeout(120)
    engine = None
    while True:
        try:
            stream, _ = listener.accept()
        except TimeoutError:
            return 0
        with stream:
            stream.settimeout(10)
            try:
                _, uid, _ = struct.unpack("3i", stream.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                if uid != os.getuid():
                    continue
                with stream.makefile("rb") as data:
                    payload = data.read(PHONE_LIMIT + 1)
                if not payload or len(payload) > PHONE_LIMIT:
                    raise ValueError
                audio = recording(payload)
                engine = engine or load()
                result = {"text": recognize(engine, audio)}
            except FileNotFoundError:
                result = {"error": "Install the local SayDraft model first."}
            except (EOFError, ValueError, wave.Error):
                result = {"error": "Use a mono 16 kHz WAV up to two minutes or phone audio up to five minutes."}
            except Exception:
                result = {"error": "SayDraft could not read this recording. Check the speech packages."}
            finally:
                payload = audio = None
            try:
                stream.sendall(json.dumps(result, ensure_ascii=False).encode())
            except OSError:
                pass
            finally:
                result = None


def transcribe(file, phone=False):
    limit = PHONE_LIMIT if phone else LIMIT
    if str(file) == "-":
        audio = sys.stdin.buffer.read(limit + 1)
    else:
        with file.open("rb") as source:
            audio = source.read(limit + 1)
    if not audio or len(audio) > limit or phone != audio.startswith(b"OggS"):
        raise ValueError("Check the recording format and length.")
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    if not os.path.isabs(runtime):
        raise RuntimeError("Sign in to Plasma first.")
    subprocess.run(["/usr/bin/systemctl", "--user", "start", "saydraft.socket"], check=True, timeout=10)
    with socket.socket(socket.AF_UNIX) as stream:
        stream.settimeout(300 if phone else 120)
        stream.connect(str(Path(runtime) / "saydraft.sock"))
        stream.sendall(audio)
        stream.shutdown(socket.SHUT_WR)
        with stream.makefile("rb") as reply:
            response = json.loads(reply.read(131072))
    if "error" in response:
        raise RuntimeError(response["error"])
    return response["text"]


async def type_recording(file):
    from dbus_fast import Message, MessageType
    from dbus_fast.aio import MessageBus

    bus = await MessageBus().connect()

    async def desk(member, signature, body):
        request = Message(destination=BUS, path=OBJECT, interface=BUS + ".Desk",
                          member=member, signature=signature, body=body)
        reply = await asyncio.wait_for(bus.call(request), 75)
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError("The desk could not paste. Check the active window and keyboard permission.")
        return json.loads(reply.body[0])

    try:
        target = await desk("State", "s", ["front"])
        if not target.get("pid") or not target.get("resourceClass"):
            raise RuntimeError("Focus a window before typing.")
        words = await asyncio.to_thread(transcribe, file)
        if not words:
            raise RuntimeError("No speech heard.")
        if target != await desk("State", "s", ["front"]):
            raise RuntimeError("The active window changed. The text was discarded.")
        result = await desk("Type", "sb", [words, False])
        if not result.get("ok"):
            raise RuntimeError("Could not paste into the active window.")
    finally:
        bus.disconnect()


def main(argv):
    if argv in (["--worker"], ["--worker", "--private-network"]):
        return serve(len(argv) == 2)
    parser = argparse.ArgumentParser(prog="saydraft", description="Dictate locally. Meeting capture is unavailable on Linux.")
    parser.add_argument("action", choices=["type", "transcribe"])
    parser.add_argument("--phone", action="store_true", help="Read a short mono Ogg Opus recording from standard input")
    parser.add_argument("file", type=Path, help="16-bit mono 16 kHz WAV, or - for standard input")
    args = parser.parse_args(argv)
    if args.phone and (args.action != "transcribe" or str(args.file) != "-"):
        parser.error("Use saydraft transcribe --phone -")
    try:
        if args.action == "transcribe":
            sys.stdout.buffer.write((transcribe(args.file, args.phone) + "\n").encode())
        else:
            asyncio.run(type_recording(args.file))
        return 0
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        print("Check the recording and the SayDraft user service.", file=sys.stderr)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
    return 1
