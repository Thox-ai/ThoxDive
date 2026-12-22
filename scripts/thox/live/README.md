# Live-session harness

Runs ThoxOSDive against a real model on a virtual X11 display, records every model request and reply, captures the screen, and scores each task from the browser's own state.

It measures two different things, and they should be reported separately:

- **Mechanism:** did the request carry text and no pixels, were the tool calls executed, did the screen state change.
- **Model:** did the task actually get done.

## Needs

Linux with Xvfb, ImageMagick (`import`), a Chromium-family browser (`google-chrome` by default, set `BROWSER_BIN` otherwise), Python 3 with `websocket-client`, a built `deskdive` binary, and Ollama running with the model pulled:

```bash
ollama pull Thox-ai/thoxqwen3.8-2b-reason:thoxkey
cargo build --locked
pip install websocket-client
```

## Run

```bash
bash scripts/thox/live/setup.sh                    # display, test page, audit tap, session config
python3 scripts/thox/live/suite.py mytag 2         # every task, 2 runs each
python3 scripts/thox/live/suite.py mytag 1 K3 K2   # chosen tasks, 1 run each
```

Results go to `$LIVE_DIR/results-mytag.json` (default `/tmp/thoxosdive-live`). Each run folder under `$LIVE_DIR/runs/` holds a screenshot every 1.5 s, the final screen and the session transcript. `$LIVE_DIR/tap.jsonl` holds every request and reply.

Settings are environment variables in `env.sh`: `LIVE_DIR`, `DESKDIVE_BIN`, `BROWSER_BIN`, `LIVE_DISPLAY`, `OLLAMA_URL`, `TAP_PORT`, `PAGE_PORT`, `DEBUG_PORT`.

## Tasks

| ID | Starts at | Prompt | Passes when |
|---|---|---|---|
| K1 | blank page | Open a new browser tab. | The browser has two tabs. |
| K2 | blank page | Go to the notes page address. | A tab is at the notes page. |
| K3 | notes page | Type a given note. | The note field holds exactly that text. |
| K4 | blank page | Open the browser history page. | A tab is at the history page. |
| K5 | blank page | Open the notes page and then type a given note. | The note field holds exactly that text. |

| K6 | notes page with a note in it | Select everything in the note and delete it. | The note field is empty. |
| K7 | blank page plus a second tab | Close the current browser tab. | One tab is left. |
| K8 | notes page | Reload this page. | The page has loaded twice. |

Do not tune prompts or instructions to these tasks. Add tasks instead. K6 to K8 use jobs the instructions do not name.

K7, and K6 when the model calls `delete`, end with the session paused: the safety gate holds closing and deleting for a person, and a virtual display has none. Score those by the call the model made.

`plan_probe.py` is a separate check that executes nothing: it asks the model for a whole plan in one reply held to a JSON schema and scores it against 24 requests.

## What it does not cover

- It runs in `standard` mode. A virtual display has nobody to click Confirm, and injected input cannot approve the card. To see the card, run one task with the shipped preset as the config: `bash run_task.sh card "Type this note: hello" "$PWD/../../../deskdive.thox.toml"` after pointing its endpoint at the tap.
- `bin/xdg-open` stands in for the desktop's default-browser handler by handing the URL to the test browser.
- Linux X11 only. On macOS or Windows, reuse `tap.py`, `notes.html` and the task list, and drive the session by hand.
- The browser starts with its sandbox off because the harness was built in a container running as root. Do not point it at the open web.
