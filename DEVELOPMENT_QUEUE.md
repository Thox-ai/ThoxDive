# Development queue: ThoxOSDive

Ordered by what unblocks the next claim. IDs are stable; do not renumber.

| ID | Item | Exit evidence | Owner |
|---|---|---|---|
| DQ-01 | First session with the real model on a Mac: Ollama plus `Thox-ai/thoxqwen3.8-2b-reason:thoxkey`, `deskdive run --config deskdive.thox.toml --text-only`, five keyboard tasks (open an app, focus a window, open a URL, type into a field, save with a shortcut) | Transcript per task, pass or fail each, seconds per turn, a VALIDATION.md row replacing N1, N2 and N5 | Open, needs a Mac |
| DQ-02 | Same five tasks on Windows 11 and on Linux X11 with a window manager | VALIDATION.md rows replacing N3 and N5 | Open |
| DQ-03 | Element map for pointer targeting: the focused window's controls as numbered text entries with normalized centres, macOS Accessibility first, then Windows UI Automation and Linux AT-SPI. Re-offer `click` with points taken from the map only. | Unit tests on the map renderer, one live click per platform recorded in VALIDATION.md | Open |
| DQ-04 | Detect text-only models from Ollama `/api/show` capabilities so `vision = false` is set for the user | Test against a stand-in `/api/show`, doctor reports the detected mode | Open |
| DQ-05 | ThoxKey Dev delivery: carry the per-OS binaries and this preset on the card and add a launcher entry in ThoxOS. The agent and the model both run on the host computer the key is plugged into. | Lives in the ThoxKey Dev repository. Record the link here when it lands. | Open |
| DQ-06 | On-device run on ThoxMini (Linux ARM64 build, `:thoxmini` tag) | Build log, session transcript, tokens per second | Open, needs a device |
| DQ-07 | Screenshot path with a vision-capable THOX model, as an alternative to DQ-03 | A measured comparison against the text path on the DQ-01 tasks | Open |
| DQ-08 | Release build, size check and a first formal release `v0.4.2-thox.1` | `cargo build --release`, SHA-256 of each artifact, GitHub Release | Open, after DQ-01 |
| DQ-09 | Real screenshots in `docs/previews/` | Captured from a DQ-01 session | Open, after DQ-01 |
| DQ-10 | GitHub description and topics for the repository | `gh repo view` output | Open, needs GitHub admin access |
| DQ-11 | First upstream sync after the fork point | Merge commit on `main`, full suite rerun | Open |
