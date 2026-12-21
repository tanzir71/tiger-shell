#!/usr/bin/env python3
"""
SPDX-License-Identifier: GPL-3.0-or-later
Copyright (C) 2026 Tiger Shell contributors

Real KDE Connect v8 mutual-TLS peer for unattended Milestone A6 testing.
Supports both Tiger Shell Kali desk mode (--mode tiger) and plain KDE Connect desktop mode (--mode plain).
"""

import argparse
import datetime
import hashlib
import http.server
import json
import os
import socket
import ssl
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID


TIGER_INCOMING_CAPS = [
    "kdeconnect.mousepad.request",
    "kdeconnect.clipboard",
    "kdeconnect.clipboard.connect",
    "kdeconnect.share.request",
    "kdeconnect.share.request.update",
    "kdeconnect.notification.action",
    "kdeconnect.notification.request",
    "kdeconnect.battery",
    "kdeconnect.runcommand.request",
    "kdeconnect.ping",
]

TIGER_OUTGOING_CAPS = [
    "kdeconnect.mousepad.keyboardstate",
    "kdeconnect.clipboard",
    "kdeconnect.clipboard.connect",
    "kdeconnect.share.request",
    "kdeconnect.share.request.update",
    "kdeconnect.notification",
    "kdeconnect.battery",
    "kdeconnect.findmyphone.request",
    "kdeconnect.runcommand",
    "kdeconnect.ping",
]


def generate_self_signed_identity(device_id: str, out_dir: Path):
    key_path = out_dir / f"{device_id}.key.pem"
    cert_path = out_dir / f"{device_id}.cert.pem"
    if key_path.exists() and cert_path.exists():
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        return key_path, cert_path, cert

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, device_id),
        x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Tiger Shell Test"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Tiger Shell"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=365))
        .not_valid_after(now + datetime.timedelta(days=3650))
        .sign(key, hashes.SHA512())
    )
    key_path.write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return key_path, cert_path, cert


def compute_verification_code(cert_a_der: bytes, cert_b_der: bytes, timestamp_sec: int) -> str:
    """Exact KDE Connect v8 PairingHandler verification key algorithm (PROTOCOL.md)."""
    pub_a = x509.load_der_x509_certificate(cert_a_der).public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    pub_b = x509.load_der_x509_certificate(cert_b_der).public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    first, second = (pub_a, pub_b) if pub_a >= pub_b else (pub_b, pub_a)
    h = hashlib.sha256()
    h.update(first)
    h.update(second)
    h.update(str(timestamp_sec).encode("utf-8"))
    return h.hexdigest()[:8].upper()


def read_line(sock: socket.socket) -> str:
    buf = bytearray()
    while True:
        chunk = sock.recv(1)
        if not chunk:
            raise EOFError("Socket closed")
        buf.extend(chunk)
        if chunk == b"\n":
            return buf.decode("utf-8")


class DeskPeer:
    def __init__(
        self,
        device_id: str,
        device_name: str,
        mode: str,
        phone_host: str,
        phone_port: int,
        payload_listen_port: int,
        state_dir: Path,
        auto_accept_pair: bool = True,
    ):
        self.device_id = device_id
        self.device_name = device_name
        self.mode = mode  # "tiger" or "plain"
        self.phone_host = phone_host
        self.phone_port = phone_port
        self.payload_listen_port = payload_listen_port
        self.state_dir = state_dir
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.auto_accept_pair = auto_accept_pair

        self.key_path, self.cert_path, self.cert = generate_self_signed_identity(device_id, state_dir)
        self.cert_der = self.cert.public_bytes(serialization.Encoding.DER)

        self.lock = threading.RLock()
        self.ssl_sock: ssl.SSLSocket | None = None
        self.peer_cert_der: bytes | None = None
        self.peer_device_id: str | None = None
        self.peer_name: str | None = None
        self.paired: bool = False
        self.pair_requested_by_us: bool = False
        self.pair_timestamp: int | None = None
        self.verification_code: str | None = None

        self.packets: list[dict] = []
        self.received_files: list[dict] = []
        self.received_receipts: list[dict] = []
        self.received_arrived: list[dict] = []
        self.received_wants: list[dict] = []
        self.received_voice: list[dict] = []
        self.udp_identities: list[dict] = []

        self.drop_incoming_after_bytes: int | None = None
        self._stop_udp = False
        self._start_udp_listener()

    def _start_udp_listener(self):
        def run():
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("0.0.0.0", 1716))
            except OSError:
                sock.close()
                return
            sock.settimeout(1.0)
            while not self._stop_udp:
                try:
                    data, addr = sock.recvfrom(65536)
                    pkt = json.loads(data.decode("utf-8"))
                    with self.lock:
                        self.udp_identities.append({
                            "at_ms": int(time.time() * 1000),
                            "from": f"{addr[0]}:{addr[1]}",
                            "packet": pkt,
                        })
                except socket.timeout:
                    continue
                except Exception:
                    continue
            sock.close()

        threading.Thread(target=run, daemon=True).start()

    def _build_server_ssl_context(self) -> ssl.SSLContext:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=str(self.cert_path), keyfile=str(self.key_path))
        ctx.verify_mode = ssl.CERT_NONE
        # Request client certificate without CA verification (KDE Connect self-signed TOFU model)
        ctx.verify_mode = ssl.CERT_OPTIONAL
        # Bypass CA chain check by setting verify_flags / custom or CERT_NONE?
        # Python ssl CERT_OPTIONAL verifies against CAs if client sends a cert!
        # So we load peer cert if already known, OR for initial untrusted handshake we accept self-signed.
        return ctx

    def _build_tls_context(self, server_side: bool, peer_cert_path: Path | None = None) -> ssl.SSLContext:
        proto = ssl.PROTOCOL_TLS_SERVER if server_side else ssl.PROTOCOL_TLS_CLIENT
        ctx = ssl.SSLContext(proto)
        ctx.load_cert_chain(certfile=str(self.cert_path), keyfile=str(self.key_path))
        ctx.check_hostname = False
        if peer_cert_path and peer_cert_path.exists():
            ctx.load_verify_locations(cafile=str(peer_cert_path))
            ctx.verify_mode = ssl.CERT_REQUIRED if not server_side else ssl.CERT_OPTIONAL
        else:
            ctx.verify_mode = ssl.CERT_NONE
        return ctx

    def identity_packet(self) -> dict:
        return {
            "id": int(time.time() * 1000),
            "type": "kdeconnect.identity",
            "body": {
                "deviceId": self.device_id,
                "deviceName": self.device_name,
                "deviceType": "desktop",
                "protocolVersion": 8,
                "incomingCapabilities": TIGER_INCOMING_CAPS,
                "outgoingCapabilities": TIGER_OUTGOING_CAPS,
            },
        }

    def connect(self) -> dict:
        self.disconnect()
        raw = socket.create_connection((self.phone_host, self.phone_port), timeout=10)
        raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

        # Send plain JSON identity line first (we opened TCP, so per PROTOCOL.md we are TLS server)
        line = (json.dumps(self.identity_packet()) + "\n").encode("utf-8")
        raw.sendall(line)

        # Wrap as TLS server (Android accepted TCP -> Android is TLS client)
        peer_cert_file = self.state_dir / "peer.cert.pem"
        ctx = self._build_tls_context(server_side=True, peer_cert_path=peer_cert_file if peer_cert_file.exists() else None)
        ssl_sock = ctx.wrap_socket(raw, server_side=True)
        peer_der = ssl_sock.getpeercert(binary_form=True)

        # v8 encrypted identity exchange
        ssl_sock.sendall((json.dumps(self.identity_packet()) + "\n").encode("utf-8"))
        enc_line = read_line(ssl_sock)
        enc_id = json.loads(enc_line)
        # Keep the live link blocking (do not inherit the 10s connect timeout in _reader_loop)
        ssl_sock.settimeout(None)

        body = enc_id.get("body", {})
        with self.lock:
            self.ssl_sock = ssl_sock
            self.peer_device_id = body.get("deviceId")
            self.peer_name = body.get("deviceName")
            if peer_der:
                self.peer_cert_der = peer_der
                peer_cert = x509.load_der_x509_certificate(peer_der)
                peer_cert_file.write_bytes(peer_cert.public_bytes(serialization.Encoding.PEM))

        threading.Thread(target=self._reader_loop, args=(ssl_sock,), daemon=True).start()
        return {
            "connected": True,
            "peer_device_id": self.peer_device_id,
            "peer_name": self.peer_name,
            "protocol_version": body.get("protocolVersion"),
        }

    def disconnect(self):
        with self.lock:
            sock = self.ssl_sock
            self.ssl_sock = None
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                sock.close()
            except Exception:
                pass

    def send_packet(self, pkt: dict):
        pkt.setdefault("id", int(time.time() * 1000))
        data = (json.dumps(pkt, ensure_ascii=False) + "\n").encode("utf-8")
        with self.lock:
            sock = self.ssl_sock
            if not sock:
                raise RuntimeError("Not connected")
            sock.sendall(data)

    def request_pair(self) -> dict:
        ts = int(time.time())
        with self.lock:
            self.pair_requested_by_us = True
            self.pair_timestamp = ts
            if self.peer_cert_der:
                self.verification_code = compute_verification_code(self.cert_der, self.peer_cert_der, ts)
        self.send_packet({
            "type": "kdeconnect.pair",
            "body": {"pair": True, "timestamp": ts},
        })
        return {"timestamp": ts, "verification_code": self.verification_code}

    def accept_pair(self):
        with self.lock:
            self.paired = True
            self.pair_requested_by_us = False
        self.send_packet({
            "type": "kdeconnect.pair",
            "body": {"pair": True},
        })
        if self.mode == "tiger":
            self._send_initial_tiger_state()

    def _send_initial_tiger_state(self):
        commands = {
            "cmd-lock": {"name": "Lock desk", "command": "loginctl lock-session"},
            "cmd-arrange": {"name": "Arrange windows", "command": "tiger-arrange"},
            "cmd-theme": {"name": "Switch theme", "command": "desk theme next"},
        }
        try:
            self.send_packet({
                "type": "kdeconnect.runcommand",
                "body": {"commandList": json.dumps(commands)},
            })
            self.send_packet({
                "type": "kdeconnect.battery",
                "body": {"currentCharge": 87, "isCharging": True, "thresholdEvent": 0},
            })
        except Exception:
            pass

    def _reader_loop(self, sock: ssl.SSLSocket):
        try:
            while True:
                line = read_line(sock)
                if not line.strip():
                    continue
                pkt = json.loads(line)
                pkt["_received_ms"] = int(time.time() * 1000)
                with self.lock:
                    self.packets.append(pkt)
                self._handle_packet(pkt)
        except Exception:
            pass
        finally:
            with self.lock:
                if self.ssl_sock is sock:
                    self.ssl_sock = None
            try:
                sock.close()
            except Exception:
                pass

    def _handle_packet(self, pkt: dict):
        ptype = pkt.get("type", "")
        body = pkt.get("body", {})

        if ptype == "kdeconnect.pair":
            wants_pair = bool(body.get("pair"))
            if wants_pair:
                ts = body.get("timestamp")
                with self.lock:
                    we_initiated = self.pair_requested_by_us
                    if ts is not None:
                        self.pair_timestamp = int(ts)
                        if self.peer_cert_der:
                            self.verification_code = compute_verification_code(
                                self.cert_der, self.peer_cert_der, int(ts)
                            )
                if we_initiated:
                    # Phone accepted our pairing request; do NOT echo a second pair=true packet!
                    with self.lock:
                        self.paired = True
                        self.pair_requested_by_us = False
                    if self.mode == "tiger":
                        self._send_initial_tiger_state()
                elif self.auto_accept_pair:
                    self.accept_pair()
            else:
                with self.lock:
                    self.paired = False
                    self.pair_requested_by_us = False
                    self.pair_timestamp = None
                    self.verification_code = None

        elif ptype == "kdeconnect.runcommand.request":
            if body.get("requestCommandList"):
                self._send_initial_tiger_state()

        elif ptype == "kdeconnect.share.request" and "payloadTransferInfo" in pkt:
            port = int(pkt["payloadTransferInfo"]["port"])
            size = int(pkt.get("payloadSize", -1))
            filename = body.get("filename", "unnamed")
            threading.Thread(
                target=self._receive_payload,
                args=(filename, size, port),
                daemon=True,
            ).start()

    def _receive_payload(self, filename: str, expected_size: int, port: int):
        h = hashlib.sha256()
        total = 0
        raw_bytes = bytearray()
        keep_bytes = filename.startswith("tiger-") and expected_size <= 65536
        drop_at = self.drop_incoming_after_bytes

        try:
            raw = socket.create_connection((self.phone_host, port), timeout=10)
            ctx = self._build_tls_context(server_side=False)
            with ctx.wrap_socket(raw, server_hostname=self.peer_device_id or "phone") as s:
                while True:
                    chunk = s.recv(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    h.update(chunk)
                    if keep_bytes:
                        raw_bytes.extend(chunk)
                    if drop_at is not None and total >= drop_at:
                        # Simulate abrupt Wi-Fi loss mid-upload
                        s.close()
                        return
        except Exception as e:
            with self.lock:
                self.received_files.append({
                    "filename": filename,
                    "expected_size": expected_size,
                    "received_size": total,
                    "error": str(e),
                })
            return

        sha = h.hexdigest()
        if filename.startswith("tiger-receipt-"):
            msg = json.loads(raw_bytes.decode("utf-8"))
            with self.lock:
                self.received_receipts.append(msg)
            return
        if filename.startswith("tiger-arrived-"):
            msg = json.loads(raw_bytes.decode("utf-8"))
            with self.lock:
                self.received_arrived.append(msg)
            return
        if filename.startswith("tiger-want-"):
            msg = json.loads(raw_bytes.decode("utf-8"))
            with self.lock:
                self.received_wants.append(msg)
            return
        if filename.startswith("tiger-voice-"):
            with self.lock:
                self.received_voice.append({
                    "filename": filename,
                    "size": total,
                    "sha256": sha,
                    "starts_oggs": raw_bytes[:4] == b"OggS",
                })
            return

        with self.lock:
            self.received_files.append({
                "filename": filename,
                "expected_size": expected_size,
                "received_size": total,
                "sha256": sha,
            })

        # In Tiger Shell mode, send tiger-receipt-<ms>.json after every complete received file
        if self.mode == "tiger" and (expected_size <= 0 or total == expected_size):
            receipt = {
                "v": 1,
                "name": filename,
                "size": total,
                "sha256": sha,
                "kept": True,
            }
            receipt_bytes = json.dumps(receipt).encode("utf-8")
            receipt_name = f"tiger-receipt-{int(time.time() * 1000)}.json"
            self.send_file_bytes(receipt_name, receipt_bytes)

    def send_file_bytes(
        self,
        filename: str,
        data: bytes | None = None,
        size_bytes: int | None = None,
        drop_after_bytes: int | None = None,
    ) -> dict:
        if data is not None:
            total_size = len(data)
        else:
            total_size = int(size_bytes or 0)

        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", self.payload_listen_port))
        srv.listen(1)
        srv.settimeout(15)

        result = {"filename": filename, "size": total_size, "sent": 0, "sha256": "", "dropped": False, "error": None}
        done_evt = threading.Event()

        def serve():
            h = hashlib.sha256()
            try:
                client, _ = srv.accept()
                client.settimeout(None)
                ctx = self._build_tls_context(server_side=True)
                with ctx.wrap_socket(client, server_side=True) as s:
                    if data is not None:
                        offset = 0
                        while offset < len(data):
                            chunk = data[offset : offset + 65536]
                            if drop_after_bytes is not None and result["sent"] + len(chunk) > drop_after_bytes:
                                take = max(0, drop_after_bytes - result["sent"])
                                if take > 0:
                                    s.sendall(chunk[:take])
                                    h.update(chunk[:take])
                                    result["sent"] += take
                                result["dropped"] = True
                                return
                            s.sendall(chunk)
                            h.update(chunk)
                            result["sent"] += len(chunk)
                            offset += len(chunk)
                    else:
                        block = bytes([(i * 29 + 7) & 0xFF for i in range(65536)])
                        remaining = total_size
                        while remaining > 0:
                            chunk = block[: min(len(block), remaining)]
                            if drop_after_bytes is not None and result["sent"] + len(chunk) > drop_after_bytes:
                                take = max(0, drop_after_bytes - result["sent"])
                                if take > 0:
                                    s.sendall(chunk[:take])
                                    h.update(chunk[:take])
                                    result["sent"] += take
                                result["dropped"] = True
                                return
                            s.sendall(chunk)
                            h.update(chunk)
                            result["sent"] += len(chunk)
                            remaining -= len(chunk)
                result["sha256"] = h.hexdigest()
            except Exception as e:
                result["error"] = str(e)
            finally:
                srv.close()
                done_evt.set()

        threading.Thread(target=serve, daemon=True).start()

        pkt = {
            "id": int(time.time() * 1000),
            "type": "kdeconnect.share.request",
            "body": {
                "filename": filename,
                "numberOfFiles": 1,
                "totalPayloadSize": total_size,
            },
            "payloadSize": total_size,
            "payloadTransferInfo": {"port": self.payload_listen_port},
        }
        self.send_packet(pkt)
        done_evt.wait(timeout=60)
        return result


def make_control_handler(peer: DeskPeer):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _json(self, code: int, payload: dict):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/status":
                with peer.lock:
                    self._json(200, {
                        "device_id": peer.device_id,
                        "device_name": peer.device_name,
                        "mode": peer.mode,
                        "connected": peer.ssl_sock is not None,
                        "paired": peer.paired,
                        "peer_device_id": peer.peer_device_id,
                        "peer_name": peer.peer_name,
                        "verification_code": peer.verification_code,
                        "packet_count": len(peer.packets),
                        "received_files": list(peer.received_files),
                        "received_receipts": list(peer.received_receipts),
                        "received_arrived": list(peer.received_arrived),
                        "received_wants": list(peer.received_wants),
                        "received_voice": list(peer.received_voice),
                        "udp_identities_count": len(peer.udp_identities),
                    })
            elif parsed.path == "/packets":
                with peer.lock:
                    self._json(200, {"packets": list(peer.packets)})
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self):
            parsed = urllib.parse.urlparse(self.path)
            body = self._read_body()
            try:
                if parsed.path == "/connect":
                    self._json(200, peer.connect())
                elif parsed.path == "/disconnect":
                    peer.disconnect()
                    self._json(200, {"disconnected": True})
                elif parsed.path == "/clear":
                    with peer.lock:
                        peer.packets.clear()
                        peer.received_files.clear()
                        peer.received_receipts.clear()
                        peer.received_arrived.clear()
                        peer.received_wants.clear()
                        peer.received_voice.clear()
                    self._json(200, {"cleared": True})
                elif parsed.path == "/pair/request":
                    self._json(200, peer.request_pair())
                elif parsed.path == "/pair/accept":
                    peer.accept_pair()
                    self._json(200, {"paired": True})
                elif parsed.path == "/config":
                    if "drop_incoming_after_bytes" in body:
                        peer.drop_incoming_after_bytes = body["drop_incoming_after_bytes"]
                    if "auto_accept_pair" in body:
                        peer.auto_accept_pair = bool(body["auto_accept_pair"])
                    self._json(200, {"ok": True})
                elif parsed.path == "/send/packet":
                    peer.send_packet(body)
                    self._json(200, {"sent": True})
                elif parsed.path == "/send/file":
                    filename = body.get("filename", "sample.bin")
                    text = body.get("text")
                    data = text.encode("utf-8") if text is not None else None
                    res = peer.send_file_bytes(
                        filename=filename,
                        data=data,
                        size_bytes=body.get("size_bytes"),
                        drop_after_bytes=body.get("drop_after_bytes"),
                    )
                    self._json(200, res)
                else:
                    self._json(404, {"error": "not found"})
            except Exception as e:
                self._json(500, {"error": str(e)})

    return Handler


def main():
    p = argparse.ArgumentParser(description="KDE Connect v8 TLS test peer for Tiger Shell A6")
    p.add_argument("--device-id", default="tiger_a6_test_desk_0123456789abcdef")
    p.add_argument("--device-name", default="Kali Test Desk")
    p.add_argument("--mode", choices=["tiger", "plain"], default="tiger")
    p.add_argument("--phone-host", default="127.0.0.1")
    p.add_argument("--phone-port", type=int, default=1716)
    p.add_argument("--payload-port", type=int, default=1750)
    p.add_argument("--control-port", type=int, default=18900)
    p.add_argument("--state-dir", default="")
    args = p.parse_args()

    state_dir = Path(args.state_dir) if args.state_dir else Path(tempfile.mkdtemp(prefix="tiger-peer-"))
    peer = DeskPeer(
        device_id=args.device_id,
        device_name=args.device_name,
        mode=args.mode,
        phone_host=args.phone_host,
        phone_port=args.phone_port,
        payload_listen_port=args.payload_port,
        state_dir=state_dir,
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.control_port), make_control_handler(peer))
    print(f"desk_peer listening on http://127.0.0.1:{args.control_port} (mode={args.mode}, id={args.device_id})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        peer._stop_udp = True
        peer.disconnect()


if __name__ == "__main__":
    main()
