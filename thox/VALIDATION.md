# Validation

What was checked, where it ran, and what has not been checked. Dated
2026-12-22. Base: upstream `main` at `c170234` (four commits after `v0.4.2`).

**Nothing here ran on a ThoxMini.** Results are from a build host (x86_64,
Ubuntu 24.04, two shared cores) and from CPU emulation. They show that the
software does what it says on the kind of display a ThoxMini streams. They are
not device results, and no speed, memory or frame figure is given anywhere in
this repository.

## Results

| What | Where it ran | Result |
|---|---|---|
| Format check (`cargo fmt --all --check`) | Build host | Clean |
| Lints (`cargo clippy --locked --all-targets -- -D warnings`), default and `wayland` features | Build host | Clean, both |
| Unit tests for the viewer rule (`tests/thox_remote_viewer_suite.rs`) | Build host | 5 passed |
| Upstream test suite (`xvfb-run -a cargo test --locked`) | Build host | 1486 passed, 2 failed, 6 ignored. Both failures come from the build host, not the fork: see below |
| Acceptance checks, throwaway TigerVNC display | Build host, native debug build, unprivileged user | 13 passed |
| Acceptance checks, ThoxOS Desktop Mini session, through the session's own stream socket | Build host, native debug build, the desktop's user | 13 passed |
| ARM64 release binary: newest glibc it needs | Read from the binary | 2.35 |
| ARM64 release binary starts | Emulated Cortex-A55 and Cortex-A76, Ubuntu 22.04 arm64 C library | Prints its version on both |
| ARM64 release binary diagnostic against the ThoxOS Desktop Mini session | Emulated Cortex-A76 | 19 of 19 rows ok |
| Acceptance checks on the ARM64 release binary | Emulated Cortex-A76, throwaway display | 12 passed, 1 skipped (it needs an installed command) |
| Installer: staged, installed, removed with `--purge`, wrong architecture refused | Build host | As designed |
| Hold file kept by the wrapper during a session (`thox/validation/hold_file_check.sh`) | Build host, private Xvfb display, unprivileged user | 7 passed |
| Acceptance checks on one X display shared by x11vnc 0.9.16 | Build host, native debug build, unprivileged user | **7 passed, 5 failed, 1 skipped. A negative result, kept on purpose:** see below |
| Shell scripts (`shellcheck -S warning`) | Build host | Clean |
| **Any of the above on a ThoxMini** | | **Not run** |

Display server on the build host: TigerVNC 1.13.1. Emulator: qemu-user 8.2.2.
x11vnc 0.9.16 and Xvfb for the shared-session run.
Toolchain: Rust 1.97.0, zig 0.17.1 through cargo-zigbuild 0.25.1.

## The thirteen acceptance checks

`thox/validation/validate.py` plays the agent (over MCP) and the person at the
stream (over the display server's own socket) against one display.

| Id | What it establishes | How it is known |
|---|---|---|
| C01 | The stream is a Unix socket and no TCP port is listening for it | Socket type, and the kernel's listening table |
| C02 | The diagnostic passes with the shipped profile and reports viewers as external | `doctor --json` |
| C03 | The installed command brings the profile and the rule without help | `thox-deskdive doctor --json`, started with no DeskDive variables |
| C04 | The agent gets six tools and a picture of the whole screen | Tool list, JPEG header, reported bounds |
| C05 | An agent move lands on the requested pixel | Pointer position read back from the X server |
| C06 | A person at the stream pauses the agent, and the agent cannot resume | Session state after stream input during an action |
| C07 | Without the opt-in, stream input does not pause the agent | Same input, opt-in off: the action completes |
| C08 | Control: with upstream's default, a stream click on Confirm approves | The reviewed click runs; pointer ends on the target |
| C09 | With the external rule, the same click does not approve | The reviewed click does not run; pointer stays on the button |
| C10 | With the shipped profile, a stream click does not approve | Same |
| C11 | Automation input never approves its own action | An XTEST click on Confirm, under upstream's default |
| C12 | Baseline: upstream's default still pauses on stream input | Pause cause `physical_takeover` |
| C13 | Escape twice from the stream stops the agent | Session state `terminated` |

C08 is there so that C09 to C11 cannot pass by accident. It did its job once
already: the first version of the harness clicked inside the card's 250 ms
guard, every refusal check passed for the wrong reason, and C08 failed.

## Evidence

In `thox/validation/evidence/`, one report per run, written by the harness and
not edited:

| File | Run |
|---|---|
| `2026-12-22-build-host-throwaway-display.json` | Native debug build, throwaway display |
| `2026-12-22-build-host-thoxos-desktop-mini.json` | Native debug build, ThoxOS Desktop Mini session |
| `2026-12-22-arm64-emulated.json` | ARM64 release binary under emulation. The recorded SHA-256 is the ARM64 binary's. |
| `2026-12-22-arm64-emulated-doctor.json` | The ARM64 binary's diagnostic against the ThoxOS Desktop Mini session |
| `2026-12-22-build-host-x11vnc-shared-session.json` | Native debug build attached to one X display shared by x11vnc. Five checks fail; that is the finding. |

Every report records `on_a_thoxmini: false`. The seven pictures in
`docs/previews/` come from the second run's setup.

## A session shared by x11vnc is out of scope

The viewer rule was built for a desktop the device streams through TigerVNC,
where a person at the stream arrives as their own input devices. Some desktops
are shared differently: one X display, with x11vnc relaying a browser viewer's
input. There the viewer's input enters through the X server's test-input
devices, the same door the agent's own input uses, so the binary cannot tell
the two apart.

Measured on the build host on 2026-12-22 (Xvfb stands in for the display
server, x11vnc 0.9.16, the shipped profile):

| Check | Result on this kind of session |
|---|---|
| C02 diagnostic | Fails, as designed: the rule is set and no viewer device is recognized |
| C06 a person at the stream pauses the agent | **Fails.** The action runs to completion |
| C13 Escape twice from the stream stops the agent | **Fails.** The action runs to completion |
| C08, C12 upstream's default behaviour | Stream input neither approves nor pauses, with or without the rule |
| C09 to C11 nothing from the stream approves | Pass |

What it means: on such a session a person who only has the stream cannot pause,
stop or approve an agent. Nothing from the stream can approve either, so the
unsafe direction stays closed, but the person has no brake. **Do not offer agent
control on a session shared this way unless someone is at a physical keyboard
and mouse.** The diagnostic refuses to pass there, which is how a device finds
out before an agent does. Not measured: a real display server with physical
input devices attached, and any board.

## Ask THOXY (`thoxmini/`)

Ask THOXY was built and first checked by a separate THOX runtime; its own
record is [thoxmini/VALIDATION.md](../thoxmini/VALIDATION.md). This section is
what was run independently for this repository on 2026-12-22, on the build host
(x86_64, Python 3.12.3, Tk 8.6.14). Nothing ran on a ThoxMini.

| What | Result |
|---|---|
| Source as published: helper unit tests (`--features thoxmini`) | 3 passed |
| Source as published: Python tests | 44 passed: 27 app, 10 bridge, 7 shortcut installer |
| Source as published: end-to-end walkthrough (`thoxmini/verify_desktop.py`), default, `--swap`, `--small` | Passes in all three: real capture, crop, consent, TLS on loopback, reply, discard |
| Source as published: `cargo fmt`, clippy with `-D warnings` for the `thoxmini` feature | Clean |
| Source as published: the whole upstream test suite (`xvfb-run -a cargo test --locked`) | 1486 passed, 2 failed, 6 ignored. The same counts as before the import, and the same two build-host failures described below |
| Source as published with the left-out files put back and the branch's original test files | 50 passed, the branch's own count: 33, 10, 7 |
| Source as published, real model: the walkthrough against ThoxDecide-3B through the real bridge, four test dialogs, three runs each | 12 of 12 walkthroughs passed and 12 of 12 replies named the right button and place. Details below |
| Before import, on the branch as written: Python tests | 50 passed |
| Before import, on the branch as written: the 40-check interface replay | 40 passed; trace identical to the recorded one |
| Before import, on the branch merged with this fork: the six selected upstream suites | 313 passed |
| Before import: the shipped ARM64 helper, emulated Cortex-A53, Ubuntu 22.04 arm64 C library | `check` and `capture` work at 1280 x 800 and 1920 x 1080; 2560 x 1440 is refused. Needs glibc 2.34 |

Not re-run here: the Desk client against the Desk service, the shortcuts on a
real desktop session, and `./thoxmini/start` (it needs `/usr/bin/python3` with
Tk, which the build host lacks).

### The model: ThoxDecide-3B

Decision 20 names ThoxDecide-3B. The choice started from THOX's published
models that take a picture and run in Ollama, because the workstation bridge
speaks to Ollama and refuses a model without image input. Read from the Ollama
library on 2026-12-22:

| THOX model on the Ollama library | Size class | Outcome |
|---|---|---|
| `thoxdecide-3b` | 3B | **Chosen.** Built for ThoxMini and ThoxClip, small enough for a modest workstation, and correct in the runs below |
| `thox-pro-8b`, `thox-cluster-swift` | 8B | Not chosen. Larger and older; not run here |
| `thoxnova-12b-core`, `thoxnova-12b-agent` | 12B | Not chosen. Larger than this job needs; not run here |
| `thox-pro-14b`, `thox-pro-24b`, `thoxintel` | 14B to 27B | Not chosen. Too large for the workstation this feature assumes |
| `thoxheretic`, `thoxopen-vision-heretic` | 2B to 9B | Not chosen. Minimal-refusal builds are not for a guide that advises people |

Two more were looked at and set aside. ThoxLFM3-Vision-2B lists screen reading
as an intended use, but it is pre-release and Ollama cannot load it today.
ThoxQwen3.8-2B-Reason takes no picture.

The runs, on the build host (x86_64, two CPU cores, no GPU), 2026-12-22. The
official Ollama 0.40.25 served `thox-ai/thoxdecide-3b` on loopback; the weights
and the projector matched the SHA-256 values on THOX's model cards. Operator
choices were scripted and the model was already loaded.

| Test dialog, 716 x 408 | Reply, the same in all three runs | First request |
|---|---|---|
| Files conflict, Keep both at the right | "Keep both is located at the bottom right of the dialog; Replace is at the bottom left." | 40.2 s |
| Files conflict, Keep both at the left, green | "Keep both is located on the green button in the lower left; Replace is on the gray button in the lower right." | 42.6 s |
| Note dialog, Save at the right, blue | "Save button, blue, bottom right. Cancel button, gray, bottom left." | 37.2 s |
| Note dialog, Save at the left, green | "Save is green and located on the left; Cancel is grey and on the right." | 36.5 s |

The bridge allows 90 s. Repeat requests for the same dialog took 4 to 7 s
because the service kept the prompt in memory, so the repeats are not
independent samples. The model held 3,875 MB while loaded. The record is
[2026-12-22-build-host-ask-thoxy-thoxdecide-3b.json](validation/evidence/2026-12-22-build-host-ask-thoxy-thoxdecide-3b.json).

What this does not show: accuracy in general (four drawn dialogs is not a
benchmark), anything about a real desktop, or any speed on a THOX device.

## The two upstream test failures

Both were reproduced and traced to the build host.

| Test | Why it fails here | How that was shown |
|---|---|---|
| `gemini_live_reports_dns_failure_without_private_details` | The build host sends traffic through a proxy, so the failure it sees is a proxy failure, not the DNS failure the test expects | The test passes in this fork with the proxy variables removed |
| `recording::linux::tests::xvfb_short_clips_keep_their_duration` | Software video encoding on two shared cores cannot produce 1.4 s of 30 fps frames in time | The test fails the same way on unmodified upstream at `c170234` on the same host |

Neither touches a file this fork changes. On a machine without a proxy and with
free cores, `sh thox/check.sh` is expected to pass in full; that has not been
run.

## Claim limits

What is true now, and what replaces it. A row leaves when its right-hand side
is done and recorded here.

| Now | Replace with |
|---|---|
| Not run on a ThoxMini | The acceptance report from a board, `on_a_thoxmini: true`, 13 passed |
| Viewer device names observed on TigerVNC 1.13.1 only. A display server that names them differently would be counted as physical input. With the rule set, the diagnostic fails on such a display instead of passing quietly. | The diagnostic's viewer row `[ok]` on the device's own TigerVNC version |
| The ARM64 binary ran under emulation only | The same binary run on the board |
| No speed, memory or frame figures exist | Measurements on the board, with the board and image named |
| A review card cannot be approved on this edition, and it still says "Click Confirm physically" | A clear refusal, or an approval step outside the stream |
| A paused session cannot be resumed from the stream. The resume control is visible and does nothing. | A way for the person to hand control back that device software cannot forge |
| The device stops an unwatched desktop after its idle time, agent or no agent. The wrapper now keeps a hold file fresh during a session (seven checks pass on the build host). The device image's source now reads it, off by default and with a ceiling, and its own tests pass on a build host. No built image and no device has run it. | The device image honouring the hold file, with a ceiling, checked on a board |
| On one X display shared by x11vnc, a person at the stream cannot pause or stop the agent | A stop path that does not depend on input devices, or a plain statement that agent control is not offered on such sessions |
| An agent must run on the device | MCP carried through the device's authenticated front door |
| The overlay is upstream's design and wording | THOX design system and end-user wording |
| No model is bound; a brain on the device is untested | The local-engine example run end to end on a board |
| `hud_anchor` had no visible effect on the pill in MCP sessions | A cause, or a documented behaviour |
| The pictures in `docs/previews/` are build-host captures | Captures from a board |
| Ask THOXY has not run on a ThoxMini. Its model, ThoxDecide-3B, has answered four drawn test dialogs on a build host and nothing else. This source pairs on loopback only | A run on a ThoxMini v100 with a device build's link, ThoxDecide-3B answering real desktop content, and the five physical checks in `thoxmini/VALIDATION.md` |
| The review card is a guardrail for a cooperative agent, not a sandbox | Stays true. It is a property of the design, stated in the user guide. |
