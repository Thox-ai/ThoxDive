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
| Shell scripts (`shellcheck -S warning`) | Build host | Clean |
| **Any of the above on a ThoxMini** | | **Not run** |

Display server on the build host: TigerVNC 1.13.1. Emulator: qemu-user 8.2.2.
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

Every report records `on_a_thoxmini: false`. The seven pictures in
`docs/previews/` come from the second run's setup.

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
| The device stops an unwatched desktop after its idle time, agent or no agent | The device image holding the desktop for a live agent session |
| An agent must run on the device | MCP carried through the device's authenticated front door |
| The overlay is upstream's design and wording | THOX design system and end-user wording |
| No model is bound; a brain on the device is untested | The local-engine example run end to end on a board |
| `hud_anchor` had no visible effect on the pill in MCP sessions | A cause, or a documented behaviour |
| The pictures in `docs/previews/` are build-host captures | Captures from a board |
| The review card is a guardrail for a cooperative agent, not a sandbox | Stays true. It is a property of the design, stated in the user guide. |
