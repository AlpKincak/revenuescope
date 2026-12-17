#!/usr/bin/env bash
# Encrypted git-bundle backup with a restore test (docs/v02/CONFIDENTIALITY.md).
#
#   scripts/encrypted_bundle_backup.sh <repository> <key-file> <output-dir>
#
# Creates <output-dir>/<name>-<UTC stamp>.bundle.enc (OpenSSL AES-256-CBC, PBKDF2, 600000 iterations, key read from
# <key-file>), verifies the bundle before encryption, then restores it into a temporary directory and checks that the
# restored HEAD tree equals the repository's. Prints the SHA-256 of the bundle and of the encrypted file. The plaintext
# bundle never stays on disk.
set -euo pipefail
repo=$(cd "$1" && pwd); key=$2; out=$3
[ -f "$key" ] || { echo "key file not found" >&2; exit 2; }
[ "$(stat -f %Lp "$key" 2>/dev/null || stat -c %a "$key")" = "600" ] || { echo "key file must be mode 600" >&2; exit 2; }
mkdir -p "$out"
stamp=$(date -u +%Y%m%dT%H%M%SZ)
name=$(basename "$repo")-$stamp
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
git -C "$repo" bundle create "$tmp/$name.bundle" --all 2>/dev/null
git -C "$repo" bundle verify "$tmp/$name.bundle" >/dev/null 2>&1
plain_sha=$(shasum -a 256 "$tmp/$name.bundle" | cut -d' ' -f1)
openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -in "$tmp/$name.bundle" -out "$out/$name.bundle.enc" -pass "file:$key"
enc_sha=$(shasum -a 256 "$out/$name.bundle.enc" | cut -d' ' -f1)
rm -f "$tmp/$name.bundle"
# restore test
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in "$out/$name.bundle.enc" -out "$tmp/restored.bundle" -pass "file:$key"
[ "$(shasum -a 256 "$tmp/restored.bundle" | cut -d' ' -f1)" = "$plain_sha" ] || { echo "decrypted bundle differs" >&2; exit 1; }
git clone -q "$tmp/restored.bundle" "$tmp/restored" 2>/dev/null
[ "$(git -C "$tmp/restored" rev-parse HEAD^{tree})" = "$(git -C "$repo" rev-parse HEAD^{tree})" ] || { echo "restored tree differs" >&2; exit 1; }
echo "backup: $out/$name.bundle.enc"
echo "bundle sha256: $plain_sha"
echo "encrypted sha256: $enc_sha"
echo "restore test: passed (HEAD $(git -C "$repo" rev-parse --short HEAD), tree identical)"
