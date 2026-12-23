#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Copyright (c) 2026 Thox.ai LLC
#
# The checks for this fork, run locally. THOX repositories do not use hosted CI,
# so this script is the gate: run it before every push to main.
#
#   sh thox/check.sh            formatting, lints, the full test suite, the
#                               shell and Python checks, the acceptance checks
#   sh thox/check.sh --quick    everything except the full test suite
#
# It covers both layers: agent control (thox/) and Ask THOXY (thoxmini/).
#
# The first four steps are upstream's own Linux CI commands, unchanged, so a
# pass here means what a pass there means. Needs: cargo, xvfb-run, shellcheck,
# python3, Xvnc, Xvfb, xdotool, x11-utils, and for Ask THOXY a Python 3.11 or
# newer with Tk (THOX_PYTHON names it when the default python3 has none).
#
# Exit code: 0 only when every step passed. The first failing step stops it.
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "$here/.." && pwd)
cd "$repo"
quick=no
[ "${1:-}" = "--quick" ] && quick=yes

step() {
  printf '\n== %s\n' "$1"
}

step "cargo fmt --all --check"
cargo fmt --all --check

step "cargo clippy --locked --all-targets -- -D warnings"
cargo clippy --locked --all-targets -- -D warnings

step "cargo clippy --locked --all-targets --features wayland -- -D warnings"
cargo clippy --locked --all-targets --features wayland -- -D warnings

step "cargo clippy --locked --no-default-features --features thoxmini --all-targets -- -D warnings"
cargo clippy --locked --no-default-features --features thoxmini --all-targets -- -D warnings

if [ "$quick" = no ]; then
  step "xvfb-run -a cargo test --locked"
  xvfb-run -a cargo test --locked
else
  step "xvfb-run -a cargo test --locked --test thox_remote_viewer_suite (quick mode)"
  xvfb-run -a cargo test --locked --test thox_remote_viewer_suite
fi

step "no hosted workflow is active"
# Upstream's workflows are parked in .github/upstream-workflows. A file in
# .github/workflows would run on the hosting service; after an upstream sync,
# move any new one across.
if [ -d .github/workflows ] && [ -n "$(ls -A .github/workflows)" ]; then
  echo "thox/check.sh: .github/workflows is not empty. Move its files to .github/upstream-workflows." >&2
  exit 1
fi
echo "none"

step "Ask THOXY: helper tests"
cargo test --locked --no-default-features --features thoxmini --bin thoxmini-capture

step "shell scripts"
for script in thox/check.sh thox/build/build-aarch64.sh thox/thoxmini-desk/install.sh thox/thoxmini-desk/thox-thoxdive thox/validation/hold_file_check.sh; do
  sh -n "$script"
done
shellcheck -S warning thox/check.sh thox/build/build-aarch64.sh thox/thoxmini-desk/install.sh thox/thoxmini-desk/thox-thoxdive thox/validation/hold_file_check.sh

step "python scripts"
python3 - <<'PY'
import ast, pathlib, sys
for path in ("thox/build/check-glibc.py", "thox/validation/validate.py", "thox/validation/capture_story.py"):
    ast.parse(pathlib.Path(path).read_text(), filename=path)
    print("parsed", path)
PY

step "acceptance checks on a throwaway display"
cargo build --locked
target=${CARGO_TARGET_DIR:-$repo/target}
out=$(mktemp -d)
code=0
python3 thox/validation/validate.py --binary "$target/debug/thoxdive" --out "$out" --label "thox/check.sh" || code=$?
rm -rf "$out"
# validate.py exits 3 when a check was skipped. The only check that can skip
# here is the installed-command one, which needs an installed device.
[ "$code" = 0 ] || [ "$code" = 3 ] || exit "$code"

step "hold file checks on a private display"
sh thox/validation/hold_file_check.sh "$target/debug/thoxdive"

# Ask THOXY's app is Python Tk. THOX_PYTHON names an interpreter that has Tk
# when the default python3 does not.
py=${THOX_PYTHON:-python3}
if ! "$py" -c 'import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
  echo "thox/check.sh: $py is not Python 3.11 or newer with Tk. Set THOX_PYTHON to one that is." >&2
  exit 1
fi

step "Ask THOXY: Python tests (app, bridge, shortcut installer)"
for suite in app host integration; do
  xvfb-run -a -s "-screen 0 1280x800x24 -nolisten tcp" "$py" -B -W error -m unittest discover -s "thoxmini/$suite"
done

step "Ask THOXY: end-to-end walkthrough with the real helper and a fixture workstation"
cargo build --locked --no-default-features --features thoxmini --bin thoxmini-capture
xvfb-run -a -s "-screen 0 1280x800x24 -nolisten tcp" env -u WAYLAND_DISPLAY XDG_SESSION_TYPE=x11 \
  "$py" -B thoxmini/verify_desktop.py --synthetic-display --helper "$target/debug/thoxmini-capture"

printf '\nAll checks passed.\n'
