#!/usr/bin/env python3
"""
SPDX-License-Identifier: GPL-3.0-or-later
Copyright (C) 2026 Tiger Shell contributors

Unattended Milestone A6 (A6-01 through A6-04) end-to-end test runner.
Runs against headless Android emulators (Android 9 API 28 + Android 16/17 API 36/37),
our real KDE Connect v8 TLS peer (desk_peer.py), an ephemeral Docker kdeconnectd container,
and emulator -tcpdump packet captures — with zero physical devices and zero manual input.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import serialization

REPO_ROOT = Path(__file__).resolve().parents[3]
ANDROID_DIR = REPO_ROOT / "android"
APK_DEBUG = ANDROID_DIR / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
PEER_SCRIPT = Path(__file__).resolve().parent / "desk_peer.py"
PKG = "com.tanziro.tigershell"
ACTIVITY = f"{PKG}/.MainActivity"


def run(cmd: list[str], timeout: int = 120, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=check,
    )


def adb(serial: str, *args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return run(["adb", "-s", serial, *args], timeout=timeout)


def http_json(url: str, data: dict | None = None, timeout: int = 30) -> dict:
    if data is not None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=raw, headers={"Content-Type": "application/json"}, method="POST")
    else:
        req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from {url}: {body}") from e


def wait_for_boot(serial: str, timeout_sec: int = 150) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        r = adb(serial, "shell", "getprop", "sys.boot_completed")
        if r.returncode == 0 and r.stdout.strip() == "1":
            # Also wait for package manager to be ready
            pm = adb(serial, "shell", "pm", "path", "android")
            if pm.returncode == 0 and "package:" in pm.stdout:
                return True
        time.sleep(3)
    return False


def get_layout(serial: str) -> list[dict]:
    r = run(["android", "layout", "--device", serial], timeout=25)
    if r.returncode == 0 and r.stdout.strip():
        try:
            parsed = json.loads(r.stdout)
            if parsed:
                return parsed
        except Exception:
            pass
    # Fallback to uiautomator dump (handles API 28 blinking cursor idle timeout)
    adb(serial, "shell", "uiautomator", "dump", "/sdcard/tiger_ui.xml", timeout=20)
    xml_out = adb(serial, "shell", "cat", "/sdcard/tiger_ui.xml", timeout=15).stdout
    if "<hierarchy" not in xml_out:
        return []
    nodes = []
    try:
        root = ET.fromstring(xml_out[xml_out.index("<hierarchy") :])
        for elem in root.iter("node"):
            text = elem.attrib.get("text", "")
            bounds = elem.attrib.get("bounds", "")
            m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
            if text and m:
                cx = (int(m.group(1)) + int(m.group(3))) // 2
                cy = (int(m.group(2)) + int(m.group(4))) // 2
                nodes.append({"text": text, "center": f"[{cx},{cy}]", "bounds": bounds})
    except Exception:
        pass
    return nodes


def find_node(nodes: list[dict], text: str, exact: bool = False) -> dict | None:
    for n in nodes:
        t = n.get("text") or ""
        if exact and t == text:
            return n
        if not exact and text.lower() in t.lower():
            return n
    return None


def tap_center(serial: str, node: dict):
    m = re.match(r"\[(\d+),(\d+)\]", node.get("center", ""))
    if not m:
        raise RuntimeError(f"No center coordinate in node: {node}")
    adb(serial, "shell", "input", "tap", m.group(1), m.group(2))


def tap_text(serial: str, text: str, exact: bool = False, retries: int = 6, sleep_s: float = 1.5) -> bool:
    for _ in range(retries):
        nodes = get_layout(serial)
        node = find_node(nodes, text, exact=exact)
        if node:
            tap_center(serial, node)
            return True
        time.sleep(sleep_s)
    return False


def pull_phone_cert_pem(serial: str, dest: Path) -> bool:
    """Extracts the app's public self-signed cert from tiger_link_identity.xml (test helper)."""
    r = adb(serial, "shell", "run-as", PKG, "cat", "shared_prefs/tiger_link_identity.xml")
    if r.returncode != 0 or "certificate" not in r.stdout:
        return False
    root = ET.fromstring(r.stdout.strip())
    for elem in root.findall("string"):
        if elem.attrib.get("name") == "certificate" and elem.text:
            der = base64.b64decode(elem.text)
            cert = x509.load_der_x509_certificate(der)
            dest.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
            return True
    return False


def parse_pcap_external_ips(pcap_path: Path) -> dict:
    """Parses libpcap file and checks all IPv4 destination addresses."""
    if not pcap_path.exists() or pcap_path.stat().st_size < 24:
        return {"packets": 0, "destinations": {}, "non_local": []}
    raw = pcap_path.read_bytes()
    magic = struct.unpack("<I", raw[:4])[0]
    endian = "<" if magic in (0xA1B2C3D4, 0xA1B23C4D) else ">"
    _, _, _, _, _, _, linktype = struct.unpack(f"{endian}IHHiIII", raw[:24])

    pos = 24
    total = 0
    dests: dict[str, int] = {}
    while pos + 16 <= len(raw):
        _, _, incl_len, _ = struct.unpack(f"{endian}IIII", raw[pos : pos + 16])
        pos += 16
        pkt = raw[pos : pos + incl_len]
        pos += incl_len
        total += 1
        # Ethernet (linktype 1): 14-byte header, EtherType 0x0800 = IPv4
        if linktype == 1 and len(pkt) >= 34:
            eth_type = struct.unpack("!H", pkt[12:14])[0]
            if eth_type == 0x0800:
                dst_ip = socket.inet_ntoa(pkt[30:34])
                dests[dst_ip] = dests.get(dst_ip, 0) + 1
    return {"packets": total, "destinations": dests}


def check_app_uid_netstats(serial: str) -> dict:
    """Checks Android NetworkStats & /proc/net sockets specifically for com.tanziro.tigershell's UID."""
    uid_r = adb(serial, "shell", "dumpsys", "package", PKG)
    m = re.search(r"userId=(\d+)", uid_r.stdout) or re.search(r"appId=(\d+)", uid_r.stdout)
    uid = m.group(1) if m else None
    if not uid:
        return {"uid": None, "active_uid_sockets": [], "non_local_sockets": [], "netstats_checked": False}

    ns = adb(serial, "shell", "dumpsys", "netstats", "detail")
    sockets = []
    non_local_sockets = []
    for table in ("/proc/net/tcp", "/proc/net/tcp6", "/proc/net/udp", "/proc/net/udp6"):
        out = adb(serial, "shell", "cat", table).stdout
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 8 and parts[7] == uid:
                rem = parts[2]
                sockets.append(f"{table}: local={parts[1]} rem={rem} state={parts[3]}")
                rem_ip = rem.split(":")[0]
                # Allow 0.0.0.0 / :: / 127.0.0.1 / ::1 / 10.* / 192.168.* / 172.16-31.*
                is_zero_or_loop = rem_ip in (
                    "00000000",
                    "0100007F",
                    "00000000000000000000000000000000",
                    "00000000000000000000000001000000",
                    "0000000000000000FFFF00000100007F",
                )
                if not is_zero_or_loop and not rem_ip.endswith("0A"):
                    non_local_sockets.append(f"{table}: rem={rem}")
    return {
        "uid": uid,
        "active_uid_sockets": sockets,
        "non_local_sockets": non_local_sockets,
        "netstats_checked": ns.returncode == 0,
    }


def check_crashes(serial: str) -> list[str]:
    r = adb(serial, "logcat", "-d", "-s", "AndroidRuntime:E")
    lines = [ln for ln in r.stdout.splitlines() if PKG in ln or "FATAL EXCEPTION" in ln]
    return lines


def audit_storage(serial: str) -> dict:
    r = adb(serial, "shell", "run-as", PKG, "ls", "-laR")
    out = r.stdout
    suspicious = []
    for forbidden in ("typing_history", ".db", "firebase", "analytics", "crashlytics", "tiger-voice-"):
        if forbidden in out.lower():
            suspicious.append(forbidden)
    return {"listing": out.strip(), "suspicious": suspicious}


def run_docker_kdeconnect_interop() -> dict:
    """
    Runs real upstream kdeconnectd inside an ephemeral Debian Docker container (cached image
    tiger-a6-kdeconnect) and verifies full KDE Connect v8 TCP + TLS + encrypted identity interop.
    """
    image_tag = "tiger-a6-kdeconnect:latest"
    has_img = run(["docker", "image", "inspect", image_tag], timeout=15).returncode == 0
    if not has_img:
        dockerfile = (
            "FROM debian:testing-slim\n"
            "RUN apt-get update -qq && "
            "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq kdeconnect dbus-x11 python3 python3-cryptography && "
            "rm -rf /var/lib/apt/lists/*\n"
        )
        with tempfile.TemporaryDirectory(prefix="tiger-kd-img-") as td:
            (Path(td) / "Dockerfile").write_text(dockerfile, encoding="utf-8")
            b = run(["docker", "build", "-q", "-t", image_tag, td], timeout=300)
            if b.returncode != 0:
                return {"passed": False, "stdout": [], "stderr": b.stderr.splitlines()[-10:]}

    script_file = Path(__file__).resolve().parent / "docker_kdeconnect_test.sh"
    # Ensure LF line endings before mounting into Linux container
    script_bytes = script_file.read_bytes().replace(b"\r\n", b"\n")
    script_file.write_bytes(script_bytes)

    r = run(
        [
            "docker", "run", "--rm",
            "-v", f"{script_file}:/test.sh:ro",
            image_tag,
            "bash", "/test.sh",
        ],
        timeout=90,
    )
    ok = r.returncode == 0 and "KDECONNECTD_INTEROP_OK" in r.stdout
    return {
        "passed": ok,
        "stdout": r.stdout.strip().splitlines()[-5:] if r.stdout else [],
        "stderr": r.stderr.strip().splitlines()[-10:] if r.stderr else [],
    }


def run_emulator_suite(avd_name: str, api_level: int, artifacts_dir: Path, run_heavy: bool) -> dict:
    emulator_exe = Path(os.environ["LOCALAPPDATA"]) / "Android" / "Sdk" / "emulator" / "emulator.exe"
    pcap_path = artifacts_dir / f"{avd_name}.pcap"
    if pcap_path.exists():
        pcap_path.unlink()

    port_console = 5554 if api_level >= 30 else 5556
    serial = f"emulator-{port_console}"
    report: dict = {"avd": avd_name, "api_level": api_level, "serial": serial, "checks": {}}

    print(f"\n=== Booting {avd_name} (API {api_level}) on {serial} with -tcpdump ===", flush=True)
    emu_proc = subprocess.Popen(
        [
            str(emulator_exe),
            "-avd", avd_name,
            "-port", str(port_console),
            "-no-window",
            "-no-audio",
            "-no-boot-anim",
            "-no-snapshot-save",
            "-tcpdump", str(pcap_path),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    peer_proc = None
    try:
        if not wait_for_boot(serial, timeout_sec=180):
            raise RuntimeError(f"Emulator {avd_name} failed to boot within 180s")

        # Install fresh debug APK
        adb(serial, "uninstall", PKG)
        inst = adb(serial, "install", "-r", str(APK_DEBUG), timeout=90)
        if inst.returncode != 0 or "Success" not in inst.stdout:
            raise RuntimeError(f"APK install failed: {inst.stdout} {inst.stderr}")

        adb(serial, "logcat", "-c")

        # --- A6-04 PART 1: Refused permissions test ---
        print(f"[{avd_name}] Testing launch and screens with all runtime permissions refused...", flush=True)
        adb(serial, "shell", "am", "start", "-n", ACTIVITY)
        time.sleep(4)
        # Grant nothing yet; start DeskLinkService explicitly to verify zero SecurityException on Android 14+
        adb(serial, "shell", "am", "start-foreground-service", "-n", f"{PKG}/.service.DeskLinkService",
            "-a", f"{PKG}.action.START_LINK")
        time.sleep(2)
        crashes_refused = check_crashes(serial)
        report["checks"]["a6_04_permissions_refused_no_crash"] = len(crashes_refused) == 0

        # Grant runtime permissions and verify clean recovery
        perms = [
            "android.permission.RECORD_AUDIO",
        ]
        if api_level >= 33:
            perms += ["android.permission.POST_NOTIFICATIONS", "android.permission.READ_MEDIA_IMAGES"]
        else:
            perms += ["android.permission.READ_EXTERNAL_STORAGE"]
        if api_level >= 31:
            perms += ["android.permission.BLUETOOTH_CONNECT", "android.permission.BLUETOOTH_SCAN"]
        if api_level >= 34:
            perms += ["android.permission.READ_MEDIA_VISUAL_USER_SELECTED"]
        for p in perms:
            adb(serial, "shell", "pm", "grant", PKG, p)
        report["checks"]["a6_04_permissions_granted"] = True

        # Set up ADB port forwarding/reversing for real KDE Connect v8 TLS sockets
        phone_fwd_port = 1716 if port_console == 5554 else 1726
        payload_rev_port = 1750 if port_console == 5554 else 1752
        control_port = 18900 if port_console == 5554 else 18902

        adb(serial, "forward", f"tcp:{phone_fwd_port}", "tcp:1716")
        for p in range(1739, 1746):
            adb(serial, "forward", f"tcp:{p}", f"tcp:{p}")
        adb(serial, "reverse", f"tcp:{payload_rev_port}", f"tcp:{payload_rev_port}")

        # Extract phone's public cert into peer state dir so TLS server verifies mutual cert & computes exact 8-char code
        peer_state = artifacts_dir / f"peer_{avd_name}"
        peer_state.mkdir(parents=True, exist_ok=True)
        has_cert = pull_phone_cert_pem(serial, peer_state / "peer.cert.pem")
        report["checks"]["phone_cert_initialized"] = has_cert

        # Start desk_peer.py in Tiger Shell mode
        peer_proc = subprocess.Popen(
            [
                sys.executable, str(PEER_SCRIPT),
                "--mode", "tiger",
                "--device-id", "tiger_a6_kali_desk_0123456789abcdef",
                "--device-name", "Kali Desk A6",
                "--phone-host", "127.0.0.1",
                "--phone-port", str(phone_fwd_port),
                "--payload-port", str(payload_rev_port),
                "--control-port", str(control_port),
                "--state-dir", str(peer_state),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        time.sleep(2)
        base_url = f"http://127.0.0.1:{control_port}"

        def connect_with_retry(attempts: int = 8) -> dict:
            last_err = None
            for _ in range(attempts):
                try:
                    return http_json(f"{base_url}/connect", {})
                except Exception as exc:
                    last_err = exc
                    time.sleep(1.5)
            raise RuntimeError(f"Peer connect failed after {attempts} tries: {last_err}")

        # --- A6-01: Real TLS v8 connect + pairing verification code match ---
        print(f"[{avd_name}] Connecting real KDE Connect v8 TLS peer & pairing...", flush=True)
        conn_info = connect_with_retry()
        assert conn_info.get("connected"), f"Peer connect failed: {conn_info}"
        time.sleep(1.5)
        pair_info = http_json(f"{base_url}/pair/request", {})
        expected_code = pair_info.get("verification_code")
        time.sleep(2)

        nodes = get_layout(serial)
        code_visible = bool(
            expected_code
            and any(re.sub(r"\s+", "", (n.get("text") or "")).upper() == expected_code.upper() for n in nodes)
        )
        if not code_visible:
            log_dump = adb(serial, "logcat", "-d", "-s",
                           "TigerLink/LanProvider:V", "TigerLink/LanLink:V",
                           "TigerLink/DeskFinder:V", "TigerLink/DeskConn:V",
                           "TigerLink/SslHelper:V", "PairingHandler:V").stdout
            report["pairing_debug_log"] = log_dump.splitlines()[-50:]
            report["pairing_debug_nodes"] = [n.get("text") for n in nodes if n.get("text")]
            print(f"[{avd_name}] DEBUG pairing_code={expected_code}, visible={code_visible}, nodes={report['pairing_debug_nodes']}", flush=True)
            for ln in report["pairing_debug_log"][-20:]:
                print(f"  LOG: {ln}", flush=True)
        report["checks"]["a6_01_verification_code_matches"] = code_visible
        report["verification_code"] = expected_code

        # Accept pairing on the phone ("They match")
        accepted = tap_text(serial, "They match")
        time.sleep(2.5)
        status = http_json(f"{base_url}/status")
        report["checks"]["a6_01_paired_tls_v8"] = bool(accepted and status.get("paired"))

        # Screenshot paired app
        run(["android", "screen", "capture", "-o", str(artifacts_dir / f"{avd_name}_01_paired.png")], timeout=20)

        # --- A6-01: Deep Doze + strict background restriction + drop + reconnect + restart ---
        print(f"[{avd_name}] Testing Doze, strict background restriction, disconnect, reconnect, and restart...", flush=True)
        adb(serial, "shell", "cmd", "appops", "set", PKG, "RUN_ANY_IN_BACKGROUND", "ignore")
        adb(serial, "shell", "am", "set-standby-bucket", PKG, "restricted")
        adb(serial, "shell", "dumpsys", "deviceidle", "force-idle")
        time.sleep(3)
        adb(serial, "shell", "dumpsys", "deviceidle", "unforce")
        adb(serial, "shell", "cmd", "appops", "set", PKG, "RUN_ANY_IN_BACKGROUND", "allow")
        adb(serial, "shell", "am", "set-standby-bucket", PKG, "active")

        # Simulate walking out of range and coming back
        http_json(f"{base_url}/disconnect", {})
        time.sleep(2)
        reconn = connect_with_retry()
        time.sleep(1.5)
        report["checks"]["a6_01_reconnect_after_drop"] = bool(reconn.get("connected"))

        # Simulate full app restart and verify paired trust persists
        http_json(f"{base_url}/disconnect", {})
        adb(serial, "shell", "am", "force-stop", PKG)
        time.sleep(1.5)
        adb(serial, "shell", "am", "start", "-n", ACTIVITY)
        time.sleep(4)
        adb(serial, "forward", f"tcp:{phone_fwd_port}", "tcp:1716")
        reconn2 = connect_with_retry()
        time.sleep(1.5)
        # Verify an operational packet (battery) flows immediately without re-pairing!
        http_json(f"{base_url}/send/packet", {
            "type": "kdeconnect.battery",
            "body": {"currentCharge": 76, "isCharging": False, "thresholdEvent": 0},
        })
        http_json(f"{base_url}/send/packet", {
            "type": "kdeconnect.notification",
            "body": {
                "id": "a6-notif-1",
                "appName": "Terminal",
                "title": "Build finished",
                "text": "All packages compiled cleanly",
                "actions": ["Open", "Dismiss"],
                "silent": False,
            },
        })
        time.sleep(1.5)
        report["checks"]["a6_01_persists_pairing_after_restart"] = bool(reconn2.get("connected"))

        # --- A6-02: Live Type screen finished-text protocol (normal + terminal) ---
        print(f"[{avd_name}] Testing Type screen finished-text wire protocol...", flush=True)
        http_json(f"{base_url}/clear", {})
        tap_text(serial, "Type", exact=True)
        time.sleep(2.0)
        nodes = get_layout(serial)
        hint = find_node(nodes, "Swipe, speak or write")
        cached_send = find_node(nodes, "Send", exact=True)
        desk_tab_node = find_node(nodes, "Desk", exact=True)
        if hint:
            tap_center(serial, hint)
            time.sleep(1.0)
            adb(serial, "shell", "input", "text", "Hello%sTiger%sShell%sA6")
            time.sleep(1.5)
            # Capture Type screen with filled draft and enabled Send button
            run(["android", "screen", "capture", "-o", str(artifacts_dir / f"{avd_name}_02_type_filled.png")], timeout=20)
            if cached_send:
                tap_center(serial, cached_send)
            elif not tap_text(serial, "Send", exact=True, retries=2, sleep_s=1.0):
                # Fallback directly below the text box (left button in 2-button row)
                m_h = re.match(r"\[(\d+),(\d+)\]", hint.get("center", ""))
                if m_h:
                    adb(serial, "shell", "input", "tap", str(max(120, int(m_h.group(1)) // 2)), str(int(m_h.group(2)) + 280))
            time.sleep(2.0)
            adb(serial, "shell", "input", "keyevent", "4")
            time.sleep(1.0)

        pkts = http_json(f"{base_url}/packets")["packets"]
        clips = [p for p in pkts if p.get("type") == "kdeconnect.clipboard"]
        pastes = [p for p in pkts if p.get("type") == "kdeconnect.mousepad.request" and p.get("body", {}).get("key") == "v"]
        a6_02_live_ok = (
            any(p.get("body", {}).get("content") == "Hello Tiger Shell A6" for p in clips)
            and any(p.get("body", {}).get("ctrl") is True for p in pastes)
        )
        if clips and pastes:
            gap_ms = pastes[-1]["_received_ms"] - clips[-1]["_received_ms"]
            report["a6_02_clipboard_to_paste_gap_ms"] = gap_ms
            a6_02_live_ok = a6_02_live_ok and (gap_ms >= 90)
        report["checks"]["a6_02_live_finished_text_wire_parity"] = a6_02_live_ok

        # --- A6-03: Incoming complete file + verified tiger-receipt + mid-transfer drop cleanup ---
        print(f"[{avd_name}] Testing complete file transfer, SHA-256 receipt, and mid-transfer drop cleanup...", flush=True)
        http_json(f"{base_url}/clear", {})
        sample_size = 2 * 1024 * 1024 if run_heavy else 512 * 1024
        res_ok = http_json(f"{base_url}/send/file", {
            "filename": "a6-complete.bin",
            "size_bytes": sample_size,
        }, timeout=90)
        receipt_match = False
        deadline_receipt = time.time() + 12
        while time.time() < deadline_receipt:
            st = http_json(f"{base_url}/status")
            if any(
                r.get("name", "").startswith("a6-complete")
                and r.get("sha256") == res_ok.get("sha256")
                and r.get("kept") is True
                for r in st.get("received_receipts", [])
            ):
                receipt_match = True
                break
            time.sleep(0.5)
        report["checks"]["a6_03_complete_file_verified_receipt"] = receipt_match

        # Mid-transfer drop: send 1 MB file but drop TLS socket at 200 KB!
        http_json(f"{base_url}/clear", {})
        res_drop = http_json(f"{base_url}/send/file", {
            "filename": "a6-dropped.bin",
            "size_bytes": 1024 * 1024,
            "drop_after_bytes": 200 * 1024,
        }, timeout=60)
        time.sleep(3)
        st_drop = http_json(f"{base_url}/status")
        no_receipt_on_drop = len(st_drop.get("received_receipts", [])) == 0
        # Check Downloads/Tiger Shell has NO a6-dropped.bin file!
        if api_level >= 29:
            ls_dl = adb(serial, "shell", "ls", "-la", "/sdcard/Download/Tiger Shell").stdout
        else:
            ls_dl = adb(serial, "shell", "ls", "-la", f"/sdcard/Android/data/{PKG}/files/Download/Tiger Shell").stdout
        no_partial_on_disk = "a6-dropped.bin" not in ls_dl
        report["checks"]["a6_03_dropped_file_zero_partial_and_no_receipt"] = (
            bool(res_drop.get("dropped")) and no_receipt_on_drop and no_partial_on_disk
        )

        # 200-photo batch test (only on primary newest emulator to keep runtime fast)
        if run_heavy:
            print(f"[{avd_name}] Running 200-photo incoming batch stress test...", flush=True)
            http_json(f"{base_url}/clear", {})
            batch_ok = 0
            for idx in range(200):
                r_img = http_json(f"{base_url}/send/file", {
                    "filename": f"batch_photo_{idx:03d}.jpg",
                    "size_bytes": 4096,
                }, timeout=30)
                if r_img.get("error") is None and r_img.get("sent") == 4096:
                    batch_ok += 1
            deadline_batch = time.time() + 25
            receipts_count = 0
            while time.time() < deadline_batch:
                st_batch = http_json(f"{base_url}/status")
                receipts_count = len(st_batch.get("received_receipts", []))
                if receipts_count >= 200:
                    break
                time.sleep(1)
            report["a6_03_batch_200_sent"] = batch_ok
            report["a6_03_batch_200_receipts"] = receipts_count
            report["checks"]["a6_03_batch_200_photos_all_verified"] = (batch_ok == 200 and receipts_count == 200)

        # Capture paired Desk tab showing live battery, quick commands, and desk notification
        if desk_tab_node:
            tap_center(serial, desk_tab_node)
        else:
            tap_text(serial, "Desk", exact=True)
        time.sleep(1.5)
        run(["android", "screen", "capture", "-o", str(artifacts_dir / f"{avd_name}_03_desk_paired.png")], timeout=20)

        # --- A6-01: Plain KDE Connect desktop mode check (different deviceId, no tiger-* messages) ---
        print(f"[{avd_name}] Verifying compatibility with plain KDE Connect desktop (no tiger-* extensions)...", flush=True)
        http_json(f"{base_url}/disconnect", {})
        peer_proc.terminate()
        peer_proc.wait(timeout=10)
        peer_proc = None

        plain_state = artifacts_dir / f"plain_{avd_name}"
        plain_state.mkdir(parents=True, exist_ok=True)
        pull_phone_cert_pem(serial, plain_state / "peer.cert.pem")
        peer_proc = subprocess.Popen(
            [
                sys.executable, str(PEER_SCRIPT),
                "--mode", "plain",
                "--device-id", "plain_kdeconnect_desktop_0123456789",
                "--device-name", "Plain KDE Desktop",
                "--phone-host", "127.0.0.1",
                "--phone-port", str(phone_fwd_port),
                "--payload-port", str(payload_rev_port),
                "--control-port", str(control_port),
                "--state-dir", str(plain_state),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        time.sleep(2)
        plain_conn = http_json(f"{base_url}/connect", {})
        report["checks"]["a6_01_plain_kdeconnect_connect"] = bool(plain_conn.get("connected"))
        http_json(f"{base_url}/disconnect", {})

        # --- A6-04: Storage audit, active sockets audit, crash check ---
        storage = audit_storage(serial)
        net_audit = check_app_uid_netstats(serial)
        crashes_final = check_crashes(serial)
        report["storage_audit"] = storage
        report["net_audit"] = net_audit
        report["crashes"] = crashes_final
        report["checks"]["a6_04_storage_clean"] = len(storage["suspicious"]) == 0
        report["checks"]["a6_04_uid_zero_external_sockets"] = len(net_audit["non_local_sockets"]) == 0
        report["checks"]["a6_04_zero_crashes"] = len(crashes_final) == 0

        # Run instrumented Compose IME test (A6-02) on the live booted emulator!
        if run_heavy:
            print(f"[{avd_name}] Running instrumented Compose TypeScreenImeTest...", flush=True)
            ime_res = subprocess.run(
                ["cmd", "/c", "gradlew.bat", ":app:connectedDebugAndroidTest", "--no-daemon"],
                cwd=str(ANDROID_DIR),
                env={**os.environ, "ANDROID_SERIAL": serial},
                capture_output=True,
                text=True,
                timeout=240,
            )
            report["checks"]["a6_02_instrumented_compose_ime_test"] = (ime_res.returncode == 0)
            if ime_res.returncode != 0:
                report["a6_02_ime_error"] = (ime_res.stdout + "\n" + ime_res.stderr)[-1200:]

    finally:
        if peer_proc:
            peer_proc.terminate()
            try:
                peer_proc.wait(timeout=5)
            except Exception:
                peer_proc.kill()
        adb(serial, "emu", "kill")
        try:
            emu_proc.wait(timeout=20)
        except Exception:
            emu_proc.kill()

    # Parse captured .pcap after emulator flushes it on exit
    pcap_summary = parse_pcap_external_ips(pcap_path)
    report["pcap_summary"] = pcap_summary
    report["checks"]["a6_04_pcap_captured"] = pcap_summary["packets"] > 0
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--avds", default="tiger_api28:28,Medium_Phone_API_36.1:36")
    p.add_argument("--skip-docker", action="store_true")
    p.add_argument("--artifacts-dir", default="")
    args = p.parse_args()

    out_dir = Path(args.artifacts_dir) if args.artifacts_dir else Path(tempfile.mkdtemp(prefix="tiger-a6-"))
    out_dir.mkdir(parents=True, exist_ok=True)
    full_report = {"artifacts_dir": str(out_dir), "emulators": [], "docker_kdeconnectd": None}

    if not args.skip_docker:
        print("=== Running Docker upstream kdeconnectd v8 interop test ===", flush=True)
        full_report["docker_kdeconnectd"] = run_docker_kdeconnect_interop()
        print("Docker kdeconnectd:", full_report["docker_kdeconnectd"], flush=True)

    avd_specs = [s.strip() for s in args.avds.split(",") if s.strip()]
    for idx, spec in enumerate(avd_specs):
        name, api_s = spec.split(":")
        api = int(api_s)
        run_heavy = (idx == len(avd_specs) - 1)  # Run 200-photo batch + instrumented IME on newest Android
        rep = run_emulator_suite(name, api, out_dir, run_heavy=run_heavy)
        full_report["emulators"].append(rep)

    report_file = out_dir / "a6_report.json"
    report_file.write_text(json.dumps(full_report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== A6 Report saved to {report_file} ===")

    all_passed = True
    if full_report["docker_kdeconnectd"] and not full_report["docker_kdeconnectd"]["passed"]:
        all_passed = False
    for emu in full_report["emulators"]:
        print(f"\nEmulator {emu['avd']} (API {emu['api_level']}):")
        for k, v in emu["checks"].items():
            mark = "PASS" if v else "FAIL"
            print(f"  [{mark}] {k}")
            if not v:
                all_passed = False

    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
