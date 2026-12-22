#!/bin/sh
# SPDX-License-Identifier: MIT
# On a Linux builder with the ARM64 toolchain already installed.
set -eu
cd -- "$(dirname -- "$0")/.."
target=aarch64-unknown-linux-gnu
if [ "$(uname -m)" != aarch64 ]; then
    export CC_aarch64_unknown_linux_gnu="${CC_aarch64_unknown_linux_gnu:-aarch64-linux-gnu-gcc}"
    export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER="${CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER:-$CC_aarch64_unknown_linux_gnu}"
fi
cargo build --locked --target "$target" --release --no-default-features --features thoxmini --bin thoxmini-capture
binary="${CARGO_TARGET_DIR:-target}/$target/release/thoxmini-capture"
test -x "$binary"
install -m 755 "$binary" thoxmini/app/thoxmini-capture
sha256sum thoxmini/app/thoxmini-capture
