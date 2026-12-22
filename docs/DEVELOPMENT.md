# ThoxOSDive development

This file covers the THOX additions. For the upstream design read [architecture.md](architecture.md) first; nothing there is replaced.

## Ecosystem frame

- **Parent product:** ThoxOS and the THOX device line. ThoxOSDive is the desktop-control agent for that line.
- **Upstream dependency:** [lymvista/DeskDive](https://github.com/lymvista/DeskDive), MIT OR Apache-2.0. Fork point `c1702349` (2026-12-22, v0.4.2).
- **Model dependency:** ThoxQwen3.8-2B-Reason through Ollama's `/api/chat`, or any OpenAI-compatible local server.
- **Downstream consumers:** the ThoxKey host launcher (DQ-05) and an on-device ThoxMini build (DQ-06). Neither exists yet.
- **Data boundary:** with the shipped preset the only network peer is `127.0.0.1`. A text-only Brain sends window titles, app names and typed-task text to that endpoint, and never an image.

The full map is in [ecosystem_map.md](../ecosystem_map.md).

## What the fork adds

```mermaid
flowchart LR
  subgraph Desktop["Desktop backend (unchanged)"]
    OBS["Observation: frame, active window, pointer"]
  end
  subgraph Exchange["src/models/exchange/bounded.rs"]
    SW{"vision enabled?"}
    IMG["media::jpeg + attach_image (upstream path)"]
    TXT["sight::describe + attach_scene"]
    GATE["tool gate: sight::tool_allowed, else sight::reject"]
  end
  subgraph Chat["src/models/brain/chat.rs"]
    SYS["system text: sight::instructions"]
    REQ["/api/chat or /chat/completions"]
  end
  OBS --> SW
  SW -- yes --> IMG --> REQ
  SW -- no --> TXT --> SYS --> REQ
  REQ --> GATE
  GATE -- "key, text, wait, semantic_action" --> CTRL["Control gate and desktop input (unchanged)"]
  GATE -- "anything else" --> REQ
```

| File | Role |
|---|---|
| `src/models/brain/sight.rs` | New. The text screen state, the text-only instructions, the allowed tool set, the refusal for anything else, and the repair of two small-model slips (`normalize`). Unit tests inside. |
| `src/config/mod.rs` | `ProviderConfig.vision: Option<bool>`. |
| `src/models/brain/media.rs` | `Vision.enabled`, set from the provider. |
| `src/models/brain/mod.rs` | Registers `sight`; realtime brains reject `vision = false`. |
| `src/models/brain/chat.rs` | `text_scene` and `attach_scene` for the chat codec; system message for a text-only Brain; an empty tool list is left out of the request. |
| `src/models/exchange/bounded.rs` | `Codec::text_scene` and `Codec::attach_scene` with safe defaults; the turn uses text instead of a JPEG; tools are narrowed; blind pointer calls are refused; no image is counted in usage. |
| `tests/text_brain_suite.rs` | New. Wire-level tests against a local stand-in server. |
| `deskdive.thox.toml` | New. The preset. |
| `scripts/thox/` | New. The virtual-display session check and its stand-in model server. |

Design rules the change follows:

1. **Off by default.** Without `vision = false` the upstream screenshot path runs. `the_default_brain_still_sends_the_screenshot_and_every_tool` pins that the default Brain still sends the image and the full tool list.
2. **Small surface.** Five upstream source files are touched, each with a first-line notice. New behaviour lives in one new module so upstream merges stay cheap.
3. **Fail closed.** Adapters that cannot carry the text state refuse to build. A pointer call from a blind model is refused, never executed.
4. **Untrusted text stays data.** Window titles are clipped and JSON-quoted on a single line.

## Setup

Rust 1.89 or newer. The Linux x86_64 build recorded in VALIDATION.md needed no extra system packages. Xvfb is needed only for `scripts/thox/xvfb-session-check.sh`. Platform notes for macOS and Wayland are in the upstream guides.

## Build and test

```bash
cargo check --tests --locked                    # compile everything, including tests
cargo test --locked --lib sight                 # unit tests for the new module
cargo test --locked --test text_brain_suite     # wire tests for the text-only Brain
cargo test --locked --no-fail-fast              # full suite
bash scripts/thox/xvfb-session-check.sh         # one real session on a virtual X11 display (Linux)
```

There is no hosted CI for this repository. Checks run locally and their results are recorded in [VALIDATION.md](../VALIDATION.md).

## Branching and commits

- THOX work lands on `main`, on top of upstream history.
- Sync with upstream by merging `lymvista/DeskDive` `main` into `main`, then rerun the full suite and the session check.
- Commit messages follow upstream's conventional style, for example `feat(models): ...`, `docs: ...`.
- Keep THOX changes to upstream files minimal and marked. Put new behaviour in new files where possible.
- After every commit, update the docs the commit made stale and `.agents/HANDOFF.md`.

## Work log

| Date | Change |
|---|---|
| 2026-12-22 | Fork created at upstream `c1702349`. Text-only Brain (`vision = false`), THOX preset, tests, session check, THOX documentation set. |
| 2026-12-22 | First live sessions with ThoxQwen3.8-2B-Reason. Changes they forced: instructions rewritten as explicit routes, `stop` withheld, missing `expected_effect` filled, scheme-less addresses repaired, empty tool list omitted. Scored results recorded in VALIDATION.md. |

## Known limits

- The model is the limit. ThoxQwen3.8-2B-Reason completes few multi-step tasks in live sessions (VALIDATION.md). It was trained for short reasoning answers and single tool calls, not for desktop sequences.
- After an action the next screen state can lag: a title that changes a moment later is seen one turn late.
- Keyboard and semantic actions only. No pointer targeting in text-only mode.
- The screen state names the active window only. It does not list other windows, controls or on-screen text.
- Run on Linux X11 only, on a virtual display with a test browser. macOS, Windows and Wayland are not run.
- The binary and crate are still named `deskdive`.
- No release build and no release yet. The screenshots in `docs/previews/` come from the virtual display.

The exact evidence and its limits are in [VALIDATION.md](../VALIDATION.md).

## Roadmap

In order, with IDs from [DEVELOPMENT_QUEUE.md](../DEVELOPMENT_QUEUE.md):

1. Make the model able to do the job: named keyboard routines as tools, and a model trained on desktop sequences (DQ-12, DQ-13).
2. Live sessions on macOS, then Windows and a Linux desktop (DQ-01, DQ-02).
3. Element map so a text-only Brain can click on named controls (DQ-03).
4. Automatic text-only detection from Ollama model capabilities (DQ-04).
5. ThoxKey delivery and an on-device ThoxMini build (DQ-05, DQ-06).
6. First formal release (DQ-08).
