# ThoxDive validation

Use the results for the build and environment listed in each section. A task can reach the right browser state while the engine still lacks evidence to continue.

Evidence classes: **Run** (executed, result observed), **Live** (executed with the real model), **Stand-in** (executed against a scripted substitute, proves plumbing only), **Read** (established by reading source or a published page), **Not run**.

## Internal build v0.4.2-thox.2 (2026-12-29)

| ID | Check | Class | Result |
|---|---|---|---|
| T21 | Full Rust suite, Linux x86_64, `cargo test --locked --no-fail-fast` at `c3b06e1` | Run | 73 test targets: **1,558 passed, 2 failed, 8 ignored**. The two failures (`xvfb_short_clips_keep_their_duration`, `gemini_live_reports_dns_failure_without_private_details`) are the ones that fail on untouched upstream here. Clippy with warnings denied and formatting are clean. 24 ThoxMind companion tests pass. |
| T22 | `doctor` model check | Run | Test server: missing model, no tool support, text-only model with screenshots on, and the correct setup each give the expected line. Real Ollama on Linux: `installed, text only`. Real Mac: reported the ThoxKey model as not pulled, with the `ollama pull` command. |
| T23 | Release builds with `scripts/thox/release/build.sh` | Run | Five archives. macOS Apple silicon and Intel: signed by THOX AI LLC, notarized (Accepted), `spctl` accepted, both start. The first Intel build passed signing and notarization but stopped in `dyld` on a missing Swift library; fixed in `build.rs`, and the script now starts each binary it can. Linux x86_64: starts, installed by `install.sh` with its checksum, `xvfb-session-check.sh` passes, ThoxDesk 0.2.1 connects in both modes. Linux ARM64 and Windows x64: built only. The Linux and Windows archives were built at `0745115`; later commits change macOS linking, scripts and documents only. |
| T24 | Eight browser tasks twice each, at the model's default temperature and at 0 | Live | **10 of 16 both times**, the same tasks passing as in T20. K5 still stops because the destination cannot be verified. K7 stopped at the Confirm card. K6 reached the delete card at the default and never did at 0, where the model answered in words instead. The presets therefore leave `temperature` unset. [Per-run evidence](docs/evidence/2026-12-29-temperature.json). |

Of the six runs that do not pass, four (K6 and K7 at the default temperature) are actions held for a physical click that no unattended run can give. Not run: any binary on Windows, the Linux ARM64 binary, a live desktop session on a Mac, a ThoxKey Dev or ThoxMini, and a person clicking Confirm.

## Guarded text requests (2026-12-27)

Linux x86_64, CPU only, Rust and Cargo 1.101.0, locked dependencies, debug information disabled for development and test profiles. The engine changes are in [8258745](https://github.com/Thox-ai/ThoxDive/commit/8258745d422482259bf065ece35f10089760d8d4), based on `afb04ff`. See [D-31 and D-32](DECISIONS.md) for compatibility decisions, [supported requests](docs/USER_GUIDE.md) and [developer checks](docs/DEVELOPMENT.md).

| ID | Check | Class | Result |
|---|---|---|---|
| T16 | Preset inspection with `thoxdive --config <file> config show --json` | Run | Root preset and all three named profiles load with `step_confirm`. The two text files are byte-identical and enable `grounded_steps`. Neither of the other profiles opts in. |
| T17 | Model contract and parser tests | Run | 34 selected library tests passed (`sight routines grounding missing_endpoint`). All 24 tests in `text_brain_suite` passed. Coverage includes exact text, changed URLs, tool batches, retries, uncertain results, new requests, Guide, dry run and screenshot compatibility. |
| T18 | `bash scripts/thox/xvfb-session-check.sh` | Stand-in | One request to `/api/chat`, only the address-bar routine offered, no image, one control result, local completion and a finished event. Private Xvfb display. The script temporarily selects standard mode. A separate simulated URL handler recorded one navigation with an uncertain result. The engine withheld the next text action and showed recovery instructions without echoing the note. |
| T19 | Repository checks | Run | Locked debug build, formatting, Clippy across all targets with warnings denied and 24 ThoxMind companion tests passed. Full Rust suite on a serial rerun had **1,485 passed, 50 failed, 8 ignored**. All 50 failures reproduced on the unchanged base. See the [test comparison](docs/evidence/2026-12-27-test-comparison.json). |
| T20 | [Eight browser tasks](scripts/thox/live/README.md) twice each | Live | **10 of 16** browser outcomes passed, compared with 8 of 16 in L10. ThoxQwen3.8-2B-Reason on Ollama 0.40.25. See the [per-run evidence](docs/evidence/2026-12-27-grounded-steps.json) for the model digest, browser version, timing and proposal details. |

### Test environment

The first complete run used two test threads with model inference in progress and had 1,484 passes, 51 failures and 8 ignored. Every failed case was then run individually by name on the candidate and an unchanged export of `afb04ff`. The image sizing test that exceeded its five-second deadline passed on both reruns. In both trees, 49 tests reported an operating-system permission error creating Unix sockets or starting the D-Bus fixture. The remaining test expected a DNS error and received a WebSocket proxy error. The serial full suite on the candidate reproduced that exact set. Totals count each test target’s final summary once, excluding nested child summaries. No test was disabled or changed to hide the host restrictions.

Run `cargo test --locked --no-fail-fast` on a host supporting Unix sockets and the expected DNS behavior before claiming a fully green suite. The final debug binary reports `thoxdive 0.4.2`. The source prerelease tag is unchanged.

### Browser outcomes

| Task | Dec 22 (L10) | Dec 27 | Observation on the guarded build |
|---|---:|---:|---|
| K1 · New tab | 2/2 | 2/2 | Two tabs after a single shortcut. |
| K2 · Open local notes | 2/2 | 2/2 | Chromium reached the requested address. The OS verifier lacked evidence, so ThoxDive reported an unconfirmed result. |
| K3 · Dictate a note | 0/2 | 2/2 | The field contained exactly “Pressure test at 3 pm”. No extra keys. |
| K4 · History | 2/2 | 2/2 | The history tab opened. |
| K5 · Navigate, then type | 0/2 | 0/2 | The address opened. Verification was inconclusive and neither run typed into the page. |
| K6 · Select and delete | 0/2 | 0/2 | One delete reached review. The second request in the other run exceeded the model deadline. Both retained the original note. |
| K7 · Close tab | 0/2 | 0/2 | Both requested physical approval. Both tabs stayed open. |
| K8 · Reload | 2/2 | 2/2 | The page load count reached exactly two. |

All ten passes used a single model request. None asked the model for another step after the control result. Across the full set, the engine attempted 18 HTTP requests. The audit tap recorded 17 completed exchanges, all without images. The timed-out request has no completed tap record. The two select-all results were each followed by the requested second proposal attempt. No review was approved.

**Recovery on the final build.** A [separate rerun](docs/evidence/2026-12-27-grounded-recovery.json) of K5 stopped at the same point and now explained how to continue. The harness independently checked the exact URL, active tab, document focus and empty textarea. A new request to type only “Valve 4 replaced” then produced the exact 16 characters in the same field with one model call. This two-request recovery is outside the original score. ThoxDive did not verify the browser destination itself.

The scored run used the development binary identified in the JSON. Subsequent edits added more specific guidance when a pending note is withheld, retained uncertain results across multi-action legacy batches, rejected incompatible direct realtime configurations and addressed compiler lints. These changes did not expand the guarded action set. The final focused tests cover these cases.

The fixed prompts are the same ones scored in L10. The engine now recognizes supported commands and offers one tool at a time. This measures the combined engine and model. It cannot measure how well the model alone generalizes to unseen requests. Runtime varied with host contention. No speed comparison is inferred.

The live harness changes only the provider endpoint to a loopback audit tap and the execution mode to `standard` in a temporary copy of the text preset. Each run uses a fresh Chromium profile, an authenticated virtual X11 display and synthetic data. The local URL handler passes only the test address to the isolated browser. The task prompt, browser scoring code and model parameters are unchanged. No injected input approves a review. The browser score comes from tab count, URL, field contents or load count, independent of the engine response.

No physical ThoxMini, ThoxKey delivery, human confirmation, Windows, Mac, installed desktop browser handler, new release or website deployment is covered by these checks.

### Earlier integration record

The December 22 Linux workspace used two CPU cores, no GPU and Rust 1.97 unless a row names another environment.

## ThoxDive: the five lanes together (2026-12-22)

This repository became ThoxDive when four more THOX forks were merged into the ThoxOSDive tree. This section is the evidence for the combined tree. Everything below it is the ThoxOSDive lane's own record, unchanged.

| ID | Check | Class | Result |
|---|---|---|---|
| T1 | Merge of ThoxMindDive `18dce07`, ttracx/DeskDive `2f13fb4`, ThoxBareDive `0d1f62d` and ThoxOSDeskDive `d7041db` onto ThoxOSDive `ff39141` | Run | No conflict in `src/`, `tests/` or `Cargo.*`. Conflicts were in THOX documents and one profile file only (D-22, D-23). |
| T2 | `cargo check --tests --locked` on the combined tree | Run | Pass, no warnings |
| T3 | `cargo test --locked --no-fail-fast` on the combined tree | Run | 73 test binaries: **1,532 passed, 2 failed, 8 ignored**. The 2 failures are the same two that fail on untouched upstream in this workspace (see Full suite below). |
| T4 | `cargo clippy --locked --all-targets` and `cargo fmt -- --check` | Run | No warnings, no formatting differences |
| T5 | Every profile loads: `deskdive.thox.toml`, `presets/thoxkey-text.toml`, `presets/thox-vision.toml`, `presets/thox-quality.toml` through `config show --json` | Run | All four resolve, each with `step_confirm` |
| T6 | `scripts/thox/xvfb-session-check.sh` with the combined binary | Stand-in | Pass |
| T7 | Fresh clone of `Thox-ai/ThoxDive` at `8627f38`: build, then `sight` and `routines` (24), `text_brain_suite` (14), `decision_wire_suite` (19, 2 ignored), `thox_remote_viewer_suite` (5), `mcp_suite` (34), profile load, session check | Run | All pass |
| T8 | The rename to `thoxdive` (D-24): `cargo check --tests --locked`, then `cargo test --locked --no-fail-fast` | Run | 73 test binaries: **1,532 passed, 2 failed, 8 ignored**, the same counts and the same 2 failures as before the rename |
| T9 | Renamed binary: `thoxdive --version`, `--help`, five profiles through `config show --json`, the session check, `cargo clippy --locked --all-targets`, `cargo fmt -- --check`, `cargo check --features thoxmini --bins` | Run | `thoxdive 0.4.2`, all profiles load, session check passes, no warnings, formatting clean after imports were re-sorted |
| T10 | The ThoxDesk companion (separate THOX repository, updated to drive this engine) against a `thoxdive` binary built here: its setup check, then a real MCP connection in guide mode and in review mode on a virtual display, then its host tests | Run | The setup check accepts the engine and sees `--thox-review`; both connections are accepted; 50 host tests pass. No ThoxKey Dev was connected and no model was running, so the companion's own guide check did not run. |
| T11 | Type-check for Windows (`x86_64-pc-windows-gnu`) and Mac (`aarch64-apple-darwin`) from this Linux workspace | Not run | Blocked before any THOX code: a dependency's build step needs a C cross-compiler and the Apple SDK, and neither is available here. The renamed Windows and Mac code paths remain unchecked (DQ-25). |
| T12 | Merge of ThoxMindDive `c4aa5ec` (D-26): `cargo fmt -- --check`, `cargo clippy --locked --all-targets -- -D warnings`, `cargo test --locked --no-fail-fast`, then `python3 -m unittest discover -s thoxmind` | Run | Formatting clean, no warnings. 73 test binaries: **1,537 passed, 2 failed, 8 ignored**: the same 2 failures as T3 and T8, and 5 more tests than T8 (4 in `decision_wire_suite` for `typed_text`, 1 in `safety_v04_suite` for the risk budget). Companion: 24 Python tests pass. The live check is T15. |
| T13 | Native Mac build at `03d0e57` on macOS 27.4, Apple silicon, cargo 1.100.0: `cargo build`, then `cargo test --no-run`, then the text-mode logic suites (`sight` and `routines` unit tests, `text_brain_suite`, `decision_wire_suite`), `thoxdive --version` and loading `presets/thoxkey-text.toml` | Run | The build and every test binary compile. 24 unit tests, 14 in `text_brain_suite` and 19 in `decision_wire_suite` pass (2 ignored). `thoxdive 0.4.2`. The profile loads. The full suite and any live session were not run on the Mac: they can open windows and send input on a desktop that is in use. This closes the Mac half of T11. Repeated at the tagged head `3ee0da6` after the second ThoxMindDive merge: the build and every test binary compile; `sight` 16 and `routines` 8, `text_brain_suite` 14, `decision_wire_suite` 23 (2 ignored) and `safety_v04_suite` 26 pass. |
| T14 | Seven recorded sessions (six requests, one of them twice) with the real model on the Linux virtual display, one fresh browser each, with `scripts/thox/live/record_scenes.sh`: go to a page, open a tab, reload, open history, open a tab under `step_confirm`, close a tab in standard mode | Run | Tab, reload and history finished correctly on the first take. The page request took two takes: in the first the model asked for `new_tab` twice, the repeat guard ended the turn and no page was open; the second take opened the page. Under `step_confirm` the card waited ten seconds for a physical click, nobody clicked and nothing changed. In standard mode the safety gate held Ctrl+w behind the same card and both tabs stayed open. In the page, reload and history sessions the model kept asking for steps for 40 seconds or more after the job was done, with no change on screen (DQ-28). Screens, cut video and captions: `docs/previews/sessions-2026-12-22/`. |
| T15 | The two ThoxMindDive changes merged at `c4aa5ec`, against a real ThoxMind daemon (v0.1.3, packed model) with a counting pass-through between engine and daemon: 7 typed entries with `typed_text` left at `read`, 2 with `withhold`, all with `decide_risk_budget_ms = 4000` in standard mode (DQ-27) | Live | `read`: the daemon received one request per entry; 5 entries were typed without review after answers of 2.26 to 3.42 s, three of them slower than the old 2.5 s cap; 2 went to review because the answer took longer than 4 s. `withhold`: the daemon received no request and both entries went to review in under half a second. One benign entry, a debug build, shared cores. Rows and scripts: `docs/evidence/2026-12-22-thoxmind-live/`. |

T10 and T13 to T15 record the companion connection, Mac build, Linux sessions and ThoxMind daemon checks for the builds named above. See DQ-23 for pending lane checks. Earlier fork-specific evidence is under [docs/lanes/](docs/lanes/).

> Commands recorded below this line were run before the rename and show the old command name `deskdive`. The binary is now `thoxdive`.

## Headline

1. **The mechanism works end to end with the real model.** ThoxQwen3.8-2B-Reason on Ollama drove real sessions on an X11 display: no screenshot was sent, the model read the active window as text, its tool calls were executed by the control layer, and the browser changed as a result.
2. **The model completes half the scored runs.** With named routines and the stop-on-repeat guard it passed 8 of 16 runs, and 6 of 10 on the original five tasks, up from 3 of 10. It opens a tab, an address and the history page, and reloads a page. It fails typing tasks and tasks with two steps.
3. **No task-success claim is supported yet**, and none is supported on macOS, Windows or a THOX device.
4. **The guarded click-review mode merged from the ThoxDesk lane builds and passes its tests here.** No client has driven it on a real desktop in this repository's records.

## Build and plumbing

| ID | Check | Class | Result |
|---|---|---|---|
| V1 | `cargo check --tests --locked` on the fork point, before any change | Run | Pass |
| V2 | `cargo check --tests --locked` with the change | Run | Pass, no warnings |
| V3 | `cargo test --locked --lib -- sight routines` (state line, clipping, hostile title, the offer, instructions, routine rewrites per OS, aliases, refusals, argument repair, address schemes, repeat detection, result hints) | Run | 24 passed |
| V4 | `cargo test --locked --test text_brain_suite` (Ollama wire, OpenAI-compatible wire, pointer refusal, repaired semantic action, Guide mode without tools, default path unchanged, unsupported adapters, v1 config routing, config round trip, the shipped preset file, a routine run as one chord, an address routine, an unknown routine refused, the turn ended on a repeat) | Stand-in | 14 passed |
| V5 | Mutation: screenshot path forced back on, the wire tests rerun | Run | The 4 tests that assert no pixels failed as intended; source restored and rerun green |
| V6 | `deskdive --config deskdive.thox.toml config show --json` with the built binary | Run | Preset resolves: `vision: false`, brain `thox`, `step_confirm` |
| V7 | `bash scripts/thox/xvfb-session-check.sh`: one real `deskdive run` on an empty virtual X11 display against the scripted stand-in | Stand-in | Pass: 2 model requests, no pixels, 4 tools offered, `key` reported `executed`, request bodies 2806 and 3287 bytes |
| V8 | Full suite, `cargo test --locked --no-fail-fast`, merged tree at `1aec6e1` | Run | 1,521 passed, 2 failed, 6 ignored across 71 test binaries. Both failures also fail on untouched upstream here. See "Full suite" below. |
| V9 | Fresh clone of the pushed repository at `b21e4e5`: build, the three test sets, preset, session check, and a two-task live smoke run with the real model | Run | Pass: 24, 14 and 34 tests, preset resolves to `step_confirm`, session check passes, smoke run 2 of 2 (K1, K8). An earlier fresh clone at `fa1b8f0` also passed. |

| V10 | `xvfb-run -a cargo test --locked --test mcp_suite` on the merged tree, including `thox_review_requires_an_observed_single_click_and_local_confirmation` | Stand-in | 34 passed. The review test uses a fake desktop. |
| V11 | `deskdive mcp --help` with the built binary | Run | Lists `--thox-review` |
| V12 | `cargo clippy --locked --all-targets` and `cargo fmt -- --check` on the merged tree | Run | No warnings, no formatting differences |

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

| L9 | Scored set with named routines, eight tasks, 2 runs per task | Live | 4 of 16 passed. The first call was the right one in 12 of 16 runs. The model then kept calling tools after the job was done. |
| L10 | Same set with the stop-on-repeat guard added | Live | **8 of 16 passed**, 6 of 10 on K1 to K5. The first call was right in 13 of 16 runs. The guard ended 10 turns. Table "Scored set with routines" below. |
| L11 | Speed with routines on 2 CPU cores | Live | 6.2 s per model turn on average across 58 turns. First request 905 to 931 prompt tokens. Not a device measurement. |
| L12 | The safety gate on destructive keys | Live | `close_tab` (Ctrl+W) and `delete` were held for review in `standard` mode and the session paused for a person. K7 in both runs and K6 in one run ended there, so those runs cannot pass unattended. This is the control layer working as designed. |
| L13 | One-call planning probe: the whole plan requested in a single reply held to a JSON schema, from a numbered menu of 25 actions, temperature 0, nothing executed (`scripts/thox/live/plan_probe.py`) | Live | 24 requests: 11 correct, 7 refused, 6 wrong. 4.5 s per call, 333 to 363 prompt tokens. Single actions whose wording matches the menu were reliable; two-step plans and copied text were not. Not adopted (D-18). |

Scored set with routines and the guard (L10). Evidence: `docs/evidence/2026-12-22-live-sessions-routines.json`.

| Task | Prompt | Passed | Model turns | What happened |
|---|---|---|---|---|
| K1 | Open a new browser tab. | 2 of 2 | 2, 2 | `new_tab`, then the same call again, which ended the turn. |
| K2 | Go to 127.0.0.1:8080/notes.html in this browser. | 2 of 2 | 11, 3 | `open_address` first both times. One run then made nine needless calls that failed harmlessly. |
| K3 | Type this note: Pressure test at 3 pm | 0 of 2 | 4, 4 | Chose a routine instead of `text` first. One run typed the note into a new tab it had just opened. This task passed 1 of 2 before routines. |
| K4 | Open the browser history page. | 2 of 2 | 3, 3 | `history`. |
| K5 | Open 127.0.0.1:8080/notes.html and then type this note: Valve 4 replaced | 0 of 2 | 3, 13 | Opened the page both times and never typed. |
| K6 | Select everything in the note and delete it. | 0 of 2 | 3, 1 | One run selected everything and then opened a tab. One run called `delete` first, which the safety gate held. |
| K7 | Close the current browser tab. | 0 of 2 | 1, 1 | `close_tab` both times, held by the safety gate for a person (L12). |
| K8 | Reload this page. | 2 of 2 | 2, 2 | `reload`, then the same call again, which ended the turn. |

Reading the routine numbers:

- The instructions name `open_address`, `new_tab`, `history` and `save` as examples, which overlaps K1, K2 and K4. K6, K7 and K8 were added before the routine runs as tasks whose jobs the instructions do not name.
- Sixteen runs is a small sample. The planning probe cases were written by the same author as the menu and are not an independent benchmark.
- The model runs at its packaged temperature of 0.6 (DQ-16), so two runs of one task differ.

Scored set before routines (L6). Each run is scored from the browser's own state, not from what the agent said.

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

`cargo test --locked --no-fail-fast` on the merged tree at `1aec6e1` (routines, repeat guard and click review): 71 test binaries reported, **1,521 passed, 2 failed, 6 ignored**. Before the merge the count was 1,500 passed with the same 2 failures.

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
| N10 | `deskdive mcp --thox-review` driven by a real client, on a real desktop, with a person confirming | Only the fake-desktop test (V10). |
| N11 | The macOS and Windows chords in the routine table | Unit-tested as data. Never pressed on those systems. |
| N12 | A combined build of this fork with the other THOX forks of DeskDive | A trial merge was done at the git level only (DQ-19). |

## Read, not run

- DeskDive licence: `MIT OR Apache-2.0` in `Cargo.toml`, both texts in the repository root.
- The model page gives the `:thoxkey` tag as Q8_0 with a 32,768 context for a host computer; L1 matches it.
