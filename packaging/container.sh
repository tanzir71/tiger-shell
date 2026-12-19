#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
case ${1:-} in
    '') target=all ;;
    --desk-only) target=desk ;;
    *) echo 'Usage: container.sh [--desk-only]' >&2; exit 2 ;;
esac
mkdir -p image/work
[[ $(id -u) != 0 ]] || { echo 'Run this as a regular user with Docker access.' >&2; exit 4; }
docker build --build-arg "BUILD_UID=$(id -u)" --target "$target" -t "tigershell-packages:$target" packaging
docker run --rm --user "$(id -u):$(id -g)" --cap-drop=ALL --security-opt=no-new-privileges \
    -e HOME=/home/builder -e TIGER_WORK=/output -e "JOBS=${JOBS:-2}" \
    -v "$PWD:/source:ro" -v "$PWD/image/work:/output" "tigershell-packages:$target" \
    bash /source/packaging/build.sh "$@"
