#!/usr/bin/env bash
# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
# Usage: checksums.sh DIR. Writes DIR/SHA256SUMS over every archive in it.
set -euo pipefail
cd "$1"
sum=(sha256sum); command -v sha256sum >/dev/null || sum=(shasum -a 256)
"${sum[@]}" thoxdive-*.tar.gz thoxdive-*.zip > SHA256SUMS
cat SHA256SUMS
