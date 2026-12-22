# Handoff: THOX DeskDive fork

- Repo: ttracx/DeskDive, fork of lymvista/DeskDive at upstream v0.4.2 (commit c170234).
- Fork created 2026-12-22 by Sadie (CAO) on Tommy's order, via gh on mac-tommy logged in as ttracx. Public fork (a fork of a public repo is public; upstream license MIT OR Apache-2.0).
- THOX patch set: wizard preset `Preset::Thox` in src/tui/setup.rs, deskdive.thox.toml, deskdive.thox-quality.toml, docs/THOX.md, README fork banner. Nothing else diverges from upstream.
- Decider: Sadie, 2026-12-22. Reversal: delete the fork or revert the thox-preset branch commits; upstream is untouched.
- Next steps: (1) live supervised task proof with Thox-ai/thoxopen-vision-heretic in step_confirm; (2) evaluate Thox-ai/thoxdecide-3b for Decide; (3) TXF branding pass on HUD copy if this becomes a shipped THOX surface; (4) rebase onto upstream releases as they land (upstream is moving fast, v0.4.x cadence).
- Do not rename the package or remove upstream attribution (NOTICE, LICENSE-MIT, LICENSE-APACHE, THIRD_PARTY_LICENSES stay intact).
