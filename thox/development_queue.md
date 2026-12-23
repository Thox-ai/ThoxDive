# Development queue

What is next, in order. Each item names what "done" looks like.

| Priority | Item | Done when | Where the work is |
|---|---|---|---|
| P0 | Run the acceptance checks on a ThoxMini | `report.json` with `on_a_thoxmini: true` and 13 passes is added to `thox/validation/evidence/`, and `docs/previews/` is recaptured on the board | A person with the board. Steps: [docs/QUICKSTART.md](../docs/QUICKSTART.md) sections 2 to 4 |
| P0 | Confirm the viewer device names on the device's TigerVNC version | `thox-thoxdive doctor` on the board shows the `X11 remote viewer input` row as `[ok]`. If it fails, add the names it reports to `REMOTE_VIEWER_POINTERS` and `REMOTE_VIEWER_KEYBOARDS` with a test. | Board, then `src/desktop/x11/events.rs` |
| P0 | Ask THOXY on a ThoxMini v100 | The five physical checks in `thoxmini/VALIDATION.md` are run on the device with a device build's link and Desk client, and recorded | Device, `thoxmini/` |
| Done 2026-12-22 | Choose the model for Ask THOXY | ThoxDecide-3B is named (decision 20). The trials were repeated with it and screens from that run replaced the fixture screens in `docs/previews/` | Model lane, `thoxmini/` |
| P2 | Ask THOXY with the model on the device | ThoxDecide-3B's own card lists a fit for the 12 GB ThoxMini. Run Ask THOXY there with the bridge on loopback and record the request time, with the board and image named | Board, model lane |
| P3 | A model built for reading screens | THOX's ThoxLFM3-Vision-2B lists screen reading as an intended use. It is pre-release and does not run in Ollama today. Repeat the four dialogs with it when it is promoted and the service can load it | Model lane |
| P1 | Replace the dead-end review card | An action that needs approval is refused at once with a reason the agent and the person can read, or it can be approved from outside the stream. No card that says "Click Confirm physically" appears on this edition. | `src/control/owner/review.rs`, and the device image for an outside approval step |
| P1 | Let a paused session be continued by its person | The person at the stream has a way to hand control back that software on the device cannot forge | Same as above |
| P1 | Hold the desktop while an agent session is live | The device does not stop an unwatched desktop in the middle of an agent's task. This repository's half is done: with `THOX_THOXDIVE_HOLD` set, the wrapper keeps that file fresh for the life of an `mcp`, `run` or `ui` session (`thox/validation/hold_file_check.sh`). The device image's source now reads the file, off by default and with a ceiling. Remaining: turn it on in a built image and check it on a board. | Device image, board |
| P1 | Carry MCP to an agent that is not on the device | An authorized agent elsewhere can use the six tools through the device's existing authenticated front door. No new listener. | Device image |
| P2 | THOX design system for the overlay | The pill and card use THOX tokens and typefaces, with the stop and attention colours chosen by design, not by swapping one constant | `src/overlay/render.rs`, `src/overlay/panel/render.rs`, brand review |
| P2 | End-user wording | "External input paused automation under opt-in." and "Click Confirm physically" are replaced with plain wording for this edition | `src/i18n/catalog.rs` |
| P2 | Measure it on the board | Capture time, action time, memory and CPU with a model answering, written into `thox/VALIDATION.md` with the board and image named | Board |
| P2 | A brain on the device | `thoxdive.local-engine.example.toml` run end to end on a board with a THOX model that reads images; speed recorded | Board, model lane |
| P3 | Offer the viewer rule upstream | A pull request to `lymvista/DeskDive` with the rule and its tests | This repository |
| P2 | A brake for sessions shared by x11vnc | A person who only has the stream can stop an agent on a display shared by x11vnc, by a path that does not depend on input devices; or agent control is plainly not offered there. Today it is out of scope (decision 13). | Design, then `src/` |
| P3 | Use the frame budget in the agent too | `X11Desktop::single_display` (added with Ask THOXY) refuses a display larger than a stated pixel budget before allocating. The agent's own capture path does not use it yet | `src/desktop/x11.rs`, `thox/thoxmini-desk/` |
| P3 | Ask THOXY on a streamed ThoxOS desktop | Ask THOXY runs on the TigerVNC-streamed desktop as well. Its helper already accepts that display; the app asks for Python 3.11 and that image ships 3.10 | `thoxmini/` |
| P3 | Other remote desktop servers | Device names for servers other than TigerVNC are added only after being observed on a live display | `src/desktop/x11/events.rs` |
| P3 | Overlay position | `hud_anchor` had no visible effect on the pill in MCP sessions on the build host. Find out why, or document it. | Upstream behaviour |
