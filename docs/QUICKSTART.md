# Quick start

From a fresh checkout to a passing diagnostic on the device's desktop.

**Read this first.** Every command on this page was run on 2026-12-22, on a
build host (x86_64, Ubuntu 24.04). The device steps were run there as the
desktop's own unprivileged user, against the ThoxOS Desktop Mini session on a
virtual display. None of it has been run on a ThoxMini yet. The ARM64 binary was
run under CPU emulation with the Ubuntu 22.04 arm64 C library.

## 1. Build the ARM64 binary

On any Linux machine with Rust:

```sh
rustup target add aarch64-unknown-linux-gnu
pip install ziglang
cargo install --locked cargo-zigbuild
sh thox/build/build-aarch64.sh
```

On a system whose Python is managed by the distribution (Ubuntu 23.04 and
later), install `ziglang` in a virtual environment, or add
`--break-system-packages` as was done on the build host.

It ends with:

```
check-glibc: 64-bit aarch64; needs glibc versions 2.17, 2.18, 2.25, 2.27, 2.28, 2.29, 2.30, 2.32, 2.33, 2.34, 2.35
check-glibc: newest needed 2.35, ceiling 2.35
check-glibc: ok
build-aarch64: wrote thox/build/out/deskdive
```

The result is `thox/build/out/deskdive` with `deskdive.sha256` beside it. The
build took about eight minutes on two cores.

Why not upstream's prebuilt ARM64 archive: it needs glibc 2.39. Ubuntu 22.04
has 2.35, so that binary stops in the loader before it starts.

## 2. Install on the device

Copy the checkout (with `thox/build/out/`) to the device, then:

```sh
sudo sh thox/thoxmini-desk/install.sh --binary thox/build/out/deskdive
```

It lists every file it writes and ends with:

```
install: deskdive 0.4.2 is installed.
install: next, with the desktop running: thox-deskdive doctor
```

It starts no service and opens no port.

## 3. Check it

Start the desktop from the device's Desktop page, then on the device:

```sh
thox-deskdive doctor
```

Nineteen lines, each starting with `[ok]`. The one to look for:

```
[ok] X11 remote viewer input TigerVNC pointer, TigerVNC keyboard: counted as external input. Never approves Confirm; pauses automation only when interrupt_on_external_input = true.
```

## 4. Run the acceptance checks

These play both the agent and the person at the stream against the device's own
desktop. Run them as the desktop's user. `<display>` is the stream's X display
number and `<stream-socket>` is the display server's RFB socket.

```sh
python3 thox/validation/validate.py \
  --binary /usr/lib/thox/deskdive/deskdive \
  --wrapper /usr/local/bin/thox-deskdive \
  --attach-display <display> --rfb-socket <stream-socket> \
  --out /tmp/deskdive-validation --on-device --label "ThoxMini, <image version>"
```

Thirteen lines of `PASS`, then `13 passed, 0 failed, 0 skipped`. The report is
`/tmp/deskdive-validation/report.json`. Pass `--on-device` only on a real
ThoxMini: it is written into the report.

It needs `xdotool` and `x11-utils` on the device. The checks move the pointer
and raise review cards on the live desktop for about two minutes, so run them
when nobody else is using it.

## 5. Connect an agent

Configure your MCP client to start:

```sh
thox-deskdive mcp
```

What the agent can do, and what you will see, is in the
[user guide](USER_GUIDE.md).

## Trying it without a device

On a Linux machine with TigerVNC installed (`tigervnc-standalone-server`,
`xdotool`, `x11-utils`):

```sh
cargo build --locked
python3 thox/validation/validate.py --binary target/debug/deskdive
```

This starts a throwaway virtual display, runs the checks and removes the
display. The installed-command check is skipped, so it ends with
`12 passed, 0 failed, 1 skipped`.

## Ask THOXY on one machine

Ask THOXY is the second layer of this repository: a person asks about a picture
of their own screen. This runs its whole flow on a test display, with the real
capture program and a fixture in place of the workstation's model. Run on the
build host on 2026-12-22, with Python 3.12.3 and Tk 8.6.14. Needs Python 3.11 or
newer with Tk, and Xvfb.

```sh
cargo build --locked --no-default-features --features thoxmini --bin thoxmini-capture
xvfb-run -a -s "-screen 0 1280x800x24" env -u WAYLAND_DISPLAY XDG_SESSION_TYPE=x11 \
  python3 -B thoxmini/verify_desktop.py --synthetic-display --helper target/debug/thoxmini-capture
```

It ends with:

```
Passed preview, crop, consent, TLS and reply rendering.
Model fixture:vision Image 716 408 Reply 'Fixture reply.'
Passed simulated launch, disconnect and discard.
```

To see a real reply, pull THOX's model into a local Ollama service and name it.
Run on the build host on 2026-12-22 with Ollama 0.40.25. The pull is about
3.7 GB, and the first request took about 40 s on two CPU cores.

```sh
ollama pull thox-ai/thoxdecide-3b
xvfb-run -a -s "-screen 0 1280x800x24" env -u WAYLAND_DISPLAY XDG_SESSION_TYPE=x11 \
  python3 -B thoxmini/verify_desktop.py --synthetic-display --files \
  --model thox-ai/thoxdecide-3b --helper target/debug/thoxmini-capture
```

It ended with:

```
Expected blue Keep both on the right
Inspect the text for accuracy. A transport pass only proves delivery.
Passed preview, crop, consent, TLS and reply rendering.
Model thox-ai/thoxdecide-3b Image 716 408 Reply 'Keep both is located at the bottom right of the dialog; Replace is at the bottom left.'
Passed simulated launch, disconnect and discard.
```

The steps on a device, and what a device build adds to this source, are in
[thoxmini/README.md](../thoxmini/README.md). They have not been run on a
ThoxMini.

## Remove it

```sh
sudo sh thox/thoxmini-desk/install.sh --uninstall
```
