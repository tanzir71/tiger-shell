#!/usr/bin/env bash
# Run next to every numbered part. The complete ISO is never overwritten.
set -euo pipefail
cd -- "$(dirname -- "$0")"
image='@IMAGE@'
expected='@SHA256@'
parts=(
@HASHES@
)
if command -v sha256sum >/dev/null; then
    sum=(sha256sum)
else
    sum=(shasum -a 256)
fi
verify() {
    local actual
    actual=$("${sum[@]}" "$1")
    [[ ${actual%% *} == "$2" ]] || { echo "Checksum mismatch for $1" >&2; exit 1; }
}
[[ ! -e $image && ! -L $image ]] || { echo "$image already exists." >&2; exit 1; }
tmp=$(mktemp "./$image.XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
for i in "${!parts[@]}"; do
    printf -v file '%s.%03d' "$image" "$((i+1))"
    [[ -f $file && ! -L $file ]] || { echo "Missing regular file $file" >&2; exit 1; }
    echo "Checking $file"
    verify "$file" "${parts[i]}"
    cat -- "$file" >> "$tmp"
done
verify "$tmp" "$expected"
mv -n "$tmp" "$image"
[[ ! -e $tmp ]] || { echo "$image already exists." >&2; exit 1; }
echo "Reassembled $image. SHA-256 matches. This preview is unsigned."
