# ThoxDive development

ThoxDive is the shared THOX desktop-control engine. This guide covers the text-only Brain and the control path it shares with the other integrations. Start with the [quick start](QUICKSTART.md) for a runnable example and the [upstream architecture](architecture.md) for the underlying engine.

## Project boundaries

- The fork starts at [DeskDive](https://github.com/lymvista/DeskDive) v0.4.2, commit `c1702349`. Preserve upstream attribution and the MIT OR Apache-2.0 license choice. See [NOTICE.md](../NOTICE.md).
- The crate and main binary are both `thoxdive`. Use [ThoxDive](https://github.com/Thox-ai/ThoxDive) for new engine work. The [repository overview](../README.md) maps the five contributing projects.
- The shipped text presets use ThoxQwen3.8-2B-Reason on Ollama at `127.0.0.1:11434`. The Brain receives the task, tool results and active-window metadata. Treat window titles and typed text as potentially sensitive even with screenshots disabled.
- ThoxDesk has connected to this engine on a virtual display. The ThoxKey host launcher and on-device ThoxMini build have separate acceptance work in [the development queue](../DEVELOPMENT_QUEUE.md).

## How a grounded turn works

The provider option `grounded_steps = true` requires `vision = false`. Both the [ThoxKey profile](../presets/thoxkey-text.toml) and the [root preset](../thoxdive.thox.toml) opt in. Existing text-only configurations that omit the option retain the general keyboard tool set. The screenshot path has its own tool declarations.

The guard applies at the model boundary. Built-in commands handled locally before model routing still follow the normal control policy. Rust consumers constructing complete struct literals should add `grounded_steps: None` to `ProviderConfig` and `grounded_steps: false` to `Vision`, or inherit their defaults. No serialized field is required in older profiles.

The guard checks the model's proposal against an explicit English request. It never supplies a missing action. For example, if the user asks to type a note, a proposal to open a new tab must leave the desktop untouched. If the user asks to open an address and then type, the address must be requested, and typing must wait for the first step to succeed.

```mermaid
flowchart TD
  U[User request] --> P[Identify requested steps]
  P --> M[Offer the next tool]
  M --> V[Validate the proposal]
  V --> G{Matches next step?}
  G -->|No| R[Refuse without input]
  G -->|Yes| C[Apply normal control gates]
  C --> S{Successful result?}
  S -->|No or uncertain| X[Stop progression]
  S -->|Yes| L{Last step?}
  L -->|No| M
  L -->|Yes| F[End turn]
```

The guard examines the validated update after a routine expands to a shortcut or semantic action. The control layer still decides whether the action can run. In `step_confirm` mode the operator must physically confirm each action. Standard mode still holds risky actions for review. A successful final step ends the turn without another model request. Check application state separately when evaluating the result.

| File | Responsibility |
|---|---|
| [src/config/mod.rs](../src/config/mod.rs) | Provider settings and profile parsing |
| [src/models/brain/sight.rs](../src/models/brain/sight.rs) | Text observation, instructions, tool filtering and small-model repairs in `prepare` |
| [src/models/brain/routines.rs](../src/models/brain/routines.rs) | Canonical routine names and per-platform expansions |
| [src/models/brain/grounding.rs](../src/models/brain/grounding.rs) | Supported request forms and next-step matching |
| [src/models/brain/chat.rs](../src/models/brain/chat.rs) | Chat messages and text scene attachment |
| [src/models/exchange/bounded.rs](../src/models/exchange/bounded.rs) | Per-turn tool offers, proposal checks and result handling |
| [tests/text_brain_suite.rs](../tests/text_brain_suite.rs) | Wire-level tests against a local stand-in server |
| [scripts/thox/live/](../scripts/thox/live/) | Recorded model runs scored from browser state |

## Build and test

Use Rust 1.89 or newer. Run the focused checks first, then the full suite in an isolated test environment. Some desktop tests can open windows and send input.

```bash
cargo build --locked
cargo test --locked --lib -- sight routines grounding
cargo test --locked --test text_brain_suite
cargo fmt -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked --no-fail-fast
```

On Linux, run the stand-in session after building. It needs Python 3, Xvfb, `xvfb-run` and `xauth`.

```bash
bash scripts/thox/xvfb-session-check.sh
```

Use these checks when changing the guard or the model instructions.

1. Exercise the supported action, an unrelated proposal, an altered text or address, a failed result and a second proposal after the final step. Check that a title or typed payload cannot authorize another action.
2. Verify that the ordinary text-only path, guide mode and screenshot path keep their existing behavior. Keep confirmation and cancellation in the control layer.
3. Run the [live harness](../scripts/thox/live/README.md) on an isolated display with the real model when changing instructions, tool offers or repairs. Keep the task prompts fixed. Add new tasks for broader coverage.
4. Record the exact build, model, execution mode, browser outcome and any approval pauses in [VALIDATION.md](../VALIDATION.md). Separate a stand-in transport check from real model results. Use synthetic inputs and review any evidence for private data before committing it.

## Historical evidence and limits

The IDs below refer to the [validation record](../VALIDATION.md) for earlier builds.

| Evidence | What it establishes |
|---|---|
| L10, L12 | On December 22, 2026, the repeat guard build passed 8 of 16 browser runs. The typing and navigation-plus-typing tasks each failed twice. Some close and delete requests paused for confirmation. |
| T10, T13 | A ThoxDesk client connected on a virtual display. An Apple silicon Mac compiled the engine and ran selected logic tests. A person-confirmed desktop session needs separate evidence. |
| T14 | Recorded Linux X11 sessions showed extra proposals after successful browser actions. The grounded turn addresses that failure mode for supported requests. |
| [First prerelease](https://github.com/Thox-ai/ThoxDive/releases/tag/v0.4.2-thox.1) | The tag includes notes and recorded sessions. It shipped without binaries. |

The screen state describes the active window only, and a title change may arrive after the observation. A completed keyboard action alone cannot prove which application received the text. Text-only mode offers no pointer targeting. The companion's [click review](USER_GUIDE.md#desktop-and-companion-support) is a separate MCP mode.

## Contributing

Keep changes to upstream files small and retain source notices. Use conventional commit messages and merge reviewed work into `main`. When syncing [upstream](https://github.com/lymvista/DeskDive), run the full suite and the session check again. THOX records local checks in [VALIDATION.md](../VALIDATION.md). Update the [handoff](../.agents/HANDOFF.md), affected guides and [queue](../DEVELOPMENT_QUEUE.md) with the same change.

Follow DQ-17 and DQ-28 for request matching and turn completion. DQ-01, DQ-02 and DQ-29 track live desktop and physical confirmation checks. DQ-05 and DQ-06 cover device delivery. Keep these evidence categories separate when reporting readiness.
