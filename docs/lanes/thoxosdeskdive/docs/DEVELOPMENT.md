# Development

How this fork is put together, how to build and test it, and how to take
updates from upstream without losing the THOX layer.

## Architecture

Upstream's own architecture is in [architecture.md](architecture.md). This page
covers what the fork adds and where it touches upstream.

```mermaid
flowchart LR
  subgraph person["Person"]
    B["Browser on the Desktop page"]
  end
  subgraph agentside["Agent"]
    A["MCP client"]
  end
  subgraph device["ThoxMini (desktop slot)"]
    S["Stream connection<br/>(display server's RFB socket)"]
    X["Virtual X display<br/>TigerVNC Xvnc"]
    W["thox-deskdive<br/>profile + display + policy"]
    D["deskdive mcp<br/>(this fork's binary)"]
    V["viewer devices<br/>TigerVNC pointer / keyboard"]
    T["XTEST devices"]
  end
  B -->|"pointer, keys"| S --> X
  X --- V
  X --- T
  A -->|"stdio, six tools"| W --> D
  D -->|"capture (MIT-SHM)"| X
  D -->|"its own input (XTEST)"| T
  V -.->|"XInput2 raw events:<br/>external input<br/>can pause, cannot approve"| D
  T -.->|"synthetic:<br/>ignored for control"| D
```

The one idea: XInput2 reports the stream viewer's devices like local hardware.
Upstream therefore treats a viewer as a person at the machine. This fork lets a
deployment say otherwise.

### Where the fork touches upstream

| File | What changed | Size |
|---|---|---|
| `src/control/mod.rs` | `RemoteViewerInput { Physical, External }` | +27 |
| `src/config/mod.rs` | `[control] x11_remote_viewer`, omitted from saved configs when default | +9 |
| `src/desktop/x11/events.rs` | Viewer devices classify as `ExternalInjected` under `External`; process-wide policy seeded from `DESKDIVE_X11_REMOTE_VIEWER`; device listing for diagnostics | +92 |
| `src/main.rs` | Applies the setting before any X11 device query, on both config paths | +5 |
| `src/doctor.rs` | One row on displays with viewer devices; a failing row when the rule is set but no device is recognized | +35 |
| `docs/configuration.md`, `deskdive.example.toml` | The setting, documented | +2 |

Everything rides on upstream's existing `InputSource::ExternalInjected` and
`interrupt_on_external_input`. No control-flow in `src/control/` or
`src/overlay/` was changed: the overlay already refuses approval from anything
that is not `Physical`.

Design choices worth knowing before changing this:

- **The policy is process-wide, not per connection.** The event stream and the
  overlay each query devices on their own X connection. Two copies of the rule
  could disagree, so there is one.
- **`External` is sticky.** The environment variable seeds it and config can
  only raise it. Neither can loosen the other.
- **Viewer devices match by exact name and slave type.** Only names observed on
  a live display are listed (TigerVNC 1.13.1). A near match is not a match.
- **An unrecognized server fails loudly, not silently.** With the rule set and
  no viewer device recognized, `doctor` fails.

### The THOX layer (`thox/`)

No upstream file depends on anything in `thox/`. It is additive.

| Path | Role |
|---|---|
| `thoxmini-desk/deskdive.toml` | The profile. The acceptance checks derive every test config from this file, so a renamed key fails there. |
| `thoxmini-desk/thox-deskdive` | POSIX sh wrapper: profile, display, policy. Reads device settings as text, never sources them. |
| `thoxmini-desk/install.sh` | Installs, writes a manifest, removes only manifest paths |
| `build/build-aarch64.sh`, `build/check-glibc.py` | ARM64 build against an old glibc, and the gate that reads the result |
| `validation/validate.py` | Thirteen acceptance checks. Standard library only. |
| `validation/capture_story.py` | Regenerates `docs/previews/` from a live desktop |
| `check.sh` | Every check, one command |

### Ask THOXY (`thoxmini/`)

A second, separate layer: a capture-and-ask guide for ThoxOS Desk on ThoxMini
v100. It shares upstream's X11 capture code with the agent and nothing else.

```mermaid
flowchart LR
  P["Person at the desktop"] --> A["Tk app<br/>thoxmini/app/desk_guide.py"]
  A -->|"pipe: one JPEG"| C["thoxmini-capture<br/>thoxmini/capture.rs, feature thoxmini"]
  C -->|"one passive observation"| X["X11 display<br/>src/desktop/x11.rs, pixel budget"]
  A -->|"TLS pinned to the pairing file:<br/>one approved picture and question"| B["Workstation bridge<br/>thoxmini/host/guide_host.py"]
  B -->|"loopback"| M["Local model in Ollama<br/>THOX names ThoxDecide-3B"]
  M -->|"text"| B -->|"text"| A
```

| Path | Role |
|---|---|
| `thoxmini/capture.rs` | `thoxmini-capture`: `check`, `capture`, `crop`. One picture, no daemon, no input |
| `src/desktop/x11.rs` | `X11Desktop::single_display` and its pixel budget. The only upstream source file this layer touches |
| `thoxmini/app/` | The app, the pairing client, the artwork. `guide_link.py` is the device link: loopback only in this source |
| `thoxmini/host/` | The workstation bridge |
| `thoxmini/integration/` | Per-user desktop shortcuts |
| `thoxmini/verify_desktop.py` | End-to-end walkthrough on a test display |
| `thoxmini/IMPORT.md` | Where every file came from, and what a device build adds |

Three files are a device build's to add, each beside the others: its own
`guide_link.py`, `desk_api.py` and `mesh_directory.py`. Without them this source
pairs on loopback only, shows no app launch buttons and refuses the MeshStack
check. `thoxmini/app/test_public_build.py` holds that line.

## Setup

- Rust 1.89 or newer (`rustup`), `cargo`.
- For the checks: `xvfb`, `xauth`, `alsa-utils`, `shellcheck`, `python3`,
  `tigervnc-standalone-server`, `xdotool`, `x11-utils`.
- For the ARM64 build: `rustup target add aarch64-unknown-linux-gnu`,
  `pip install ziglang`, `cargo install --locked cargo-zigbuild`.
- For Ask THOXY: Python 3.11 or newer with Tk (`python3-tk`). If the default
  `python3` has no Tk, name one that does: `THOX_PYTHON=/usr/bin/python3.12 sh thox/check.sh`.

## Build and test

```sh
cargo build --locked            # native debug build
sh thox/check.sh                # every check (the gate before a push)
sh thox/check.sh --quick        # skips the full upstream test suite
sh thox/build/build-aarch64.sh  # the device binary
```

`thox/check.sh` runs upstream's Linux CI commands unchanged (format, clippy
twice, tests under `xvfb-run`), then the shell and Python checks, then the
acceptance checks on a throwaway display and the hold file checks on a private
one. For Ask THOXY it adds clippy with the `thoxmini` feature, the helper's
tests, the three Python suites and the end-to-end walkthrough.

There is no hosted CI on this repository. Upstream's workflow files are parked
in `.github/upstream-workflows/`, where the hosting service does not run them.
After an upstream sync, move any new file from `.github/workflows/` across;
`thox/check.sh` fails until that folder is empty.

### Writing an acceptance check

Each check in `validate.py` returns evidence or raises. Two rules:

1. **Read the result from outside the binary.** The pointer position comes from
   the X server, not from the tool's reply.
2. **Pair every refusal with a control.** `C09` (a stream click does not
   approve) only means something because `C08` shows the same click approving
   when the rule is off. The first version of the harness clicked too early,
   inside the card's 250 ms guard, and every refusal check passed for the wrong
   reason. `C08` is what caught it.

## Conventions

- **Branch:** `main`. Commits go straight to `main` after `thox/check.sh`
  passes. No hosted CI.
- **Commit style:** upstream's conventional prefixes (`feat(x11):`, `fix:`,
  `docs:`). THOX-only changes use the scope `thox`.
- **Upstream files:** change as few lines as possible, and list every changed
  file in `NOTICE.md`.
- **New THOX files:** carry `SPDX-License-Identifier: MIT OR Apache-2.0` and
  `Copyright (c) <year> Thox.ai LLC`.
- **Nothing private in this repository.** It is public. No host names,
  addresses, internal paths or details of private repositories.
- **Claims:** say where a result was measured. "Build host", "emulated" and "on
  a ThoxMini" are different things and the docs keep them apart.

## Taking updates from upstream

```sh
git remote add upstream https://github.com/lymvista/DeskDive   # once
git fetch upstream
git merge upstream/main
sh thox/check.sh
```

Conflicts can only come from the seven upstream files listed above. If
`src/desktop/x11/events.rs` conflicts, keep upstream's version of everything
except the `external` list and the `ExternalInjected` branch in `classify`, then
run the checks: `tests/thox_remote_viewer_suite.rs` and `C08` to `C11` will say
whether the rule survived.

The version in `Cargo.toml` stays upstream's. Identify a build of this fork by
its commit.

## Work log

| Date | Change |
|---|---|
| 2026-12-22 | Forked from upstream `main` at `c170234` (four commits after `v0.4.2`). Added the remote viewer rule, the ThoxMini Desk Edition profile, wrapper, installer, ARM64 build, acceptance checks, previews and docs. |
| 2026-12-22 | Parked upstream's workflows. Added the hold file the wrapper keeps during a session. Recorded that agent control is out of scope on a display shared by x11vnc. |
| 2026-12-22 | Imported Ask THOXY as `thoxmini/`: a capture-and-ask guide built by a separate THOX runtime on a private branch from the same upstream commit. Scrubbed import, recorded file by file in `thoxmini/IMPORT.md`. |

## Known limits

See [thox/VALIDATION.md](../thox/VALIDATION.md) for the full ledger. The ones
that shape development:

- Not run on a ThoxMini. No speed, memory or frame figures exist.
- Viewer device names were observed on TigerVNC 1.13.1 only.
- A review card cannot be approved on this edition, and the card still says
  "Click Confirm physically".
- A paused session cannot be resumed from the stream.
- The overlay is upstream's design, not the THOX design system.
- No model is bound. Running a brain on the device is untested.
- Ask THOXY has not run on a ThoxMini either. Its model, ThoxDecide-3B, has
  answered four drawn test dialogs on a build host and nothing else, and this
  source pairs on loopback only until a device build names its link.

## Roadmap

In order, from [thox/development_queue.md](../thox/development_queue.md):

1. Run the acceptance checks on a ThoxMini and record the report.
2. Replace the dead-end review card with a clear refusal, or an approval step
   outside the stream.
3. Hold the desktop for the life of an agent session (device image).
4. Carry MCP to an agent that is not on the device, through the device's own
   authenticated front door (device image).
5. Bring the overlay into the THOX design system.
6. Offer the viewer rule to upstream.
