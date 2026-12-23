> In ThoxDive this lane's default profile is `presets/thox-vision.toml`. The file `thoxdive.thox.toml` at the repository root is the text-only ThoxKey profile.

# THOX preset build

This fork of [lymvista/DeskDive](https://github.com/lymvista/DeskDive) (MIT OR Apache-2.0) carries the THOX patch set: local-first presets for THOX's own Ollama models, so DeskDive runs entirely on your machine with no API keys and no data leaving 127.0.0.1. Your AI. Your Data. Your Rules.™

Upstream stays the `upstream` remote. The THOX patch set is deliberately small so it can rebase onto upstream releases: one wizard preset, two ready-made config files, and this document.

## What changed vs upstream

1. First-run wizard (`src/tui/setup.rs`): a new first preset, **THOX (local Ollama: Thox-ai/thoxopen-vision-heretic)**. Choosing it opens the Ollama provider form prefilled with the THOX Brain model and `thinking = false`. All upstream presets remain unchanged.
2. `thoxdive.thox.toml`: default THOX routing (below).
3. `thoxdive.thox-quality.toml`: 12B quality profile for desktop / ThoxUltra-class hosts.
4. `docs/THOX.md`: this file.

## Model routing and why

DeskDive's Brain role receives screenshots and emits tool calls, so Brain needs vision + tools in one model. Pull counts are from ollama.com/Thox-ai sorted by popular, checked 2026-12-22.

| Role | Model | Why |
|---|---|---|
| Brain (default) | `Thox-ai/thoxopen-vision-heretic` | Only top THOX model with vision + tools + thinking. Q4_K_M, measured peak RAM 4,086 MB, tool calls 97.3% native (THOX eval 2026-12-03). Fits ThoxMini, ThoxClip, and ThoxKey hosts. |
| Brain (quality) | `Thox-ai/thoxnova-12b-agent` | Agent fine-tune on Gemma-4-12B-IT, vision + tools + thinking, ~7.6 GB. Desktop tier. |
| Decide / Verify | `Thox-ai/thoxqwen3.8-2b-reason` | THOX's most-pulled model (8,006 pulls). Text only, so it cannot be Brain, but its native tool-call rate is 100% and it is 1.3 GB at Q4_K_M. |
| Motor | `direct` (built in) | No GPU worker needed. |
| Speech | disabled | Enable a local Whisper endpoint if voice is wanted. |

Upgrade path: `Thox-ai/thoxdecide-3b` (vision, purpose-built ThoxMind decider) for the Decide role once the Brain loop is proven live.

## Run it

```sh
ollama pull Thox-ai/thoxopen-vision-heretic
ollama pull Thox-ai/thoxqwen3.8-2b-reason
thoxdive run --config thoxdive.thox.toml
```

Or run `thoxdive ui` and pick the THOX preset in the wizard.

## Safety posture

The default THOX profile sets `execution_mode = "step_confirm"`: every action waits for the local Confirm click. That matters because the default Brain is a minimal-refusal (abliterated) build that is THOX-configured, not THOX-trained, and its measured exact tool-call match is 52.7%. Do not switch the THOX default to `standard` until a supervised DeskDive task run with this model is measured. DeskDive's own gates (physical takeover pause, instant stop, local-only Confirm) are unchanged from upstream.

## Honest status

Verified 2026-12-22: `cargo check` clean; full test suite passes except one `host_suite` test that needs a live GUI display and fails identically on pristine upstream in a headless SSH session; both THOX configs parse and resolve through the built binary (`config show`); release binary `thoxdive 0.4.2` (macOS Apple Silicon) ships in fork release v0.4.2-thox.1. Not yet verified: a live screenshot-to-click DeskDive task completed by a THOX model. Model fit above rests on Ollama capability tags and THOX eval cards, not on a DeskDive task-completion benchmark.
