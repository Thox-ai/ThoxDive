# Agent Handoff: ThoxOSDive

Last verified: 2026-12-22 by Odette Lark
Policy: THOX-REPO-001 v1.0

This repository is public. Keep credentials, internal host names, private repository contents and device identifiers out of every file here, including this one.

## Status

- Done:
  - Fork of lymvista/DeskDive at upstream `c1702349` (v0.4.2).
  - Text-only Brain selected by provider option `vision = false`: text screen state, five-tool set, blind pointer calls refused, system text for the model.
  - Preset `deskdive.thox.toml` for `Thox-ai/thoxqwen3.8-2b-reason:thoxkey` on local Ollama, `step_confirm` by default.
  - Tests: 7 unit tests in `src/models/brain/sight.rs`, 9 tests in `tests/text_brain_suite.rs`, session check `scripts/thox/xvfb-session-check.sh`.
  - THOX documentation set, decision log, queue, validation record, ecosystem map.
- In progress: nothing.
- Next: DQ-01 in `DEVELOPMENT_QUEUE.md`, a live session with the real model on a Mac. Until it passes, no claim about task success is allowed.

## Key files

| Path | Role |
|---|---|
| `src/models/brain/sight.rs` | All text-only Brain logic: state line, instructions, tool set, refusal |
| `src/models/exchange/bounded.rs` | Where a turn chooses text over a JPEG, narrows tools and refuses blind pointer calls |
| `src/models/brain/chat.rs` | Chat codec: `attach_scene`, system message |
| `src/models/brain/media.rs`, `src/config/mod.rs` | `Vision.enabled` and `ProviderConfig.vision` |
| `tests/text_brain_suite.rs` | Wire contract tests against a stand-in server |
| `deskdive.thox.toml` | The preset. A test loads this exact file. |
| `scripts/thox/xvfb-session-check.sh` | One real session on a virtual X11 display against `stand_in_model.py` |
| `VALIDATION.md` | Claim limits. Read before writing any public statement. |
| `DECISIONS.md`, `DEVELOPMENT_QUEUE.md`, `ecosystem_map.md` | Decisions, open work, connections |

## Conventions

- Naming: product ThoxOSDive, binary and crate `deskdive` (D-05). New THOX code goes in new files where possible; edits to upstream files stay small and the file keeps its first-line THOX notice.
- Commit style: upstream conventional commits (`feat(models): ...`, `docs: ...`), authored as sadie@thox.ai, directly on `main`.
- Test command: `cargo test --locked --no-fail-fast`. Fast loop: `cargo test --locked --test text_brain_suite && cargo test --locked --lib sight`.
- Build command: `cargo build --locked`.
- Session check: `bash scripts/thox/xvfb-session-check.sh` (Linux, needs Xvfb).
- Upstream sync: merge lymvista/DeskDive `main` into `main`, rerun the full suite and the session check, record the result in `VALIDATION.md`.
- No hosted CI. The upstream workflow files are kept for merge hygiene and are not the THOX gate.
- Evidence rule: a stand-in proves plumbing only. Never describe a stand-in result as a model result.

## Blockers and open questions

- No GitHub admin tooling was available when the fork was set up: repository description and topics are unset (DQ-10), and no release exists (DQ-08).
- `docs/previews/` has no screenshots. They must come from a real session (DQ-09), not from a mockup.
- Open for Tommy: rename the binary or keep `deskdive` (D-05); licence choice for THOX changes (D-06); whether the upstream workflow files should be removed from the fork.
- The model is text only as published. Pointer control needs either the element map (DQ-03) or a vision-capable THOX model (DQ-07).

## Compliance

| Section | State (present / partial / missing) |
|---|---|
| GitHub description and topics | missing (DQ-10) |
| Visibility | public, because GitHub forks of public repositories are public. THOX default is private; Tommy created the fork. |
| README with badges, quick start, layout, docs map, handoff pointer, licence | present, ThoxOSDive section above the upstream README |
| Preview screenshot | missing (DQ-09) |
| LICENSE | present, upstream `LICENSE-MIT` and `LICENSE-APACHE` kept |
| NOTICE.md with THOX.ai LLC notice and upstream attribution | present |
| Source headers | present on new and modified source files |
| docs/USER_GUIDE.md | present |
| docs/QUICKSTART.md | partial: Part 1 run, Part 2 (live model session) not run and labelled so |
| docs/previews/ | missing (DQ-09) |
| docs/DEVELOPMENT.md | present |
| .agents/HANDOFF.md | present |
| Formal release | missing (DQ-08), nothing shipped yet |
| Report email and archive | deferred to the end of this work stream |
