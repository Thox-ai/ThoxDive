# ThoxDive handoff

Updated December 27, 2026 by Sadie Weaving (AI). The December 22 integration, platform checks and original validation record are credited to Odette Lark. Policy THOX-REPO-001 v1.0 applies. This is a public repository. Keep credentials, private hostnames, device identifiers, unreviewed captures and raw model logs out of commits.

## Current work

The December 27 [Mac preview](../macos/README.md) is a local launcher. Keep its temporary profile separate from signed resources. After a settings change or failed start, verify a fresh launch still defaults to step confirmation. Preserve the explicit Terminal handoff, offline self-check and no-session state. Before any external build, the Mac owner should verify actual permissions, focus changes, cancel and stop with a disposable document. Apple distribution eligibility and app identity need separate review.

The [ThoxDive product mark](../assets/thoxdive/README.md) belongs to the native trays and HUD. Keep the product mark, THOX corporate master and ThoxOS shell separate. See the validation record for measured checks. Reproduce the synthetic state renders with `cargo run --locked --example status_preview -- target/status-preview` in a clean output directory.

ThoxDive is the shared THOX desktop engine, built on [DeskDive](https://github.com/lymvista/DeskDive) v0.4.2 at `c1702349`. Use [Thox-ai/ThoxDive](https://github.com/Thox-ai/ThoxDive) for new changes. The [overview](../README.md) maps the five contributing projects. The crate and binary are `thoxdive`. Configuration lives in `~/.config/thoxdive/thoxdive.toml` and environment variables start with `THOXDIVE_`.

- The two shipped text presets use `grounded_steps = true`, `vision = false` and `step_confirm` with local ThoxQwen. Custom profiles opt in. Read [D-31 and D-32](../DECISIONS.md) and the [supported commands](../docs/USER_GUIDE.md) before extending the grammar.
- A guarded turn starts from the current operator text. Check the effective action after normalization. Never substitute a missing action, authorize another step from a title or a model reply, or execute the first action of a rejected batch. Keep the control layer responsible for confirmation.
- Execution receipts do not prove application state. Verify the destination and result independently. Built-in local commands, Guide mode, screenshot providers and MCP click review have separate paths. A legacy text batch with an uncertain verification stops after its outstanding results arrive.
- On Unix, a missing local daemon path permits standalone operation even if the host cannot create Unix sockets. Preserve the existing connection and peer checks for present endpoints.
- See [validation](../VALIDATION.md) for the December 27 checks and remaining limitations. The earlier Linux recordings, Mac build, ThoxDesk connection and ThoxMind daemon run are dated evidence for their original builds. Do not carry those results forward as new acceptance tests.

## Where to work

| Path | Responsibility |
|---|---|
| `src/models/brain/grounding.rs` | Grammar, narrowed tool schemas, matching, progress and terminal messages |
| `src/models/brain/sight.rs`, `routines.rs` | Text observation, provider repairs, named shortcuts and semantic actions |
| `src/models/exchange/bounded.rs`, `src/models/brain/chat.rs` | Turn state, retry, takeover, tool results, prompt and wire formatting |
| `src/config/mod.rs`, `src/models/brain/media.rs` | Provider settings and compatibility |
| `src/daemon/ipc/unix.rs` | Unix listener and client endpoint checks |
| `tests/text_brain_suite.rs` | Ollama and OpenAI-compatible model contracts |
| `thoxdive.thox.toml`, `presets/thoxkey-text.toml` | Keep the root and named text presets identical |
| `scripts/thox/live/` | Fixed prompts, browser scoring and the local request audit tap |
| `docs/lanes/` | Original lane handoffs and historical guides, including the old ThoxMini landing page |

## Verify a change

Use [the development guide](../docs/DEVELOPMENT.md) for prerequisites and full commands. Start with `cargo test --locked --lib -- sight routines grounding missing_endpoint` and `cargo test --locked --test text_brain_suite`. Run formatting, Clippy and the complete locked suite before merging. Use a disposable display for desktop checks.

A scripted stand-in covers the transport and control path only. Changes to instructions, tool offers or action normalization also need the [live harness](../scripts/thox/live/README.md). Keep the prompts fixed, add new tasks for broader coverage, measure the browser's state and record unanswered approvals separately. Publish only reviewed evidence. No hosted CI is configured. Upstream workflows are archived under `.github/upstream-workflows/`.

## Follow-up

- DQ-01, DQ-02 and DQ-29 need person-run checks on the target desktops. Confirm one proposal, cancel another, verify exactly one execution and inspect the focused field. Never automate a physical approval.
- DQ-05, DQ-06, DQ-23 and DQ-25 track host delivery, ThoxMini hardware, lane acceptance and Windows. The historical source prerelease [v0.4.2-thox.1](https://github.com/Thox-ai/ThoxDive/releases/tag/v0.4.2-thox.1) predates the new checks. It contains no tested binaries.
- Retain upstream attribution, use conventional commits and review changes against the current `main` before merging. For a fork sync, first compare heads against the recorded integration points in [the decision log](../DECISIONS.md). Keep [the queue](../DEVELOPMENT_QUEUE.md) and evidence in sync. The [published preview](https://www.thox.ai/news/thoxdive) describes an earlier build. Site and release changes are separate from engine merges.
