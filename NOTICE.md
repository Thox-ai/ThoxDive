# NOTICE: ThoxDive

Copyright (c) 2026 THOX.ai LLC.

ThoxDive combines five THOX forks of DeskDive (https://github.com/lymvista/DeskDive). This file covers the THOX.ai LLC additions. The upstream attribution file [NOTICE](NOTICE) and the texts in [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES) are kept unchanged and still apply.

## Product identity and Mac preview added on 2026-12-27

THOX.ai LLC updated the native trays, HUD, Quick Controls, translations and corresponding tests. The shared glyph is in `src/tray/glyph.rs`. The offline state renderer is in `examples/status_preview.rs`. The optional Mac preview, build script and handoff test live in `macos/`. These code changes retain the MIT OR Apache-2.0 terms. [ThoxDive artwork](assets/thoxdive/README.md) is a separate product identity. THOX.ai LLC retains the product marks. Its outlined Xolonium lettering credits Severin Meyer. The original DeskDive attribution, corporate artwork and ThoxOS identity remain intact.

## Request checks added on 2026-12-27

The combined ThoxDive tree adds `src/models/brain/grounding.rs` and updates the provider configuration, Brain media settings, chat instructions, module registration, sight helpers and bounded HTTP exchange. The Unix IPC client checks whether the daemon endpoint exists before opening a socket. The benchmark and Smart Turn files include small Rust lint fixes. The text presets, wire tests, virtual session check, guides and validation records document this change. The former ThoxMini fork landing page is preserved under `docs/lanes/thoxosdeskdive/README.md`. These additions carry the same MIT OR Apache-2.0 terms. THOX.ai LLC retains the ThoxDive name and marks.

## Upstream

DeskDive
Copyright (c) the DeskDive contributors
https://github.com/lymvista/DeskDive
Licensed MIT OR Apache-2.0. Both license texts are kept in this repository as [LICENSE-MIT](LICENSE-MIT) and [LICENSE-APACHE](LICENSE-APACHE).

Fork point: upstream commit `c1702349ab7a44d4620791fa909a64d99befdc9c` (2026-12-22), package version 0.4.2.

## THOX.ai LLC additions

The files and changes listed here are Copyright (c) 2026 THOX.ai LLC and are offered under the same terms as upstream, MIT OR Apache-2.0, at your option.

New files:

- `src/models/brain/sight.rs`
- `src/models/brain/routines.rs`
- `tests/text_brain_suite.rs`
- `deskdive.thox.toml`
- `scripts/thox/xvfb-session-check.sh`
- `scripts/thox/stand_in_model.py`
- `scripts/thox/live/` (live-session harness)
- `docs/previews/`, `docs/evidence/`
- `NOTICE.md`, `DECISIONS.md`, `DEVELOPMENT_QUEUE.md`, `VALIDATION.md`, `ecosystem_map.md`
- `docs/USER_GUIDE.md`, `docs/QUICKSTART.md`, `docs/DEVELOPMENT.md`
- `.agents/HANDOFF.md`

Upstream files changed by THOX.ai LLC (each carries a notice on its first line):

- `src/config/mod.rs`: provider option `vision`
- `src/models/brain/media.rs`: `Vision::enabled`
- `src/models/brain/mod.rs`: module registration and the realtime guard
- `src/models/brain/chat.rs`: text screen state and system text for chat adapters; an empty tool list is omitted
- `src/models/exchange/bounded.rs`: text-only turn handling and tool gate
- `src/cli/mod.rs`, `src/main.rs`, `src/mcp.rs`, `src/control/mod.rs`, `src/control/owner/review.rs`, `src/control/owner/session.rs`, `src/daemon/server.rs`, `tests/mcp_suite.rs`: `deskdive mcp --thox-review`, a mode in which an MCP client may only observe and propose one left click that a person must confirm at the computer. Written in THOX's ThoxDesk lane and merged here on 2026-12-22.
- `docs/configuration.md`: one line documenting `vision`
- `README.md`: ThoxOSDive section placed above the upstream text

## Names and marks

THOX, THOX.ai, ThoxOS, ThoxOSDive, ThoxKey, ThoxMini, ThoxClip, ThoxAir and the THOX logos are names and marks of THOX.ai LLC. The licenses above cover the code. They grant no right to use these names or marks.

"DeskDive" is the name of the upstream project. ThoxOSDive is not affiliated with or endorsed by the DeskDive maintainers.

## Model

ThoxQwen3.8-2B-Reason is published separately by THOX.ai LLC under Apache-2.0 (https://ollama.com/Thox-ai/thoxqwen3.8-2b-reason). No model weights are stored in this repository.

## ThoxDive: lanes merged on 2026-12-22

This repository was renamed in purpose from ThoxOSDive to ThoxDive when four more THOX forks of the same upstream commit were merged into it. The text above describes the ThoxOSDive lane. The table lists, per lane, the upstream source and test files it modifies and the ones it adds. Each lane's own notice, where it wrote one, is kept under `docs/lanes/<lane>/NOTICE.md`.

| Lane | Upstream files modified | Files added |
|---|---|---|
| Thox-ai/ThoxOSDive at `ff39141` | `src/cli/mod.rs`, `src/config/mod.rs`, `src/control/mod.rs`, `src/control/owner/review.rs`, `src/control/owner/session.rs`, `src/daemon/server.rs`, `src/main.rs`, `src/mcp.rs`, `src/models/brain/chat.rs`, `src/models/brain/media.rs`, `src/models/brain/mod.rs`, `src/models/exchange/bounded.rs`, `tests/mcp_suite.rs` | `src/models/brain/routines.rs`, `src/models/brain/sight.rs`, `tests/text_brain_suite.rs` |
| Thox-ai/ThoxMindDive at `18dce07`, then `c4aa5ec` | `src/config/mod.rs`, `src/control/mod.rs`, `src/control/owner.rs`, `src/control/owner/admission.rs`, `src/control/work.rs`, `src/i18n/catalog.rs`, `src/i18n/mod.rs`, `src/models/catalog.rs`, `src/models/decider/composite.rs`, `src/models/decider/mod.rs`, `src/models/mod.rs`, `src/models/routing.rs`, `src/models/wire/mod.rs`, `src/models/wire/systemone.rs`, `src/tui/models.rs`, `tests/decision_wire_suite.rs`, `tests/safety_v04_suite.rs` | `src/models/wire/thoxmind.rs` |
| Thox-ai/ThoxBareDive at `0d1f62d` | `src/daemon/acp.rs`, `src/overlay/companion/vector.rs`, `src/overlay/native/clock_tests.rs`, `src/overlay/native/tests.rs`, `src/overlay/panel/render.rs`, `src/overlay/render.rs`, `src/tray/linux.rs`, `src/tui/mod.rs`, `src/tui/setup.rs`, `tests/daemon_suite.rs`, `tests/hud_overlay_suite.rs`, `tests/platform_suite.rs`, `tests/sensory_fluidity_suite.rs`, `tests/skin_suite.rs` | `tests/preview_capture.rs` |
| Thox-ai/ThoxOSDeskDive at `d7041db` | `Cargo.toml`, `src/config/mod.rs`, `src/control/mod.rs`, `src/desktop/x11.rs`, `src/desktop/x11/events.rs`, `src/doctor.rs`, `src/main.rs` | `tests/thox_remote_viewer_suite.rs` |
| ttracx/DeskDive at `2f13fb4` | `src/tui/setup.rs` | none |

Copyright (c) 2026 THOX.ai LLC for the THOX changes in every lane. Upstream DeskDive remains the work of its authors under MIT OR Apache-2.0.

## Name

On 2026-12-22 THOX named its build ThoxDive. The crate, library, binary and command are `thoxdive`. DeskDive is the upstream project. The original `assets/deskdive-*` artwork and the website under `site/` remain the upstream authors' work.
