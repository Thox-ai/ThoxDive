# Development queue: ThoxOSDive

Ordered by what unblocks the next claim. IDs are stable; do not renumber.

| ID | Item | Exit evidence | Owner |
|---|---|---|---|
| DQ-01 | Live sessions on a Mac with a person at the keyboard: Ollama plus `Thox-ai/thoxqwen3.8-2b-reason:thoxkey`, the shipped `step_confirm` preset, the task set in `scripts/thox/live/suite.py` plus launch-an-app and focus-a-window tasks | Pass or fail per task scored from the app's own state, seconds per turn, a person's account of the Confirm flow, VALIDATION.md rows for macOS and `step_confirm` | Open, needs a Mac |
| DQ-02 | Same five tasks on Windows 11 and on Linux X11 with a window manager | VALIDATION.md rows replacing N3 and N5 | Open |
| DQ-03 | Element map for pointer targeting: the focused window's controls as numbered text entries with normalized centres, macOS Accessibility first, then Windows UI Automation and Linux AT-SPI. Re-offer `click` with points taken from the map only. | Unit tests on the map renderer, one live click per platform recorded in VALIDATION.md | Open |
| DQ-04 | Detect text-only models from Ollama `/api/show` capabilities so `vision = false` is set for the user | Test against a stand-in `/api/show`, doctor reports the detected mode | Open |
| DQ-05 | ThoxKey Dev delivery: carry the per-OS binaries and this preset on the card and add a launcher entry in ThoxOS. The agent and the model both run on the host computer the key is plugged into. | Lives in the ThoxKey Dev repository. Record the link here when it lands. | Open |
| DQ-06 | On-device run on ThoxMini (Linux ARM64 build, `:thoxmini` tag) | Build log, session transcript, tokens per second | Open, needs a device |
| DQ-07 | Screenshot path with a vision-capable THOX model, as an alternative to DQ-03 | A measured comparison against the text path on the DQ-01 tasks | Open |
| DQ-08 | Release build, size check and a first formal release `v0.4.2-thox.1` | `cargo build --release`, SHA-256 of each artifact, GitHub Release | Open, after DQ-01 |
| DQ-09 | Screenshots from a real desktop (macOS first) in `docs/previews/`, beside the virtual-display captures already there | Captured from a DQ-01 session | Open, after DQ-01 |
| DQ-10 | GitHub description and topics for the repository | `gh repo view` output | Open, needs GitHub admin access |
| DQ-11 | First upstream sync after the fork point | Merge commit on `main`, full suite rerun | Open |
| DQ-12 | Named keyboard routines as tools. Give a text-only Brain one call per job (`browser_go_to(address)`, `new_tab`, `save`, `switch_app(name)`) that the runtime expands into the key sequence for the active app and OS, so a small model chooses a routine and does not have to compose and order chords itself. | Routines for one browser and one editor on Linux and macOS, unit tests, and the live task set rerun with the result recorded | Open. Highest expected gain per effort. |
| DQ-13 | A model trained for this job. Collect keyboard-task sequences with the audit tap (`scripts/thox/live/tap.py` records every request and reply), then fine-tune a THOX model on them through the model factory. | A dataset card, a model card with the live task set as its evaluation, gates per THOX model standards | Open, needs a training decision |
| DQ-14 | Compare `thinking = true` with the shipped `thinking = false` on the live task set. A five-sample probe of first moves was more consistent with thinking on, at about 16 s per turn against 11 s on 2 CPU cores. | Both settings scored on the same tasks and repetitions | Open |
| DQ-15 | Screen state lag. After an action the next state line is built from an observation taken within milliseconds, before a slow title change lands. Add a short settle wait for a text-only Brain, or include the previous and current title. | A test with a title that changes 300 ms after the action | Open |
| DQ-16 | Sampling control. The Ollama adapter sends no `options`, so the model runs at its packaged temperature of 0.6. Allow a per-provider temperature for tool use. | Config option, wire test, live comparison | Open |
