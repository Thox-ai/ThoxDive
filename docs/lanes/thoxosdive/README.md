# ThoxOSDive

[![License](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-05A451?style=flat-square)](NOTICE.md)
[![Last commit](https://img.shields.io/github/last-commit/Thox-ai/ThoxOSDive?style=flat-square)](https://github.com/Thox-ai/ThoxOSDive/commits/main)
[![THOX](https://img.shields.io/badge/THOX.ai-05A451?style=flat-square)](https://thox.ai)
[![Checks](https://img.shields.io/badge/checks-local%20cargo%20test-05A451?style=flat-square)](VALIDATION.md)
[![Upstream](https://img.shields.io/badge/upstream-DeskDive%20v0.4.2-555555?style=flat-square)](https://github.com/lymvista/DeskDive)

ThoxOSDive is THOX.ai's fork of [DeskDive](https://github.com/lymvista/DeskDive), the Rust desktop-control agent for Linux, macOS and Windows. It adds a text-only Brain, so a small local text model can operate a desktop by keyboard without ever being sent a screenshot, and it ships a preset for [ThoxQwen3.8-2B-Reason](https://ollama.com/Thox-ai/thoxqwen3.8-2b-reason) on Ollama. It is for developers building on THOX devices and models.

> **Engineering preview.** The mechanism works end to end with ThoxQwen3.8-2B-Reason on Linux X11. The model completes half of a small scored task set today (8 of 16 runs): see the live sessions in [VALIDATION.md](VALIDATION.md). Not yet run on macOS, on Windows or on a THOX device.

![The Confirm card over a notes page: Type (21 chars) Pressure test at 3 pm, Cancel and Confirm buttons](docs/previews/confirm-card.png)

*A live session with the shipped preset: the model proposed typing a note and ThoxOSDive is waiting for a physical Confirm click. Linux X11 virtual display, test browser.* More in [docs/previews/](docs/previews/).

## Quick start

```bash
git clone https://github.com/Thox-ai/ThoxOSDive
cd ThoxOSDive
cargo build --locked
cargo test --locked --test text_brain_suite
target/debug/deskdive --config deskdive.thox.toml config show --json
```

Live sessions with the model, through the harness, are in [docs/QUICKSTART.md](docs/QUICKSTART.md) Part 2.

## What the fork adds

| Addition | Where |
|---|---|
| Provider option `vision = false`: text screen state instead of screenshots, named routines plus keyboard tools, pointer calls refused, small-model slips repaired, a repeated job ends the turn | `src/models/brain/sight.rs`, `src/models/brain/routines.rs` and five marked edits |
| `deskdive mcp --thox-review`: an MCP mode for a guiding companion. One proposed left click, confirmed by a person at the computer. Merged from THOX's ThoxDesk lane. | `src/mcp.rs`, `src/main.rs`, `src/control/` and marked edits |
| Preset for `Thox-ai/thoxqwen3.8-2b-reason:thoxkey` on local Ollama, confirming every step | `deskdive.thox.toml` |
| Wire tests and a virtual-display session check | `tests/text_brain_suite.rs`, `scripts/thox/` |

Without `vision = false`, DeskDive behaves as upstream.

## Repository layout (THOX additions)

```text
deskdive.thox.toml            preset: ThoxQwen3.8-2B-Reason as a text-only Brain
src/models/brain/sight.rs     text screen state, instructions, tool set, refusal
src/models/brain/routines.rs  named routines and their shortcut per OS
src/mcp.rs                    MCP server, including the guarded click-review mode
tests/text_brain_suite.rs     wire contract tests
scripts/thox/                 virtual-display session check and stand-in model server
scripts/thox/live/            live harness: real model, audit tap, screenshots, scoring
docs/previews/                real screenshots from live sessions
docs/evidence/                scored live results
docs/USER_GUIDE.md            what it does and how to configure it
docs/QUICKSTART.md            build and check; live-session steps
docs/DEVELOPMENT.md           design, build, test, branching, limits, roadmap
VALIDATION.md                 evidence and claim limits
DECISIONS.md                  decision log
DEVELOPMENT_QUEUE.md          open work
ecosystem_map.md              what this connects to
NOTICE.md                     THOX.ai LLC notice and upstream attribution
```

Everything else is upstream DeskDive.

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Quick start](docs/QUICKSTART.md)
- [Development](docs/DEVELOPMENT.md)
- Upstream guides: [configuration](docs/configuration.md), [architecture](docs/architecture.md), [CLI and TUI](docs/cli-and-tui.md), [macOS](docs/macos.md), [Wayland](docs/wayland.md)

## Releases

ThoxOSDive has no release yet. Upstream DeskDive releases are at [lymvista/DeskDive](https://github.com/lymvista/DeskDive/releases); they do not contain the THOX additions.

## Agent handoff

Agents picking up this repository start at [.agents/HANDOFF.md](.agents/HANDOFF.md).

## License

MIT OR Apache-2.0, the same terms as upstream: [LICENSE-MIT](LICENSE-MIT), [LICENSE-APACHE](LICENSE-APACHE). THOX.ai LLC notice, upstream attribution and reserved names are in [NOTICE.md](NOTICE.md).

---

The upstream DeskDive README follows unchanged.

