# Ask THOXY: engineering record

**22 December 2026. Engineering preview. Nothing here ran on a ThoxMini.**

This is the record of the THOX runtime that built Ask THOXY (it commits as
Sadie Weaving (AI)), reworded for publication. Links to private repositories,
device addresses and pictures that show a third-party model were taken out;
the figures and the limits are that runtime's own. What was re-run
independently for this repository is in [thox/VALIDATION.md](../thox/VALIDATION.md).

Where things ran: the ARM64 helper under Cortex-A53 user-mode emulation; the
app, the test display, the Desk service fixture, the workstation bridge and the
model on a Linux x86-64 test host. No board, no USB cable, no deployment.

## Why a separate program

- The general agent in this repository can attach a full session: model
  routing, speech, actions, desktop ownership, confirm overlays, recording and
  memory, each with its own lifecycle. A configuration file alone would leave
  those paths available on the device.
- `thoxmini/capture.rs` calls the library's X11 backend for one passive
  observation. An opt-in pixel guard in `src/desktop/x11.rs` checks geometry
  before shared memory is allocated and checks the request again at capture.
  The general constructor keeps upstream behaviour. The picture never passes
  through the agent's daemon or its frame history.
- The app is Python Tk. It and the helper exchange frame data through pipes.
  Anyone who can already see the desktop, including a remote viewer, still can.
  A resized preview can hide fine detail that the sent picture contains.
- The bridge accepts one authenticated question and picture per request,
  probes the local model for vision support, and asks for text without
  streaming. It does not interpret tool calls. Guidance can be wrong.
- There is no autonomous pointer, keyboard, terminal, audio or continuous
  monitoring in this layer.

## Results recorded by that runtime

| Evidence | Result | Limit |
|---|---|---|
| ARM64 release helper | 1,315,952 bytes, stripped, links the C library, the maths library and libgcc. Needs glibc 2.34 or newer | The binary is not in this repository; build it with `build.sh` |
| Helper unit tests | 3 passed: local display rule, selected pixels only, invalid crops refused | |
| Selected upstream suites with the `thoxmini` feature | 313 passed: authority 24, contracts 52, control 166, safety 25, verification 31, desktop 15 | Targeted suites, not the whole upstream suite |
| Python unit suites, version 0.2.0 | 50 passed: 33 app, 10 bridge, 7 shortcut installer ([app](evidence/v0.2/unit-app.txt), [bridge](evidence/v0.2/unit-host.txt), [installer](evidence/v0.2/unit-integration.txt)) | The published source has 44, because the Desk client and MeshStack tests left with their code. See [IMPORT.md](IMPORT.md) |
| Interface replay | 40 simulated checks passed twice with identical traces, Tk 8.6.16, Python 3.13.5, 1280 x 800 | Synthetic frames, recipient and failures. The trace pins the original files and is not published |
| Display rules | 1280 x 800 becomes 1024 x 640, 1920 x 1080 becomes 1024 x 576, 2560 x 1440 is refused ([record](evidence/display-checks.txt)) | Emulation on blank displays. No device memory figure |
| Selection and consent | Keyboard and pointer crop, pending selection, invalid drag, resize, changed frame, question or recipient, cancelled confirmation. Four appearance modes | Virtual display. Readability over a remote viewer and user comprehension are open |
| Recovery | Draft and crop survive an unavailable workstation. Rechecking sends no picture. Expiry, changed pairing, uncertain delivery and late replies exercised | Simulated transitions. A lost reply cannot prove the workstation did not receive the picture |
| Shortcut installer | Both user entries pass `desktop-file-validate`; the menu keeps every previous item; undo restores the original profile | No persistent install. A real desktop session is open |

## Trials with a real model

A local Ollama service on the x86-64 test host ran a third-party 2B vision
model, `qwen3-vl:2b`, as a stand-in, with hosted inference disabled. THOX had
not chosen the model for this feature when these trials ran. It has since named
ThoxDecide-3B; those runs are in [thox/VALIDATION.md](../thox/VALIDATION.md).
Operator choices were scripted. The
question did not ask for colour.

| Test dialog, 716 x 408 | Reply | Request time, model load included |
|---|---|---|
| Files conflict, Keep both at the right | [Keep both, lower right](evidence/v0.2/files-blue-right.txt) | 56.63 s |
| Files conflict, Keep both at the left | [Keep both, left](evidence/v0.2/files-green-left.txt) | 1 min 0 s |
| Note dialog, Save at the right (0.1.0) | [Correct label, colour and side](evidence/blue-right.txt) | 50.19 s |
| Note dialog, Save at the left (0.1.0) | [Correct label, colour and side](evidence/green-left.txt) | 53.45 s |

[Server log lines](evidence/v0.2/chat-timings.txt) give the two 0.2.0 request
times. Four cases show the path works. They do not establish accuracy in
general, speed on a workstation of your own, or anything on a ThoxMini. A
second model that reported vision support returned an empty answer on the first
test dialog and was rejected: a capability flag alone is not enough. The
pictures of the app from these trials are withheld until the run is repeated
with a THOX model.

## Next physical checks

1. **Device.** Board, clock, memory and the active X11 session. Total memory,
   swap pressure, heat, responsiveness and picture quality before, during and
   after repeated captures with the device's other services running. That the
   picture is cleared on discard.
2. **Desk launches.** With a device build's Desk client: the intended window
   opens exactly once, Cancel launches nothing, the local sign-in is ended.
3. **Workstation link.** A real USB link, the source address rule, certificate
   rotation, cable removal, stale pairing files, consent, and no unintended
   outbound traffic. Synthetic data until verified.
4. **Shortcuts.** The menu on a real user profile and clean removal.
5. **Desktop control stays a separate qualification.** It needs verified
   physical input, exclusive ownership, step confirmation and a stop that works
   on the target. See the agent layer's record: on a desktop shared by x11vnc a
   person at the stream cannot stop an agent.
