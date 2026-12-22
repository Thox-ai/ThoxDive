# Agent Handoff: ThoxBareDive

Last verified: 2026-12-22 by Claude session for Tommy Xaypanya
Policy: THOX-REPO-001 v1.0

## Status
- Done: ThoxBare ACP uplink preset; TXF tokens on HUD, panel, companion and tray mark; preview frames; design notes.
- In progress: none.
- Next: one session on a real desktop with a physical click; decide on the companion figure, tray icon and product name in the console; first release after that run.

## Key files
| Path | Role |
|---|---|
| src/daemon/acp.rs | ACP presets, including thoxbare-acp |
| src/tui/setup.rs | PATH scan for presets |
| src/overlay/render.rs, src/overlay/panel/render.rs | HUD colours |
| src/overlay/companion/vector.rs, src/tray/linux.rs | Companion and tray mark colours |
| tests/preview_capture.rs | Writes docs/previews frames |
| docs/thoxbare.md, docs/DESIGN.md | User and design documents |

## Conventions
- Naming: crate and binary stay `deskdive` so upstream merges stay small.
- Commit style: imperative subject, body says what and why.
- Test command: `cargo test`. Adapter test: set THOXBARE_ACP_SCRIPT and THOXBARE_ACP_TEST_CLIENT, then `cargo test --test daemon_suite uplink`. Previews: set THOX_PREVIEW_DIR, then `cargo test --test preview_capture`.
- Build command: `cargo build --release`.

## Blockers and open questions
- A daemon session on a virtual X11 display reached the Run card (2026-12-22). Injected XTest input was ignored by the card, as designed. No session with a person clicking has been recorded.
- Decisions taken on the recommended option, open to reversal: the console and binary keep the DeskDive name; the companion figure stays as upstream's optional, non-default HUD style; button labels stay host-controlled.
- `recording::linux::tests::xvfb_short_clips_keep_their_duration` failed intermittently in the build container, also on the upstream commit. `gemini_live_reports_dns_failure_without_private_details` fails behind an outbound proxy.
- macOS and Windows not built or run here.

## Compliance
| Section | State (present / partial / missing) |
|---|---|
| README, badges, preview | present |
| LICENSE, NOTICE.md | present |
| docs/USER_GUIDE.md, docs/QUICKSTART.md, docs/DEVELOPMENT.md | missing (upstream guides exist under docs/) |
| Screenshots in docs/previews | partial (renderer frames, no desktop photographs) |
| Release | missing |
