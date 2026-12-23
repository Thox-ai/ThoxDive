# ThoxDive

[![License](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue)](LICENSE-MIT)
[![Last commit](https://img.shields.io/github/last-commit/Thox-ai/ThoxDive)](https://github.com/Thox-ai/ThoxDive/commits/main)
[![Release](https://img.shields.io/github/v/release/Thox-ai/ThoxDive?include_prereleases)](https://github.com/Thox-ai/ThoxDive/releases)
[![THOX.ai](https://img.shields.io/badge/THOX.ai-05A451)](https://www.thox.ai)

ThoxDive is THOX.ai's one engine for desktop control by a local model. It is a fork of [DeskDive](https://github.com/lymvista/DeskDive) v0.4.2, the Rust desktop-control agent for Linux, macOS and Windows, and it folds five THOX lanes that each forked DeskDive at the same commit into one source tree.

> **Engineering preview.** The five lanes build and test together here. Each lane's evidence and limits are its own and are linked below. Nothing in this repository has been run on a THOX device.

![A live session: the model proposed typing a note and the engine is waiting for a physical Confirm click](docs/previews/confirm-card.png)

*Linux X11 virtual display, test browser, ThoxQwen3.8-2B-Reason through the text-only Brain.* More in [docs/previews/](docs/previews/). Five recorded sessions with a cut video are in [docs/previews/sessions-2026-12-22/](docs/previews/sessions-2026-12-22/), and the same sessions are on the THOX website at [thox.ai/news/thoxdive](https://www.thox.ai/news/thoxdive).

## What is in it

| Came from | Adds | Read |
|---|---|---|
| Thox-ai/ThoxOSDive at `ff39141` | A text-only Brain (`vision = false`) so a small local text model works the desktop by keyboard without screenshots, 23 named routines, a stop-on-repeat guard, and `thoxdive mcp --thox-review`, a mode where a companion proposes one click and a person confirms it. | [docs/USER_GUIDE.md](docs/USER_GUIDE.md) |
| Thox-ai/ThoxMindDive at `18dce07`, then `c4aa5ec` | A `thoxmind` provider kind, so a ThoxMind daemon on the same device answers the engine's text decisions, with a `typed_text` setting for what it may read. | [docs/thoxmind.md](docs/thoxmind.md) |
| Thox-ai/ThoxBareDive at `0d1f62d` | A local uplink preset for ThoxBare, the THOX coding agent, and the THOX design tokens on the HUD. | [docs/thoxbare.md](docs/thoxbare.md) |
| Thox-ai/ThoxOSDeskDive at `d7041db` | Support for ThoxMini Desk Edition, where the desktop is shown in a browser: remote-viewer handling in the X11 backend, the control layer and `doctor`. | [docs/lanes/thoxosdeskdive/docs/USER_GUIDE.md](docs/lanes/thoxosdeskdive/docs/USER_GUIDE.md) |
| ttracx/DeskDive at `2f13fb4` | A first-run wizard preset and ready-made profiles for THOX's own Ollama models. | [docs/THOX.md](docs/THOX.md) |

## Quick start

```bash
cargo build --locked
cargo test --locked --lib -- sight routines
cargo test --locked --test text_brain_suite
./target/debug/thoxdive --config presets/thoxkey-text.toml config show --json
```

The crate, the library and the binary are named `thoxdive`. Profiles for THOX models are in `presets/`:

| Profile | Brain | For |
|---|---|---|
| `presets/thoxkey-text.toml` (also `thoxdive.thox.toml`) | `Thox-ai/thoxqwen3.8-2b-reason:thoxkey`, text only, `step_confirm` | A host computer with a ThoxKey. Keyboard only. |
| `presets/thox-vision.toml` | `Thox-ai/thoxopen-vision-heretic`, with screenshots, `step_confirm` | A host that can run a vision model. |
| `presets/thox-quality.toml` | `Thox-ai/thoxnova-12b-agent` | Desktop and ThoxUltra-class hosts. |

## Repository layout (THOX additions)

```
src/models/brain/sight.rs, routines.rs   text-only Brain and named routines
src/mcp.rs                               MCP server, including click review
src/models/wire/thoxmind.rs              ThoxMind decision provider
src/daemon/acp.rs, src/overlay/          ThoxBare uplink preset, HUD tokens
src/desktop/x11/, src/doctor.rs          ThoxMini Desk remote viewer support
src/tui/setup.rs                         first-run THOX presets
presets/                                 profiles for THOX models
docs/lanes/                              each lane's own documents, as merged
scripts/thox/                            session check and live harness
```

## Documentation

- [docs/USER_GUIDE.md](docs/USER_GUIDE.md), [docs/QUICKSTART.md](docs/QUICKSTART.md), [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md): the text-only Brain lane, which this repository started from.
- [docs/thoxmind.md](docs/thoxmind.md), [docs/thoxbare.md](docs/thoxbare.md), [docs/THOX.md](docs/THOX.md), [docs/lanes/](docs/lanes/): the other lanes.
- [VALIDATION.md](VALIDATION.md), [DECISIONS.md](DECISIONS.md), [DEVELOPMENT_QUEUE.md](DEVELOPMENT_QUEUE.md), [ecosystem_map.md](ecosystem_map.md).

## Releases

`v0.4.2-thox.1` is a pre-release: notes and source, no binaries. No release build has been made or tested. See [Releases](https://github.com/Thox-ai/ThoxDive/releases).

## Agent handoff

Agents: start at [.agents/HANDOFF.md](.agents/HANDOFF.md).

## License

`MIT OR Apache-2.0`, the same terms as upstream ([LICENSE-MIT](LICENSE-MIT), [LICENSE-APACHE](LICENSE-APACHE)). THOX.ai LLC notices and every upstream attribution are in [NOTICE.md](NOTICE.md). THOX names and marks are not licensed by this repository.

---

The upstream README follows unchanged.

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/deskdive-logo-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/deskdive-logo-light.png">
  <img alt="DeskDive" src="assets/deskdive-logo-light.png" width="300">
</picture>

# DeskDive

**Native Rust open-source desktop control for Linux, macOS, and Windows.**
**Any model. One ~10–14 MB binary. Instant physical takeover and local confirmation.**

<sub>Upgrading from v0.3? Read the <a href="https://github.com/lymvista/DeskDive/discussions">v0.4.0 upgrade and architecture guide in Discussions</a>.</sub>

<p>
  English |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="docs/i18n/README.ja.md">日本語</a> |
  <a href="docs/i18n/README.ko.md">한국어</a> |
  <a href="docs/i18n/README.es.md">Español</a> |
  <a href="docs/i18n/README.pt-BR.md">Português</a> |
  <a href="docs/i18n/README.ru.md">Русский</a>
</p>

<p>
  <a href="https://github.com/lymvista/DeskDive/releases/tag/v0.4.2"><img alt="Release v0.4.2" src="https://img.shields.io/badge/release-v0.4.2-D94E28?style=flat-square"></a>
  <a href="LICENSE-MIT"><img alt="License: MIT OR Apache-2.0" src="https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-111214?style=flat-square"></a>
  <img alt="Platforms" src="https://img.shields.io/badge/platform-Linux%20|%20macOS%20|%20Windows-555555?style=flat-square">
  <a href="skills/deskdive/SKILL.md"><img alt="Works with Claude Code, Codex, OpenCode, Cursor" src="https://img.shields.io/badge/works%20with-Claude%20Code%20|%20Codex%20|%20OpenCode%20|%20Cursor-111214?style=flat-square"></a>
</p>

<img alt="DeskDive driving Google Chrome and Excalidraw with click-through HUD exclusion, destructive review gate, and instant stop" src="assets/deskdive-demo.gif" width="880">

<sub>Live X11 capture driving Google Chrome + Excalidraw: click-through HUD excluded from frames, explicit `Confirm action?` gate on canvas reset, `10.74 ms` Stop ack, and `15.89 ms` Cancel ack.</sub>

</div>

DeskDive gives any AI model (or existing coding agent) low-latency screen observation, pointer/keyboard control, and click-through overlays with no Electron shell and no CUDA requirement. Physical mouse or keyboard input pauses execution immediately, and risky actions wait for a local `Confirm` click that external MCP clients cannot approve or bypass.

---

## Install

### Set up with your coding agent

Paste this into Claude Code, Codex, OpenCode, or Cursor (or add the skill directly with `npx skills add lymvista/DeskDive`):

```text
Read https://raw.githubusercontent.com/lymvista/DeskDive/main/skills/deskdive/SKILL.md and set up DeskDive for me. Install the binary, run `deskdive doctor --json`, and register it with `deskdive connect <claude-code|codex|opencode|cursor|antigravity>` without changing existing providers or environment variables.
```

### Install directly

```sh
# Linux or macOS (Linux release archives include Wayland support)
curl -fsSL https://raw.githubusercontent.com/lymvista/DeskDive/main/scripts/install.sh | sh

# From source (Rust 1.89+; add --features wayland on Linux)
cargo install --locked --git https://github.com/lymvista/DeskDive
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/lymvista/DeskDive/main/scripts/install.ps1 | iex
```

Official prebuilt binaries and `SHA256SUMS` are published only on [GitHub Releases](https://github.com/lymvista/DeskDive/releases) and indexed at [lymvista.github.io/DeskDive](https://lymvista.github.io/DeskDive/). Third-party download websites and community packages are unaffiliated and may point to older releases; verify downloads against the release `SHA256SUMS` before running them.

<details>
<summary>Direct v0.4.2 release downloads and first-run platform notes</summary>

| Platform | Archive (`SHA256SUMS` alongside) | Target triple |
| --- | --- | --- |
| Windows x64 | [`deskdive-x86_64-pc-windows-msvc.zip`](https://github.com/lymvista/DeskDive/releases/download/v0.4.2/deskdive-x86_64-pc-windows-msvc.zip) | `x86_64-pc-windows-msvc` |
| macOS Apple Silicon | [`deskdive-aarch64-apple-darwin.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.4.2/deskdive-aarch64-apple-darwin.tar.gz) | `aarch64-apple-darwin` |
| macOS Intel | [`deskdive-x86_64-apple-darwin.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.4.2/deskdive-x86_64-apple-darwin.tar.gz) | `x86_64-apple-darwin` |
| Linux x86_64 | [`deskdive-x86_64-unknown-linux-gnu.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.4.2/deskdive-x86_64-unknown-linux-gnu.tar.gz) | `x86_64-unknown-linux-gnu` |
| Linux ARM64 | [`deskdive-aarch64-unknown-linux-gnu.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.4.2/deskdive-aarch64-unknown-linux-gnu.tar.gz) | `aarch64-unknown-linux-gnu` |

- **Windows**: Binaries are not Authenticode-signed yet. Verify against [`SHA256SUMS`](https://github.com/lymvista/DeskDive/releases/download/v0.4.2/SHA256SUMS) and click **More info -> Run anyway** if SmartScreen prompts.
- **macOS**: Clear quarantine (`xattr -d com.apple.quarantine "$(command -v deskdive)"`) after checking `SHA256SUMS`, then grant Screen Recording and Accessibility. See [docs/macos.md](docs/macos.md).
- **Linux X11 / Wayland**: Release archives include `--features wayland` and target `GLIBC 2.39` (Ubuntu 24.04). KDE Plasma users should run `deskdive register` once. See [docs/wayland.md](docs/wayland.md).

</details>

---

## Usage

| Mode | Start command | Description |
| --- | --- | --- |
| **Standalone** | `deskdive ui`<br>`deskdive run --text-only` | 3-step first-run wizard, 8 UI languages (incl. German & Russian), 4-view terminal console (`Live`, `Models`, `Activity`, `System`), optional local screen recording, voice or text sessions. |
| **Coding agent MCP** | `deskdive connect claude-code`<br><sub>Also: `codex`, `opencode`, `cursor`, `antigravity`</sub> | Registers `deskdive mcp` without changing existing providers (6 tools: `desktop_observe`, `desktop_act`, `overlay_annotate`, `session_status`, `session_resume`, `session_stop`). |
| **CLI &amp; local ACP** | `deskdive doctor --json`<br>`deskdive uplink list` | 19 commands with `--json` (`provider`, `credential`, `daemon`, `session`, `record`, `memory`, `usage`, `history`) plus local ACP uplinks for `qwen`, `gemini`, `claude-agent-acp`, `codex-acp`, and `qodercli`. |

Full walkthroughs and examples live in [docs/cli-and-tui.md](docs/cli-and-tui.md) and [docs/configuration.md](docs/configuration.md). To inspect your machine without API keys, run `deskdive doctor --json` or `deskdive self-check`.

---

## Architecture

![DeskDive v0.4 four-layer architecture](assets/deskdive-how-it-works.png)

DeskDive is split into four layers: entry points (`ui`, `cli`, `mcp`, `uplink`, native HUD/tray), a single-writer resident daemon with local safety gating, a 5-role inference router (`Speech`, `Brain`, `Decide`, `Motor`, `Verify`, where only `Brain` is required and default motor/verify run with zero CUDA), and four unified desktop backends (`X11`, `Wayland`, `macOS`, `Windows`). See [docs/architecture.md](docs/architecture.md) and the [v0.4.0 architecture note](https://lymvista.github.io/DeskDive/notes/v0-4-architecture/).

---

## Safety and data boundary

- **Physical takeover**: Moving your mouse past deadband or pressing any key pauses automation immediately and releases held inputs.
- **Instant stop**: Double `Escape` or clicking HUD `Stop` halts the session right away.
- **Local `Confirm` gate**: Risky actions pause until you click `Confirm` on the local desktop overlay. MCP callers and synthetic events cannot approve it. When a Wayland pointer backend cannot verify physical input origin, confirmation cards return `Unavailable`.
- **HUD exclusion**: DeskDive omits its own floating overlay from screenshot frames.

| Mode | Data leaving the machine | Destination |
| --- | --- | --- |
| `doctor` / `self-check` / `bench` | None (TCP check only for configured endpoints) | Local machine |
| Local `Ollama` + Whisper + `direct` / `os` | None | `127.0.0.1` / your LAN |
| Turn-based API (`DeepSeek`, OpenAI-compat, Anthropic) | HUD-excluded screenshots + prompt text | Configured endpoint |
| Live voice + screen (`Gemini 4 Live`, `Qwen Omni`) | Microphone audio + periodic frames | Configured realtime API |

---

## DeskDive vs OpenAI Skydive

![DeskDive v0.4 compared with OpenAI Skydive](assets/deskdive-benchmarks.png)

| Dimension | DeskDive | OpenAI Skydive |
| --- | --- | --- |
| **License** | `MIT OR Apache-2.0` | Proprietary |
| **Models** | Any model across 5 swappable roles | OpenAI models only |
| **Platforms** | Linux (X11 &amp; Wayland), macOS, Windows | macOS &amp; Windows ChatGPT app (no Linux) |
| **Distribution &amp; cost** | Single ~10–14 MB binary; $0 local or BYO keys | ChatGPT Pro (`$100–$500/mo`) or Business Premium (`$125/mo`); Plus / Business Standard 1 hr/wk promo until Jan 2, 2027 |
| **Interfaces** | TUI (8 languages), 19-command CLI (`--json`), MCP, local ACP | Consumer desktop UI |

*Comparison details as of December 20, 2026.*

---

## Verified across 4 desktop environments

| Environment | Binary size | Measured highlights | Support scope |
| --- | --- | --- | --- |
| **Linux X11** | `13.8 MiB` | `5.74 ms` 1080p capture, `10.74 ms` Stop ack, `24.83 ms` Dexter pointer | Full capture, input, HUD, and confirmation; GPU workers optional |
| **Linux Wayland** | `13.8 MiB` | KWin `ScreenShot2` `21.24 ms`, Sway live scale `1.0 <-> 1.5` | Built into Linux releases; confirmation stays fail-closed where physical origin is unavailable (`--session x11` uses XWayland) |
| **macOS Apple Silicon** | `10.2 MiB` | `5.57–10.63 ms p50` takeover release across 5 cases (Apple M4) | Clear quarantine and grant Screen Recording + Accessibility |
| **Windows 10/11** | `11.4 MiB` | Layered HUD (`100%`/`150%` DPI), tray recovery, `~872 ms` daemon start from TUI | Simultaneous mixed-DPI multi-monitor scoped for `v0.4.x` |

Complete methodology, Decider benchmarks, and platform notes live in [docs/benchmarks.md](docs/benchmarks.md).

---

## Documentation and community

- **Guides**: [Architecture](docs/architecture.md) · [Configuration (`v1` &amp; `v0.3` migration)](docs/configuration.md) · [CLI, TUI &amp; ACP](docs/cli-and-tui.md) · [Benchmarks &amp; notes](docs/benchmarks.md) · [macOS](docs/macos.md) · [Wayland &amp; X11](docs/wayland.md)
- **Web &amp; AI index**: [Website](https://lymvista.github.io/DeskDive/) · [v0.4.0 Architecture Note (7 languages)](https://lymvista.github.io/DeskDive/notes/v0-4-architecture/) · [`llms.txt`](https://lymvista.github.io/DeskDive/llms.txt) · [`SKILL.md`](skills/deskdive/SKILL.md)
- **Community &amp; governance**: [Discussions](https://github.com/lymvista/DeskDive/discussions) · [CONTRIBUTING.md](CONTRIBUTING.md) · [GOVERNANCE.md](GOVERNANCE.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [ACCESSIBILITY.md](ACCESSIBILITY.md) · [SECURITY.md](SECURITY.md) · [Code signing policy](SECURITY.md#code-signing-policy) · [NOTICE](NOTICE) · [`MIT`](LICENSE-MIT) OR [`Apache-2.0`](LICENSE-APACHE)
