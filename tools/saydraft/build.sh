#!/bin/bash
set -euo pipefail
source "$(dirname -- "$0")/../source.sh"
[[ $arch == amd64 ]] || { echo 'The SayDraft lock is for amd64.' >&2; exit 4; }
cd "$src"
venv=$stage/opt/saydraft
/usr/bin/python3.13 -I -m venv --symlinks "$venv"
python=$venv/bin/python3
export PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_COMPILE=1
"$python" -I -m pip install --only-binary=:all: -c "$app/linux.lock" setuptools wheel packaging
"$python" -I -m pip install --no-build-isolation --only-binary=:all: --no-binary=metaphone,pyperclip \
    --no-deps -r "$app/linux.lock" -r requirements.txt
"$python" -I -m pip check
site=$venv/lib/python3.13/site-packages
cp -R saydraft "$site/"
install -m0644 "$app/linux.py" "$site/saydraft/linux.py"
# Keep the interpreter and runtime libraries. Remove scripts with build-time shebangs.
find "$venv/bin" -type f -delete
find "$venv" -type d -name __pycache__ -prune -exec rm -rf -- {} +
sed -i '/^command = /d' "$venv/pyvenv.cfg"
install -Dm0644 LICENSE "$stage/usr/share/doc/saydraft/copyright"
install -Dm0755 "$app/saydraft" "$stage/usr/bin/saydraft"
install -Dm0755 "$app/worker.sh" "$stage/usr/lib/saydraft/worker"
install -Dm0644 -t "$stage/usr/lib/systemd/user" "$app/saydraft."{socket,service}
cat > "$stage/DEBIAN/control" <<EOF
Package: saydraft
Version: $version
Architecture: $arch
Section: sound
Priority: optional
Maintainer: Tiger Shell <tanzir71@users.noreply.github.com>
Depends: python3.13, libgomp1, libstdc++6, libportaudio2, libsndfile1, libxcb-cursor0, libgl1, libglib2.0-0t64, systemd, util-linux, saydraft-model-small
Suggests: saydraft-model-medium, saydraft-model-large
Homepage: ${pin[0]}
Description: Local Bangla and English speech recognition for Tiger Shell
EOF
pack saydraft
