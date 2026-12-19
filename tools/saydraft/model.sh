#!/bin/bash
# The builder alone fetches weights, and only for the size named by the caller.
set -euo pipefail
case ${1:-} in
    small)
        model=base
        commit=ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66
        config=56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a
        weights=d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9 ;;
    medium)
        model=small
        commit=536b0662742c02347bc0e980a01041f333bce120
        config=b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828
        weights=3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671 ;;
    large)
        model=medium
        commit=08e178d48790749d25932bbc082711ddcfdfbc4f
        config=3622a2ddc41ec0e0fd4e68c13c6830f03b90c38d89aaad184de02c8c642cf807
        weights=9b45e1009dcc4ab601eff815b61d80e60ce3fd8c74c1a14f4a282258286b51ae ;;
    *) echo 'Choose small, medium or large.' >&2; exit 2 ;;
esac
name=saydraft-model-$1
source "$(dirname -- "$0")/../package.sh"
version=1.0-1+tiger1
arch=all
url=https://huggingface.co/Systran/faster-whisper-$model
folder=$stage/usr/share/saydraft/models/$1
install -d "$folder"
install -Dm0644 "$tools/saydraft/model-copyright" "$stage/usr/share/doc/$name/copyright"
cd "$folder"
fetch() {
    curl -q --proto '=https' --proto-redir '=https' --fail --location --retry 3 \
        --output "$1" "$url/resolve/$commit/$1"
    printf '%s  %s\n' "$2" "$1" | sha256sum --check -
}
fetch config.json "$config"
fetch tokenizer.json fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab
fetch vocabulary.txt 34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913
fetch model.bin "$weights"
cat > "$stage/DEBIAN/control" <<EOF
Package: $name
Version: $version
Architecture: $arch
Section: sound
Priority: optional
Maintainer: Tiger Shell <tanzir71@users.noreply.github.com>
Homepage: $url/tree/$commit
Description: SayDraft $1 multilingual model (Whisper $model)
EOF
pack "$name"
