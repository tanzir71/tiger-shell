#!/usr/bin/env bash
set -euo pipefail

KDECONNECTD="$(command -v kdeconnectd || find /usr/lib /usr/libexec -name kdeconnectd 2>/dev/null | head -n1)"
if [ -z "$KDECONNECTD" ]; then
  echo "kdeconnectd binary not found" >&2
  exit 1
fi

QT_QPA_PLATFORM=offscreen dbus-run-session -- bash -c "
  \"$KDECONNECTD\" >/tmp/kdeconnectd.log 2>&1 &
  KD_PID=\$!
  sleep 3
  if ! kill -0 \$KD_PID 2>/dev/null; then
    echo 'kdeconnectd exited early:' >&2
    cat /tmp/kdeconnectd.log >&2
    exit 1
  fi

  python3 - << 'PY'
import datetime, json, socket, ssl, tempfile, time
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

dev_id = 'tiger_android_interop_0123456789ab'
tmp = Path(tempfile.mkdtemp())
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
sub = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, dev_id)])
now = datetime.datetime.now(datetime.timezone.utc)
cert = (
    x509.CertificateBuilder()
    .subject_name(sub)
    .issuer_name(sub)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - datetime.timedelta(days=1))
    .not_valid_after(now + datetime.timedelta(days=365))
    .sign(key, hashes.SHA512())
)
kp, cp = tmp / 'k.pem', tmp / 'c.pem'
kp.write_bytes(
    key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
)
cp.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

# Open a direct TCP connection to kdeconnectd (port 1716) matching LanLinkProvider:
# Sender opens TCP -> sends plain JSON identity with integer targetProtocolVersion -> becomes TLS server!
# Or trigger UDP discovery so kdeconnectd connects to our TCP port 1720.
# We test direct TCP->TLS to kdeconnectd's TCP port 1716 (works reliably on container loopback).
raw = socket.create_connection(('127.0.0.1', 1716), timeout=10)
ident = {
    'id': int(time.time() * 1000),
    'type': 'kdeconnect.identity',
    'body': {
        'deviceId': dev_id,
        'deviceName': 'Tiger Android Test',
        'deviceType': 'phone',
        'protocolVersion': 8,
        'incomingCapabilities': ['kdeconnect.ping', 'kdeconnect.clipboard'],
        'outgoingCapabilities': ['kdeconnect.ping', 'kdeconnect.clipboard'],
    },
}
raw.sendall((json.dumps(ident) + '\n').encode('utf-8'))

# Side that accepted TCP (kdeconnectd) is TLS client; side that opened TCP (us) is TLS server
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(str(cp), str(kp))
ctx.verify_mode = ssl.CERT_NONE
tls = ctx.wrap_socket(raw, server_side=True)
tls.settimeout(10)

# v8 encrypted identity exchange
tls.sendall((json.dumps(ident) + '\n').encode('utf-8'))
buf = bytearray()
while not buf.endswith(b'\n'):
    c = tls.recv(1)
    if not c:
        raise RuntimeError('EOF waiting for kdeconnectd encrypted identity')
    buf.extend(c)
enc = json.loads(buf.decode('utf-8'))
assert enc['type'] == 'kdeconnect.identity', enc
body = enc['body']
assert isinstance(body.get('protocolVersion'), int) and body['protocolVersion'] >= 7, body
print('KDECONNECTD_INTEROP_OK', body.get('deviceName'), 'protocolVersion=', body.get('protocolVersion'))
tls.close()
PY
  kill \$KD_PID 2>/dev/null || true
"
