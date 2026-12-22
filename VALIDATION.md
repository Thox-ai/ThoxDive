# Validation: ThoxOSDive

Every claim about ThoxOSDive is limited to what this file records. A row marked "Not run" is not a claim.

Evidence classes: **Run** (executed, result observed), **Live** (executed with the real model), **Stand-in** (executed against a scripted substitute, proves plumbing only), **Read** (established by reading source or a published page), **Not run**.

All results: 2026-12-22, Linux x86_64 cloud workspace, 2 CPU cores, no GPU, Rust 1.97.

## Headline

1. **The mechanism works end to end with the real model.** ThoxQwen3.8-2B-Reason on Ollama drove real sessions on an X11 display: no screenshot was sent, the model read the active window as text, its tool calls were executed by the control layer, and the browser changed as a result.
2. **The model completes few tasks.** On the scored set it passed 3 of 10 runs. It can type a note and open an address. It fails tasks that need steps in order and tasks that need a shortcut it does not know.
3. **No task-success claim is supported yet**, and none is supported on macOS, Windows or a THOX device.

## Build and plumbing

| ID | Check | Class | Result |
|---|---|---|---|
| V1 | `cargo check --tests --locked` on the fork point, before any change | Run | Pass |
| V2 | `cargo check --tests --locked` with the change | Run | Pass, no warnings |
| V3 | `cargo test --locked --lib sight` (state line, clipping, hostile title, tool set, instructions, refusal, argument repair, address schemes) | Run | 9 passed |
| V4 | `cargo test --locked --test text_brain_suite` (Ollama wire, OpenAI-compatible wire, pointer refusal, repaired semantic action, Guide mode without tools, default path unchanged, unsupported adapters, v1 config routing, config round trip, the shipped preset file) | Stand-in | 10 passed |
| V5 | Mutation: screenshot path forced back on, the wire tests rerun | Run | The 4 tests that assert no pixels failed as intended; source restored and rerun green |
| V6 | `deskdive --config deskdive.thox.toml config show --json` with the built binary | Run | Preset resolves: `vision: false`, brain `thox`, `step_confirm` |
| V7 | `bash scripts/thox/xvfb-session-check.sh`: one real `deskdive run` on an empty virtual X11 display against the scripted stand-in | Stand-in | Pass: 2 model requests, no pixels, 4 tools offered, `key` reported `executed`, request bodies 3070 and 3446 bytes |
| V8 | Full suite, `cargo test --locked --no-fail-fast`, final source tree | Run | 1,500 passed, 2 failed, 6 ignored across 71 test binaries. Both failures also fail on untouched upstream here. See "Full suite" below. |
| V9 | Fresh clone of the pushed repository at `fa1b8f0`, quick start Parts 1 and 2 run as written (harness ports changed to avoid services already running) | Run | Pass: build, 9 and 10 tests, preset resolves, session check passes, harness smoke run 2 of 2 |

## Live sessions with ThoxQwen3.8-2B-Reason

Setup: Ollama 0.40.25, `Thox-ai/thoxqwen3.8-2b-reason:thoxkey` (Q8_0, context 32,768, `think: false`), the shipped preset with `execution_mode = "standard"`, an X11 virtual display at 1280 x 800 with one test browser window, and a local notes page. The harness is in `scripts/thox/live/`. Every request and reply was recorded by an audit tap. The raw scored results are in [docs/evidence/2026-12-22-live-sessions.json](docs/evidence/2026-12-22-live-sessions.json).

`standard` was used because a virtual display has nobody to click Confirm, and injected input cannot approve the card. `xdg-open`, which the workspace lacked, was supplied by a short script that hands the URL to the running browser.

| ID | Check | Class | Result |
|---|---|---|---|
| L1 | Model pulled and inspected | Live | Capabilities `completion, tools, thinking`. No vision. 1.9B, Q8_0. |
| L2 | Wire with the real model | Live | Native `tool_calls` parsed and executed. First request 919 to 942 prompt tokens. No image in any request. |
| L3 | Speed on 2 CPU cores | Live | 11.4 s per model turn on average across 28 turns, about 6.5 output tokens per second. Not a device measurement. |
| L4 | Screen state from a real window | Live | Titles and app name reported, for example `{"active_window":{"app":"Chromium-browser","title":"Field notes - ..."}}`. `accepts_text` was not reported on this backend. |
| L5 | `step_confirm` card | Live | With the shipped preset the model proposed typing a note and the Confirm card appeared: "Type (21 chars)", the text, Cancel, Confirm, and a countdown that cancelled it. Nobody clicked it. Screenshot in `docs/previews/confirm-card.png`. |
| L6 | Scored task set, final build, 2 runs per task | Live | **3 of 10 passed.** Table below. |
| L7 | Same task set on the build before the address repair | Live | 1 of 10 passed. 49 `open_url` calls failed only because the address had no scheme. |
| L8 | Harness smoke runs from the repository copy, final build, two separate times | Live | 2 of 2 passed each time (type a note, go to an address). Not part of the scored set. |

Scored set, final build. Each run is scored from the browser's own state, not from what the agent said.

| Task | Prompt | Passed | Model turns | Seconds | What went wrong when it failed |
|---|---|---|---|---|---|
| K1 | Open a new browser tab. | 0 of 2 | 4, 1 | 41.5, 12.0 | Pressed Ctrl+L three times then Enter; pressed Ctrl+Tab. Never Ctrl+T. |
| K2 | Go to 127.0.0.1:8080/notes.html in this browser. | 2 of 2 | 4, 4 | 54.4, 42.7 | Passed through `open_url`, then made needless extra calls. |
| K3 | Type this note: Pressure test at 3 pm | 1 of 2 | 3, 1 | 33.4, 9.5 | Typed the text twice in one run. |
| K4 | Open the browser history page. | 0 of 2 | 4, 3 | 52.0, 60.7 | Invented a web address for history; never Ctrl+H. |
| K5 | Open 127.0.0.1:8080/notes.html and then type this note: Valve 4 replaced | 0 of 2 | 2, 2 | 32.7, 21.6 | Opened the page both times, then pressed a shortcut and did not type. |

Reading these numbers:

- Ten runs is a small sample. The pass counts show direction, not a rate.
- The instructions and the argument repair were changed after watching earlier failures, then the set was rerun. The tasks themselves were fixed before the first run and were not tuned.
- The address-bar route (Ctrl+L, type, Enter), which the instructions spell out, was never completed in order in any run.

## Full suite

`cargo test --locked --no-fail-fast` on the final source tree: 71 test binaries reported, **1,500 passed, 2 failed, 6 ignored**.

The 2 failures are not caused by this change. Both were rerun on an untouched checkout of the fork point and fail there the same way in this workspace:

| Test | Failure | Cause |
|---|---|---|
| `recording::linux::tests::xvfb_short_clips_keep_their_duration` (lib) | Assertion in `src/recording/linux.rs` | Screen recording timing on this virtual display. Unrelated to the Brain. |
| `gemini_live_reports_dns_failure_without_private_details` (`models_brain_suite`) | Got `WebSocket proxy tunnel failed`, expected `DNS lookup failed for WebSocket endpoint` | This workspace reaches the network through a proxy, so a DNS failure surfaces as a proxy error. |

Neither has been checked on a machine without those constraints.

## Not run

| ID | Item | Why it matters |
|---|---|---|
| N1 | macOS | No macOS build or session. |
| N2 | Windows | No Windows build or session. |
| N3 | Linux Wayland, and a Linux desktop with a window manager | Live sessions used a bare X11 display with one browser window. |
| N4 | A person completing a `step_confirm` session | The card was observed (L5). Nobody clicked through one. |
| N5 | Any THOX device (ThoxKey host, ThoxMini, ThoxClip, ThoxAir) | No device run. L3 is a cloud CPU figure. |
| N6 | `thinking = true` in live sessions | Only a five-sample probe of first moves. |
| N7 | `launch_app`, `focus_window` and `clipboard_paste` with the real model | The scored tasks used one browser window. |
| N8 | Release build (`cargo build --release`) and binary size | Only debug builds were made. |
| N9 | The OpenAI-compatible wire with a real model | Stand-in only (V4). |

## Read, not run

- DeskDive licence: `MIT OR Apache-2.0` in `Cargo.toml`, both texts in the repository root.
- The model page gives the `:thoxkey` tag as Q8_0 with a 32,768 context for a host computer; L1 matches it.
