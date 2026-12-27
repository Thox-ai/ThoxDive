> **Historical ThoxMini Desk Edition guide.** This snapshot predates the combined ThoxDive engine. Use the [current repository overview](../../../README.md) and [quick start](../../QUICKSTART.md) for installation. Commands and names below describe the original fork.

# ThoxOS DeskDive

[![License: MIT OR Apache-2.0](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-111214?style=flat-square)](/LICENSE-MIT)
[![Last commit](https://img.shields.io/github/last-commit/Thox-ai/ThoxOSDeskDive?style=flat-square)](https://github.com/Thox-ai/ThoxOSDeskDive/commits/main)
[![THOX.ai](https://img.shields.io/badge/THOX.ai-05A451?style=flat-square)](https://thox.ai)
[![Status: engineering preview](https://img.shields.io/badge/status-engineering%20preview-555555?style=flat-square)](/thox/VALIDATION.md)

ThoxOS DeskDive is the THOX.ai fork of [DeskDive](https://github.com/lymvista/DeskDive)
for **ThoxMini Desk Edition**. It lets an AI agent see and operate the desktop a
ThoxMini streams to your browser, while you watch, with one rule added for a
desktop that is only ever seen through a stream: the person watching can stop
the agent at any moment, and nothing from the stream can approve a risky action
on the agent's behalf. It is for people who run a ThoxMini and for developers
connecting an agent to one.

**Status: engineering preview. Not yet run on a ThoxMini.** Everything below was
checked on a build host and under CPU emulation. See
[what was checked and what was not](/thox/VALIDATION.md).

**Scope.** The rule applies to a desktop streamed through TigerVNC. On a single
display shared by x11vnc, a person at the stream cannot pause or stop an agent,
so agent control is not offered there; the diagnostic fails on such a display.

## Two layers

| Layer | Folder | What it is for | Built for |
|---|---|---|---|
| Agent control | `thox/` | An AI agent operates the desktop while a person watches and can stop it | A ThoxOS desktop streamed through TigerVNC |
| Ask THOXY | `thoxmini/` | A person takes one picture of their own screen, crops it, approves one send and reads a text suggestion. No agent, no control | ThoxOS Desk on ThoxMini v100 |

The layers share upstream's capture code and nothing else. Ask THOXY has its own
small capture program, so a small-memory device does not run the agent.

![Ask THOXY asking for approval before one picture is shared](/docs/previews/ask-thoxy-02-review.png)

*Ask THOXY: review before sharing. Cancel has focus. Build host capture; the
model is THOX's ThoxDecide-3B in a local Ollama service.
[Ask THOXY guide](/thoxmini/README.md).*

![The agent asked to press Return in the ThoxOS terminal. A review card is counting down.](/docs/previews/04-review-card.png)

*The agent typed a command and asked to run it. On ThoxMini Desk Edition that
needs approval, and approval from the stream is off, so the command does not
run. Build host capture, not a THOX device. [All seven frames](./docs/previews/README.md).*

## Quick start

Build the ARM64 binary on any Linux machine, then install it on the device.

```sh
# 1. Build for the device (links against glibc 2.35 so it starts on Ubuntu 22.04)
sh thox/build/build-aarch64.sh

# 2. On the device, from a checkout that has the built binary
sudo sh thox/thoxmini-desk/install.sh --binary thox/build/out/deskdive

# 3. With the desktop running
thox-deskdive doctor
```

Then point an agent at `thox-deskdive mcp`. The full steps, with what each one
prints, are in [docs/QUICKSTART.md](./docs/QUICKSTART.md).

## What this fork adds

| Piece | Where |
|---|---|
| A rule for remote desktop viewers: their input can pause the agent and can never approve a review card | `src/desktop/x11/events.rs`, setting `[control] x11_remote_viewer` |
| The ThoxMini Desk Edition profile | `thox/thoxmini-desk/deskdive.toml` |
| `thox-deskdive`, the command people and agents run on the device | `thox/thoxmini-desk/thox-deskdive` |
| An installer that records every path it writes and removes only those | `thox/thoxmini-desk/install.sh` |
| An ARM64 build that starts on Ubuntu 22.04, with a check that proves it | `thox/build/` |
| Twelve acceptance checks that play both the agent and the person at the stream | `thox/validation/validate.py` |
| One local command that runs every check | `thox/check.sh` |
| Ask THOXY: a capture-and-ask guide with its own capture program, pairing bridge and desktop shortcuts | `thoxmini/`, `src/desktop/x11.rs`, feature `thoxmini` |

Everything else is upstream DeskDive, unmodified. The upstream guide is
[README.md](/README.md).

## Repository layout

```
.github/README.md      this page
README.md              upstream DeskDive's own readme, unchanged
src/, tests/, docs/    upstream source, tests and guides (10 files changed, listed in NOTICE.md)
.github/upstream-workflows/   upstream's workflows, parked so they do not run here
thox/
  thoxmini-desk/       profile, the thox-deskdive command, installer
  build/               ARM64 build and the glibc ceiling check
  validation/          acceptance checks, screen capture, recorded evidence
  check.sh             every check, one command
  VALIDATION.md        what was checked, where, and what was not
  DECISIONS.md         decisions and the assumptions behind them
  development_queue.md what is next
  ecosystem_map.md     where this sits among THOX products
thoxmini/              Ask THOXY
  capture.rs           the capture program (feature thoxmini)
  app/                 the Tk app, pairing client, artwork
  host/                the workstation bridge
  integration/         per-user desktop shortcuts
  verify_desktop.py    end-to-end walkthrough on a test display
  VALIDATION.md        its engineering record
  IMPORT.md            where every file came from
docs/
  USER_GUIDE.md        using it on a ThoxMini
  QUICKSTART.md        zero to a passing diagnostic
  DEVELOPMENT.md       architecture, building, testing, syncing with upstream
  previews/            real screen captures
```

## Documentation

- [User guide](./docs/USER_GUIDE.md): what it does on a ThoxMini, what you see, how to stop it.
- [Quick start](./docs/QUICKSTART.md): build, install, check.
- [Development](./docs/DEVELOPMENT.md): architecture, tests, how to take upstream updates.
- [Validation](/thox/VALIDATION.md): evidence and limits.
- [Ask THOXY](/thoxmini/README.md): what it is, the walkthrough, its tests; [workstation bridge](/thoxmini/host/README.md), [shortcuts](/thoxmini/integration/README.md), [record](/thoxmini/VALIDATION.md), [import record](/thoxmini/IMPORT.md).
- Upstream guides: [architecture](/docs/architecture.md), [configuration](/docs/configuration.md), [CLI and TUI](/docs/cli-and-tui.md).

## Releases

No release has been cut. The first one follows the first run on a ThoxMini.
[Releases](https://github.com/Thox-ai/ThoxOSDeskDive/releases) will list it.

## For agents working on this repository

Start with [.agents/HANDOFF.md](/.agents/HANDOFF.md).

## License

MIT OR Apache-2.0, the same as upstream: [LICENSE-MIT](/LICENSE-MIT),
[LICENSE-APACHE](/LICENSE-APACHE). The Thox.ai LLC notice, the trademark notice
and the list of changes from upstream are in [NOTICE.md](/NOTICE.md). Upstream's
credits are in [NOTICE](/NOTICE).
