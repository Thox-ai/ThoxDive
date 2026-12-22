# NOTICE: ThoxOSDive

Copyright (c) 2026 THOX.ai LLC.

ThoxOSDive is a fork of DeskDive (https://github.com/lymvista/DeskDive). This file covers the THOX.ai LLC additions. The upstream attribution file [NOTICE](NOTICE) and the texts in [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES) are kept unchanged and still apply.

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
