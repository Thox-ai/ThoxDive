#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Copyright (c) 2026 Thox.ai LLC
#
# Checks the hold file the thox-deskdive wrapper keeps fresh during a session.
#
#   sh thox/validation/hold_file_check.sh <deskdive-binary>
#
# It starts a private Xvfb display, points the wrapper at a temporary settings
# folder and reports seven behaviours. Nothing outside the temporary folder is
# written. Needs: Xvfb, a deskdive binary built for this machine.
#
# Exit code: 0 when all seven hold, 1 otherwise, 64 on a usage error.
set -eu

[ $# -eq 1 ] || { echo "usage: hold_file_check.sh <deskdive-binary>" >&2; exit 64; }
bin=$1
[ -x "$bin" ] || { echo "hold_file_check: $bin is not executable" >&2; exit 64; }
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
layer=$(CDPATH='' cd -- "$here/../thoxmini-desk" && pwd)
wrapper=$layer/thox-deskdive

work=$(mktemp -d)
xvfb=
feed=
cleanup() {
  [ -z "$xvfb" ] || kill "$xvfb" 2>/dev/null || true
  [ -z "$feed" ] || kill "$feed" 2>/dev/null || true
  rm -rf "$work"
}
trap cleanup EXIT INT TERM

mkdir -p "$work/etc" "$work/run"
cp "$layer/deskdive.toml" "$work/etc/"

# -displayfd lets the server pick a free display and tell us which.
Xvfb -displayfd 3 -screen 0 1280x800x24 -nolisten tcp 3> "$work/display" > "$work/xvfb.log" 2>&1 &
xvfb=$!
tries=0
while [ ! -s "$work/display" ]; do
  tries=$((tries + 1))
  [ "$tries" -le 100 ] || { echo "hold_file_check: Xvfb did not start" >&2; exit 1; }
  sleep 0.1
done
DISPLAY=:$(cat "$work/display")
THOX_DESKDIVE_ETC=$work/etc
THOX_DESKDIVE_BIN=$bin
THOX_DESKDIVE_HOLD_EVERY=1
export DISPLAY THOX_DESKDIVE_ETC THOX_DESKDIVE_BIN THOX_DESKDIVE_HOLD_EVERY
hold=$work/run/agent.hold
failed=0
report() {
  if [ "$2" = ok ]; then
    printf 'PASS  %s\n' "$1"
  else
    printf 'FAIL  %s  (%s)\n' "$1" "$2"
    failed=1
  fi
}
mtime() { stat -c %Y "$1" 2>/dev/null || echo 0; }

(sleep 2) | sh "$wrapper" mcp > /dev/null 2>&1 || true
[ -e "$hold" ] && report "H1 No setting, no hold file" "a hold file appeared" || report "H1 No setting, no hold file" ok

printf 'THOX_DESKDIVE_HOLD=%s\n' "$hold" > "$work/etc/settings.env"
sh "$wrapper" doctor > /dev/null 2>&1 || true
[ -e "$hold" ] && report "H2 A command that holds no session leaves no hold file" "doctor created it" || report "H2 A command that holds no session leaves no hold file" ok

mkfifo "$work/in"
(exec 3> "$work/in"; sleep 5) &
feed=$!
sh "$wrapper" mcp < "$work/in" > /dev/null 2>&1 &
session=$!
sleep 1.5
first=$(mtime "$hold")
sleep 2.2
second=$(mtime "$hold")
[ "$first" -gt 0 ] && report "H3 A session creates the hold file" ok || report "H3 A session creates the hold file" "no file after 1.5 s"
[ "$second" -gt "$first" ] && report "H4 The file is refreshed while the session lives" ok || report "H4 The file is refreshed while the session lives" "$first then $second"
wait "$session" || true
feed=
after=$(mtime "$hold")
sleep 3.2
later=$(mtime "$hold")
[ "$later" -eq "$after" ] && report "H5 Refreshing stops when the session ends" ok || report "H5 Refreshing stops when the session ends" "still refreshed"

start=$(date +%s)
: | sh "$wrapper" mcp 2>/dev/null | cat > /dev/null
took=$(( $(date +%s) - start ))
[ "$took" -le 3 ] && report "H6 The protocol stream ends with the session" ok || report "H6 The protocol stream ends with the session" "reader waited ${took}s"

printf 'THOX_DESKDIVE_HOLD=relative/hold\n' > "$work/etc/settings.env"
code=0
: | sh "$wrapper" mcp > /dev/null 2>&1 || code=$?
[ "$code" -eq 64 ] && report "H7 A relative path is refused" ok || report "H7 A relative path is refused" "exit $code"

exit "$failed"
