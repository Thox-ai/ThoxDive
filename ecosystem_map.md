# Ecosystem map: ThoxOSDive

Where ThoxOSDive sits and what it connects to. "Exists" means present in this repository today. "Queued" points at an item in [DEVELOPMENT_QUEUE.md](DEVELOPMENT_QUEUE.md).

```mermaid
flowchart TB
  UP["lymvista/DeskDive (upstream, MIT OR Apache-2.0)"]
  subgraph TOD["ThoxOSDive (this repository)"]
    CORE["DeskDive core: daemon, safety gate, desktop backends"]
    SIGHT["Text-only Brain: vision = false"]
    PRESET["deskdive.thox.toml"]
  end
  MODEL["ThoxQwen3.8-2B-Reason (text, tools, thinking)"]
  OLLAMA["Ollama on the same machine, 127.0.0.1"]
  HOST["Linux, macOS or Windows desktop"]
  KEY["ThoxKey: carries binaries and preset (queued, DQ-05)"]
  MINI["ThoxMini on-device build (queued, DQ-06)"]
  MAP["Element map for pointer targeting (queued, DQ-03)"]

  UP -- "merge main" --> CORE
  PRESET --> SIGHT
  SIGHT -- "/api/chat: text state + 4 tools (routine, key, text, wait)" --> OLLAMA
  OLLAMA --> MODEL
  CORE -- "keys, typed text, semantic actions" --> HOST
  HOST -- "active window metadata" --> SIGHT
  KEY -. "launches on" .-> HOST
  MINI -. "runs" .-> TOD
  MAP -. "extends" .-> SIGHT
```

## Layers

| Layer | In this slice | State |
|---|---|---|
| AI | ThoxQwen3.8-2B-Reason as Brain through Ollama; text screen state; four-tool set; blind-click refusal; repair of two model slips; `think: false` | Exists. Run live with the model on Linux X11: the mechanism works, the model completes few tasks (VALIDATION.md). |
| Backend | DeskDive daemon, control gate, desktop backends, provider routing; new provider option `vision` | Exists. Upstream code unchanged apart from the marked edits. |
| Frontend | DeskDive HUD, tray, Confirm card and terminal UI, unchanged. Preset defaults to `step_confirm`. | Exists upstream. No THOX styling yet. |

## Connections

| Connection | Direction | Contract | State |
|---|---|---|---|
| Upstream DeskDive | in | Git merge of `main` | Fork point `c1702349`, no sync yet (DQ-11) |
| Ollama | out | `POST /api/chat`, NDJSON stream, native `tool_calls`, `think: false`, `keep_alive` | Exists |
| OpenAI-compatible local server | out | `POST /v1/chat/completions`, SSE | Exists |
| Desktop | both | DeskDive desktop driver: observe, apply | Exists upstream |
| ThoxKey | in | Binaries and preset on the card, launcher in ThoxOS | Queued (DQ-05) |
| ThoxMini | host | Linux ARM64 build, `:thoxmini` tag | Queued (DQ-06) |
| MCP hosts | in | DeskDive's MCP server, unchanged | Exists upstream. The text-only Brain applies to standalone `deskdive run`, not to MCP callers, which bring their own model. |

## Data boundaries

- With the shipped preset the only endpoint is `http://127.0.0.1:11434`.
- A text-only Brain sends: the user's typed request, the active window's title and app name, whether the focused control accepts text, tool results. It sends no image.
- No credentials are needed for a local endpoint, and none are stored by the preset.
- No model weights are stored in this repository.

## Added 2026-12-22

- **Guarded click review.** `deskdive mcp --thox-review` is the engine side of a guiding companion: the companion observes, proposes one click, and a person confirms it. Upstream of it: an MCP client. Downstream: the same control gate and confirmation card as every other action.
- **ThoxDesk** (separate THOX repository) is the first intended client of that mode. It carries the companion and its device integration. This repository carries the engine only.
- **Sibling forks.** Thox-ai/ThoxOSDeskDive, Thox-ai/ThoxBareDive, Thox-ai/ThoxMindDive and ttracx/DeskDive sit on the same upstream commit. See DEVELOPMENT_QUEUE.md DQ-19.

## ThoxDive (2026-12-22)

This repository is now the shared engine. Parent: THOX desktop control. Upstream: lymvista/DeskDive, and a local model runtime on the host (Ollama) or a ThoxMind daemon. Downstream consumers, one per merged lane: a ThoxKey host through the text-only Brain and the ThoxDesk companion (click review), ThoxMini Desk Edition through the remote-viewer support, ThoxBare through its uplink preset, and ThoxMind through the decision provider. Data boundary: every THOX profile in `presets/` points at 127.0.0.1.

```mermaid
flowchart LR
  UP[lymvista/DeskDive] --> TD[ThoxDive engine]
  TD --> KEY[ThoxKey host: text-only Brain, routines]
  TD --> DESK[ThoxDesk companion: click review]
  TD --> MINI[ThoxMini Desk Edition: remote viewer]
  TD --> BARE[ThoxBare: uplink preset, HUD tokens]
  TD --> MIND[ThoxMind: decision provider]
  OLL[Local model runtime on the host] --> TD
```

