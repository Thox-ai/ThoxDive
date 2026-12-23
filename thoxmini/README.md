# Ask THOXY

**Engineering preview. THOX.ai. Not run on a ThoxMini.**

Ask about one part of your desktop. A file dialog asks whether to replace a
spreadsheet: take one picture of the screen, crop it to that dialog, check which
workstation will receive it, approve one send, and read a text suggestion. The
model returns text. You decide what to click. Nothing here moves the pointer,
presses a key or watches the screen in the background.

Ask THOXY is built for ThoxOS Desk on ThoxMini v100, a small-memory device, which
is why it has its own small capture program instead of the full agent in this
repository. The two layers of this repository are separate:

| Layer | Folder | What it is for |
|---|---|---|
| Agent control | `thox/` | An AI agent operates a streamed ThoxOS desktop while a person watches |
| Ask THOXY | `thoxmini/` | A person asks about a picture of their own screen. No agent, no control |

![Ask THOXY with a file dialog selected and the rest of the desktop shaded](../docs/previews/ask-thoxy-01-select.png)

*Crop to the one dialog. Recorded on a build host with a test desktop.*

## What is in this source, and what a device build adds

This source is complete enough to build, test and run end to end on one
machine. Three things belong to a device image and are not here:

| Not in this source | What you see instead |
|---|---|
| The device link: the addresses of the device's own USB network | `app/guide_link.py` and `host/guide_link.py` name none, so pairing works on loopback only |
| The Desk client that opens Files and the Text editor | The two launch buttons are not shown |
| The MeshStack directory check | A pairing file that asks for it is refused, and `--mesh` is refused |

Each is a file a device build places beside the others. Nothing is switched off
by a flag: without the file, the feature is absent and the code fails closed.
[IMPORT.md](IMPORT.md) lists every file, where it came from and what changed.

## How it works

1. **Capture.** `thoxmini-capture` is a small Rust program built from this
   repository with the `thoxmini` feature. It takes one picture of a single X11
   display, refuses a display larger than 1920 x 1080 before allocating, and
   returns a JPEG that fits 1024 x 640. It starts no daemon, enables no input
   and opens no model connection.
2. **Review.** The Tk app (`app/desk_guide.py`) hides for two seconds, shows the
   picture, and lets you crop it. An unfinished crop blocks sending.
3. **Pair.** The workstation bridge (`host/guide_host.py`) writes a pairing
   file: an address, a model name, a one-day certificate and a token. The app
   checks the certificate and the model without sending a question or a
   picture.
4. **Approve.** A dialog shows the exact picture, question, model and address.
   Cancel has focus. Send once approves that one request. A changed picture,
   question or destination needs a new approval.
5. **Answer.** The workstation's local vision model replies in text. The app
   shows it as a suggestion.

## Run the walkthrough on one machine

From the repository root, on Linux with Rust, Python 3.11 or newer with Tk, and
Xvfb. These are the commands that were run for this import.

```sh
cargo build --locked --no-default-features --features thoxmini --bin thoxmini-capture
xvfb-run -a -s "-screen 0 1280x800x24" env -u WAYLAND_DISPLAY XDG_SESSION_TYPE=x11 \
  python3 -B thoxmini/verify_desktop.py --synthetic-display --helper target/debug/thoxmini-capture
```

It draws a test desktop, captures it with the real helper, crops, pairs with a
fixture workstation on loopback over TLS, sends once and shows the reply. It
prints three `Passed` lines. Add `--screens <folder>` to keep the nine screens,
`--swap` to move the button, `--small` for the compact window. The reply is a
fixture; `--model <tag>` uses a vision model you already run locally through
Ollama instead. Never point it at a personal desktop.

## Tests

```sh
cargo test --locked --no-default-features --features thoxmini --bin thoxmini-capture
python3 -B -W error -m unittest discover -s thoxmini/app
python3 -B -W error -m unittest discover -s thoxmini/host
python3 -B -W error -m unittest discover -s thoxmini/integration
```

3 helper tests and 44 Python tests (27, 10 and 7). The Python tests need a
display for Tk; run them under `xvfb-run -a` on a machine without one.

## Build the helper for a device

`./thoxmini/build.sh` cross-builds `thoxmini-capture` for 64-bit ARM Linux and
places it at `thoxmini/app/thoxmini-capture`, which is ignored by Git. It needs
the `aarch64-unknown-linux-gnu` Rust target and a matching cross linker.
`./thoxmini/start --check` then reports the display geometry without reading a
pixel, and `./thoxmini/start` opens the app. `start` was not run for this
import: it requires `/usr/bin/python3` with Tk, which the build host lacks.

## What leaves the device

Only the picture and question you approve, to the one workstation in the
pairing file, over a connection pinned to that file's certificate. Anything
inside the crop is visible to the workstation. Anyone already watching a shared
desktop may see more than the crop. Stop waiting hides a late answer; it cannot
recall a picture already sent. The app keeps no screenshot or question history.

## Model

No model is bundled. THOX names **ThoxDecide-3B** for this feature
(`ollama pull thox-ai/thoxdecide-3b`, about 3.7 GB, LFM Open License v1.0). The
workstation's operator still names the model when starting the bridge, and the
bridge refuses one that cannot read images. Twelve real runs with ThoxDecide-3B
on four test dialogs are recorded in
[thox/VALIDATION.md](../thox/VALIDATION.md). The earlier trials in
[VALIDATION.md](VALIDATION.md) used a third-party model as a stand-in, and
screens from those are not published here.

## More

[Workstation bridge](host/README.md) · [Desktop shortcuts](integration/README.md) ·
[Validation record](VALIDATION.md) · [Import record](IMPORT.md) ·
[Artwork provenance](app/brand/PROVENANCE.md)

Ask THOXY files carry `SPDX-License-Identifier: MIT`. The helper links this
repository's library, which is MIT OR Apache-2.0. THOX.ai marks are not licensed
by either.
