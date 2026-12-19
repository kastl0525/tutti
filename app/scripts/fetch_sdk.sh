#!/bin/sh
# Fetches the PocketBook SDK_481 toolchain (arm-obreey-linux-gnueabi-gcc 4.8.1)
# as a sparse, blob-less clone of github.com/blchinezu/pocketbook-sdk, pinned
# to a known commit. Never commit the result (.sdk/ is gitignored).
#
#   app/scripts/fetch_sdk.sh [target-dir]      (default: app/.sdk)
#
# The compiler binaries are statically linked i386 executables and run on
# x86_64 Linux without 32-bit libraries.
set -eu

SDK_REPO="https://github.com/blchinezu/pocketbook-sdk"
SDK_COMMIT="64e9fa210dd90569f8eabea92da4d40f3d072fc1"

here=$(cd "$(dirname "$0")/.." && pwd)
dest=${1:-"$here/.sdk"}

if [ -x "$dest/SDK_481/bin/arm-obreey-linux-gnueabi-gcc" ]; then
    echo "SDK already present: $dest/SDK_481"
    exit 0
fi

rm -rf "$dest"
git clone --filter=blob:none --sparse --no-checkout "$SDK_REPO" "$dest"
git -C "$dest" sparse-checkout set SDK_481
git -C "$dest" checkout --quiet "$SDK_COMMIT"
"$dest/SDK_481/bin/arm-obreey-linux-gnueabi-gcc" --version | head -n 1
