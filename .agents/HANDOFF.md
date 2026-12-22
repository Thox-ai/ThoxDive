# Agent Handoff: ThoxOSDive

Last verified: 2026-12-22 by Odette Lark (fresh clone at fa1b8f0: build, tests, session check, live harness smoke run)
Policy: THOX-REPO-001 v1.0

This repository is public. Keep credentials, internal host names, private repository contents and device identifiers out of every file here, including this one.

## Status

- Done:
  - Fork of lymvista/DeskDive at upstream `c1702349` (v0.4.2).
  - Text-only Brain selected by provider option `vision = false`: text screen state, four-tool set, blind pointer calls refused, system text for the model.
  - Preset `deskdive.thox.toml` for `Thox-ai/thoxqwen3.8-2b-reason:thoxkey` on local Ollama, `step_confirm` by default.
  - Tests: 9 unit tests in `src/models/brain/sight.rs`, 10 tests in `tests/text_brain_suite.rs`, session check `scripts/thox/xvfb-session-check.sh`.
  - Live sessions with ThoxQwen3.8-2B-Reason on Linux X11 through `scripts/thox/live/`. Mechanism works. Model passed 3 of 10 scored runs (VALIDATION.md, `docs/evidence/`).
  - Changes the live runs forced: explicit routes in the instructions, `stop` withheld, missing `expected_effect` filled, scheme-less addresses repaired.
  - Real screenshots in `docs/previews/`.
  - THOX documentation set, decision log, queue, validation record, ecosystem map.
- In progress: nothing.
- Next: the model is the limit, not the plumbing. DQ-12 (named keyboard routines as tools) is the cheapest likely gain; DQ-13 (a model trained on desktop sequences) is the real fix. DQ-01 (a person on a Mac) is still needed for the platform and the Confirm flow. Until a model passes a stated gate on a real desktop, no claim about task success is allowed (D-13).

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
| `scripts/thox/live/` | Live harness: real model, audit tap, screenshots, scoring from the browser's own state |
| `docs/evidence/2026-12-22-live-sessions.json` | Scored live results, per run, with the calls the model made |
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
- Evidence rule: a stand-in proves plumbing only. Never describe a stand-in result as a model result. Report mechanism and model separately.
- Live task rule: do not tune instructions or prompts to the five scored tasks. Add tasks instead.
- When changing `sight::instructions` or `sight::normalize`, rerun the live set and record it; unit tests cannot tell you whether a 2B model follows the text.

## Blockers and open questions

- No GitHub admin tooling was available when the fork was set up: repository description and topics are unset (DQ-10), and no release exists (DQ-08).
- `docs/previews/` screenshots come from the virtual display and show a test browser's own banner. Captures from a real desktop are still wanted (DQ-09).
- Open for Tommy: rename the binary or keep `deskdive` (D-05); licence choice for THOX changes (D-06); whether the upstream workflow files should be removed from the fork.
- The model is text only as published. Pointer control needs either the element map (DQ-03) or a vision-capable THOX model (DQ-07).

## Compliance

| Section | State (present / partial / missing) |
|---|---|
| GitHub description and topics | missing (DQ-10) |
| Visibility | public, because GitHub forks of public repositories are public. THOX default is private; Tommy created the fork. |
| README with badges, quick start, layout, docs map, handoff pointer, licence | present, ThoxOSDive section above the upstream README |
| Preview screenshot | present, from live sessions on a virtual display |
| LICENSE | present, upstream `LICENSE-MIT` and `LICENSE-APACHE` kept |
| NOTICE.md with THOX.ai LLC notice and upstream attribution | present |
| Source headers | present on new and modified source files |
| docs/USER_GUIDE.md | present |
| docs/QUICKSTART.md | partial: Parts 1 and 2 run, Part 3 (your own desktop) not run and labelled so |
| docs/previews/ | present (4 real screenshots); real-desktop captures open (DQ-09) |
| docs/DEVELOPMENT.md | present |
| .agents/HANDOFF.md | present |
| Formal release | missing (DQ-08), nothing shipped yet |
| Report email and archive | deferred to the end of this work stream |
