# Agent Handoff: ThoxOSDeskDive

Last verified: 2026-12-22 by Odette Lark, THOX.ai
Policy: THOX-REPO-001 v1.0

This repository is public. Nothing private goes in it or in this file.

## Status
- Done: forked from upstream `main` at `c170234`; remote viewer rule
  (`[control] x11_remote_viewer`) with unit tests; ThoxMini Desk Edition
  profile, `thox-deskdive` wrapper, installer with manifest; ARM64 build
  against glibc 2.35 with a ceiling check; thirteen acceptance checks; seven
  real previews; docs to the repository standard; hold file kept by the
  wrapper during a session (`THOX_DESKDIVE_HOLD`, seven checks); upstream
  workflows parked in `.github/upstream-workflows`; negative result recorded
  for displays shared by x11vnc (out of scope, decision 13).
- Done, second layer: Ask THOXY imported as `thoxmini/` (capture program,
  Tk app, workstation bridge, shortcuts). A scrubbed import of another THOX
  runtime's private branch; `thoxmini/IMPORT.md` accounts for every file.
- Done, model: Ask THOXY's model is ThoxDecide-3B (`thox-ai/thoxdecide-3b`,
  decision 20). Twelve real runs on four test dialogs on the build host are in
  `thox/VALIDATION.md`; `docs/previews/ask-thoxy-*.png` come from that run.
- Done in source, not on a device: the device image's source now honours the
  hold file, off by default and with a ceiling, and carries a read-only board
  preflight for this fork. Neither has run on a ThoxMini.
- Next: P0 items in `thox/development_queue.md`. Both need a ThoxMini.

## Key files
| Path | Role |
|---|---|
| `src/desktop/x11/events.rs` | The viewer rule. `XInputSources::from_devices_with`, `REMOTE_VIEWER_*` |
| `src/control/mod.rs` | `RemoteViewerInput` |
| `src/config/mod.rs` | `ControlSettings::x11_remote_viewer` |
| `src/doctor.rs` | `remote_viewers()` diagnostic row |
| `tests/thox_remote_viewer_suite.rs` | Unit tests for the rule and the setting |
| `thox/thoxmini-desk/deskdive.toml` | The profile every acceptance check derives from |
| `thox/thoxmini-desk/thox-deskdive` | Wrapper: profile, display, sticky policy |
| `thox/thoxmini-desk/install.sh` | Installer and manifest-based removal |
| `thox/build/build-aarch64.sh` | Device binary; `check-glibc.py` is its gate |
| `thox/validation/validate.py` | Acceptance checks C01 to C13 |
| `thox/validation/capture_story.py` | Regenerates `docs/previews/` |
| `thox/validation/hold_file_check.sh` | Hold file checks H1 to H7 |
| `thoxmini/capture.rs`, `src/desktop/x11.rs` | Ask THOXY's capture program and its pixel budget (feature `thoxmini`) |
| `thoxmini/app/desk_guide.py`, `guide_client.py` | The app and the pairing client |
| `thoxmini/app/guide_link.py`, `thoxmini/host/guide_link.py` | The device link. Loopback only here; never write a device's addresses into this repository |
| `thoxmini/host/guide_host.py` | The workstation bridge |
| `thoxmini/verify_desktop.py` | End-to-end walkthrough, part of the gate |
| `thoxmini/IMPORT.md` | Provenance of every imported file; update it when one changes |
| `thox/check.sh` | The gate before every push |
| `thox/VALIDATION.md` | Evidence and the claim-limit ledger |
| `NOTICE.md` | Must list every upstream file this fork changes |

## Conventions
- Naming: product is "ThoxOS DeskDive"; edition is "ThoxMini Desk Edition";
  the command is `thox-deskdive`; the binary keeps upstream's name `deskdive`.
- Commit style: upstream's conventional prefixes; scope `thox` for THOX-only
  changes; straight to `main` after the gate passes.
- Test command: `sh thox/check.sh` (full) or `sh thox/check.sh --quick`.
- Build command: `cargo build --locked`; device binary
  `sh thox/build/build-aarch64.sh`.
- Sync with upstream: `docs/DEVELOPMENT.md`, "Taking updates from upstream".
- Evidence wording: always say where a result came from (build host, emulated,
  on a ThoxMini). Never write a board claim from a build-host result.
- Ask THOXY stays generic here: no device addresses, no Desk service client, no
  MeshStack routes, no links to private repositories, no picture that shows a
  third-party model as its engine. Those belong to a device build.
- Gate needs a Python with Tk: `THOX_PYTHON=<python> sh thox/check.sh` when the
  default `python3` has none.

## Blockers and open questions
- No ThoxMini run. Every device claim is a check to run.
- Viewer device names verified on TigerVNC 1.13.1 only. A different version on
  the device may name them differently; `doctor` fails loudly if so.
- Five owner assumptions are open in `thox/DECISIONS.md` (rows 2, 3, 5, 6 and 10).
- Review cards cannot be approved on this edition and still say "Click Confirm
  physically". Queue P1.
- Hosted CI must stay off. The workflow files are upstream's, parked in
  `.github/upstream-workflows`.
- Ask THOXY: not run on a ThoxMini; no model chosen; a device build's three
  files are held outside this repository.

## Compliance
| Section | State (present / partial / missing) |
|---|---|
| GitHub description | present (rewritten 2026-12-22 for the two layers) |
| Topics | present: deskdive, mcp, rust, thox, thoxos |
| README with badges, preview, quick start, layout, docs map | present (`.github/README.md`, shown on the repository page; upstream's `README.md` is kept unchanged) |
| LICENSE | present (upstream's `LICENSE-MIT` and `LICENSE-APACHE`) |
| NOTICE.md with Thox.ai LLC notice and attributions | present |
| docs/USER_GUIDE.md | present |
| docs/QUICKSTART.md | present, build-host commands only; device run pending |
| docs/previews real screenshots | present, build-host captures, labelled |
| docs/DEVELOPMENT.md | present |
| .agents/HANDOFF.md | present |
| Formal release | missing by decision: none until the first run on a ThoxMini |
