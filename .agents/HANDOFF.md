# Agent Handoff: ThoxDive

Last verified: 2026-12-22 by Odette Lark (renamed tree: full suite, linter, profiles, session check, fresh clone, ThoxDesk companion connection; after the second ThoxMindDive merge: full suite, linter, formatting, companion Python tests) Also 2026-12-22 at `03d0e57`: native Mac build and text-mode logic tests, seven recorded sessions with the real model.
Policy: THOX-REPO-001 v1.0

This repository is public. Keep credentials, internal host names, private repository contents and device identifiers out of every file here, including this one.

## ThoxDive

- This is the one THOX engine repository (DECISIONS D-20, D-21). It started from ThoxOSDive `ff39141` and merged ThoxMindDive `18dce07` (and again at `c4aa5ec`, D-26), ttracx/DeskDive `2f13fb4`, ThoxBareDive `0d1f62d` and ThoxOSDeskDive `847461b`.
- Combined tree: full suite 1,537 passed, 2 failed (both also fail on untouched upstream here), 8 ignored, after the second ThoxMindDive merge (VALIDATION T12; 1,532 before it). VALIDATION.md, section ThoxDive.
- ThoxMind lane, merged at `c4aa5ec`: `decide_risk_budget_ms` above 2500 now takes effect (`ControlConfig::risk_advice_wait`), and the `thoxmind` provider has `typed_text = "read" | "withhold"`, default `read`. Checked against a live ThoxMind daemon on this binary (VALIDATION T15).
- Each other lane's handoff, as merged, is under `docs/lanes/<lane>/.agents/HANDOFF.md`. Read the one for the lane you are working on. The Status section below is the text-only Brain lane.
- New engine work lands here. All five old forks carry a note that ThoxDive supersedes them (D-25). Other lanes may still push to them: fetch and merge their heads before assuming this tree has everything.
- Open, in order: DQ-21 (point the lanes here), DQ-23 (each lane's acceptance checks on the merged binary), DQ-22 (one set of guides), DQ-17 (ground each call in the request), DQ-01 (a person-run session on a Mac).

- Renamed 2026-12-22 (D-24): the crate, library, binary and command are `thoxdive`; env prefix `THOXDIVE_`; config in `~/.config/thoxdive/thoxdive.toml`. Builds natively on Apple silicon with the text-mode logic tests passing (VALIDATION T13). Not compiled on Windows since the rename (DQ-25).
- Recorded sessions, screens and a cut video: `docs/previews/sessions-2026-12-22/` (VALIDATION T14). Repeat with `scripts/thox/live/record_scenes.sh` and `cut_scenes.py`. Public captures use one fresh browser per session with no route to remote hosts (D-28).
- Published 2026-12-22 as an internal engineering preview on the THOX website, page `/news/thoxdive` (D-27), checked live: page, video, captions and images load, and the home carousel shows the slide. The page takes its numbers from this repository: change VALIDATION first, then the page.
- First tag: `v0.4.2-thox.1` at `3ee0da6`, published 2026-12-22 as a GitHub pre-release with notes and the recorded-sessions pack, no binaries (D-29). No release build has been made.
- Newly open: DQ-28 (the model keeps asking for steps after the job is done), DQ-29 (a person-run session that clicks Confirm).
- Naming (D-30): in public copy the product is ThoxDive. DeskDive names only the upstream project. Lane screens that still show DeskDive are DQ-30.

## Status

- Done:
  - Fork of lymvista/DeskDive at upstream `c1702349` (v0.4.2).
  - Text-only Brain selected by provider option `vision = false`: text screen state, four tools (`routine`, `key`, `text`, `wait`), blind pointer calls refused, system text for the model.
  - Named routines (`src/models/brain/routines.rs`): 23 jobs rewritten into the chord for the host OS or a native semantic action. `finish_on_success` dropped for a text-only Brain. An immediate repeat of a named job or typed text ends the turn.
  - Guarded click review merged from the ThoxDesk lane: `thoxdive mcp --thox-review` (`src/mcp.rs`, `src/main.rs`, `src/control/`). One proposed left click, confirmed by a person.
  - Preset `thoxdive.thox.toml` for `Thox-ai/thoxqwen3.8-2b-reason:thoxkey` on local Ollama, `step_confirm` by default.
  - Tests: 24 unit tests in `src/models/brain/sight.rs` and `routines.rs`, 14 tests in `tests/text_brain_suite.rs`, `thox_review` test in `tests/mcp_suite.rs` (34 in that suite), session check `scripts/thox/xvfb-session-check.sh`.
  - Live sessions with ThoxQwen3.8-2B-Reason on Linux X11 through `scripts/thox/live/`. Mechanism works. Model passed 8 of 16 scored runs with routines and the repeat guard, 6 of 10 on the first five tasks, up from 3 of 10 (VALIDATION.md L9 to L13, `docs/evidence/`).
  - Changes the live runs forced: explicit routes in the instructions, `stop` withheld, missing `expected_effect` filled, scheme-less addresses repaired.
  - Real screenshots in `docs/previews/`.
  - THOX documentation set, decision log, queue, validation record, ecosystem map.
- In progress: nothing.
- Next, in order: DQ-17 (ground each call in the request; K3 typing fell to 0 of 2 when routines arrived), DQ-01 (a person on a Mac with the shipped `step_confirm` preset, clicking Confirm by hand, on the eight tasks), DQ-18 then DQ-13 (export sessions, train a model for this job), DQ-19 (the owner names one engine repository for the five THOX forks), DQ-20 (ThoxDesk builds against this engine). The website page stays held (D-13, D-19).

## Key files

| Path | Role |
|---|---|
| `src/models/brain/sight.rs` | All text-only Brain logic: state line, instructions, tool set, refusal |
| `src/models/exchange/bounded.rs` | Where a turn chooses text over a JPEG, narrows tools and refuses blind pointer calls |
| `src/models/brain/chat.rs` | Chat codec: `attach_scene`, system message |
| `src/models/brain/media.rs`, `src/config/mod.rs` | `Vision.enabled` and `ProviderConfig.vision` |
| `tests/text_brain_suite.rs` | Wire contract tests against a stand-in server |
| `thoxdive.thox.toml` | The preset. A test loads this exact file. |
| `scripts/thox/xvfb-session-check.sh` | One real session on a virtual X11 display against `stand_in_model.py` |
| `scripts/thox/live/` | Live harness: real model, audit tap, screenshots, scoring from the browser's own state |
| `docs/evidence/2026-12-22-live-sessions.json` | Scored live results, per run, with the calls the model made |
| `VALIDATION.md` | Claim limits. Read before writing any public statement. |
| `DECISIONS.md`, `DEVELOPMENT_QUEUE.md`, `ecosystem_map.md` | Decisions, open work, connections |

## Conventions

- Naming: product ThoxOSDive, binary and crate `thoxdive` (D-05). New THOX code goes in new files where possible; edits to upstream files stay small and the file keeps its first-line THOX notice.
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
- Open for Tommy: rename the binary or keep `thoxdive` (D-05); licence choice for THOX changes (D-06); whether the upstream workflow files should be removed from the fork.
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
