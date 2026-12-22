# Validation: ThoxOSDive

Every claim about ThoxOSDive is limited to what this file records. A row marked "Not run" is not a claim.

Evidence classes: **Run** (executed, result observed), **Stand-in** (executed against a scripted substitute, proves plumbing only), **Read** (established by reading source or a published page), **Not run**.

## Recorded results (2026-12-22, Linux x86_64 cloud workspace, Rust 1.97, 2 CPU cores, no GPU)

| ID | Check | Class | Result |
|---|---|---|---|
| V1 | `cargo check --tests --locked` on the fork point, before any change | Run | Pass |
| V2 | `cargo check --tests --locked` with the change | Run | Pass, no warnings |
| V3 | `cargo test --locked --lib sight` (7 unit tests: state line, clipping, hostile title, tool set, instructions, rejection) | Run | 7 passed |
| V4 | `cargo test --locked --test text_brain_suite` (9 tests, most against a local stand-in HTTP server: Ollama wire, OpenAI-compatible wire, pointer refusal, Guide mode without tools, default path unchanged, unsupported adapters, v1 config routing, config round trip, the shipped preset file) | Stand-in | 9 passed |
| V5 | Mutation: screenshot path forced back on, the wire tests rerun | Run | The 4 tests that assert no pixels failed as intended; source restored and rerun green |
| V6 | `deskdive --config deskdive.thox.toml config show --json` with the built binary | Run | Preset resolves: `vision: false`, brain `thox`, `step_confirm` |
| V7 | `bash scripts/thox/xvfb-session-check.sh`: one real `deskdive run` on a virtual X11 display (Xvfb, empty desktop) against the scripted stand-in | Stand-in | Pass: 2 model requests, no pixels, 5 tools offered, `key` reported `executed`, request bodies 2,733 and 3,109 bytes |
| V8 | Full suite, `cargo test --locked --no-fail-fast` | Run | 1,441 passed, 2 failed, 6 ignored. Both failures also fail on untouched upstream here. See "Full suite" below. |

## Full suite

`cargo test --locked --no-fail-fast` on the final source tree: 68 test binaries reported, **1,441 passed, 2 failed, 6 ignored**.

- `routing_suite` did not execute in that run because its binary was missing after an interrupted earlier build. Rerun on its own: 54 passed, 0 failed.
- The 2 failures are not caused by this change. Both were rerun on an untouched checkout of the fork point and fail there the same way in this workspace:

| Test | Failure | Cause |
|---|---|---|
| `recording::linux::tests::xvfb_short_clips_keep_their_duration` (lib) | Assertion in `src/recording/linux.rs` | Screen recording timing on this virtual display. Unrelated to the Brain. |
| `gemini_live_reports_dns_failure_without_private_details` (`models_brain_suite`) | Got `WebSocket proxy tunnel failed`, expected `DNS lookup failed for WebSocket endpoint` | This workspace reaches the network through a proxy, so a DNS failure surfaces as a proxy error. |

Neither has been checked on a machine without those constraints.

## Not run

| ID | Item | Why it matters |
|---|---|---|
| N1 | Any session with ThoxQwen3.8-2B-Reason or any other real model | Nothing here measures whether the model picks the right keys or finishes a task. V4 and V7 use scripted replies. |
| N2 | macOS | The change is in shared code, but no macOS build or session was made. |
| N3 | Windows | Same as N2. |
| N4 | Linux Wayland | V7 used X11 only. |
| N5 | A desktop with real windows | V7 ran on an empty virtual display, so the state line was `{"active_window":null}`. Titles, app names and `accepts_text` from a live window manager were exercised only in unit and stand-in tests. |
| N6 | Any THOX device (ThoxKey, ThoxMini, ThoxClip, ThoxAir) | No device run. Speed on a host CPU or a device board is unmeasured. |
| N7 | `step_confirm` with a person clicking Confirm | V7 used `standard` because nobody is present on a virtual display. |
| N8 | Release build (`cargo build --release`) and binary size | Only debug builds were made. |

## Read, not run

- DeskDive licence: `MIT OR Apache-2.0` in `Cargo.toml`, both texts in the repository root.
- The model page lists the model as text only with thinking and native tool calls, and gives the `:thoxkey` tag as Q8_0 with a 32,768 context for a host computer.
