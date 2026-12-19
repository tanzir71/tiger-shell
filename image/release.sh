#!/bin/bash
# Explicit stages keep the private signing key on a separate, offline machine.
set -euo pipefail
umask 077
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
case ${1:-} in
    prepare|publish|verify)
        [[ $# == 1 ]] || exit 2
        mkdir -p "$here/output"
        exec 9>"$here/output/.release-lock"
        flock -n 9 || { echo 'Another release step is running.' >&2; exit 1; }
        cd "$here"
        exec python3 -I release.py "$1"
        ;;
    sign)
        [[ $# == 2 && -d $2 ]] || { echo 'Pass the folder containing SHA256SUMS.' >&2; exit 2; }
        cd -- "$2"
        [[ ${TIGER_SIGNER:-} =~ ^([0-9A-F]{40}|[0-9A-F]{64})$ ]] ||
            { echo 'Set TIGER_SIGNER to your full primary key fingerprint.' >&2; exit 2; }
        [[ ${TIGER_VERIFIED_SHA256:-} =~ ^[a-f0-9]{64}$ ]] ||
            { echo 'Set TIGER_VERIFIED_SHA256 from the independently verified ISO.' >&2; exit 2; }
        [[ -f SHA256SUMS && ! -L SHA256SUMS && ! -e SHA256SUMS.sig && ! -L SHA256SUMS.sig &&
           ! -e tiger-shell.asc && ! -L tiger-shell.asc ]] ||
            { echo 'Use a clean signing folder containing only SHA256SUMS.' >&2; exit 2; }
        [[ $(wc -l < SHA256SUMS) == 1 && $(cat SHA256SUMS) =~ ^$TIGER_VERIFIED_SHA256[[:space:]]{2}tiger-shell-[0-9]+\.[0-9]+\.[0-9]+-amd64\.iso$ ]] ||
            { echo 'The image name or fingerprint differs. Stop before signing.' >&2; exit 1; }
        cat SHA256SUMS
        gpg --armor --export-options export-minimal --output tiger-shell.asc --export "$TIGER_SIGNER"
        [[ -s tiger-shell.asc ]]
        gpg --local-user "$TIGER_SIGNER" --output SHA256SUMS.sig --detach-sign SHA256SUMS
        echo 'Return only tiger-shell.asc and SHA256SUMS.sig to the release folder.'
        ;;
    *)
        echo "Usage: release.sh prepare | sign DIRECTORY | publish | verify" >&2
        exit 2
        ;;
esac
