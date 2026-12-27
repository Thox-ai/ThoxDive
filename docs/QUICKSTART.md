# ThoxDive quick start

Build ThoxDive and check the text-only profile first. You can then try a model on a disposable Linux display or review a proposed action on your own computer. The [validation record](../VALIDATION.md) distinguishes automated checks, recorded model sessions and physical desktop testing.

## Build and inspect the profile

Use Rust 1.89 or newer with Cargo. Clone the repository and run the checks from its root.

```bash
git clone https://github.com/Thox-ai/ThoxDive.git
cd ThoxDive
cargo build --locked
cargo test --locked --lib -- sight routines grounding
cargo test --locked --test text_brain_suite
target/debug/thoxdive --config presets/thoxkey-text.toml config show --json
```

Check the `thox` provider and the control mode. [The ThoxKey profile](../presets/thoxkey-text.toml) and [the root preset](../thoxdive.thox.toml) use the same three settings.

| Setting | What to expect |
|---|---|
| `vision = false` | The Brain receives text about the active window. Desktop observation stays local. |
| `grounded_steps = true` | For supported English requests, only a matching proposal for the next requested step can go to the control layer. The turn ends after the final successful step. |
| `execution_mode = "step_confirm"` | A person at the computer reviews each desktop action. |

On Linux, install Python 3, Xvfb, `xvfb-run` and `xauth` for a check without a model.

```bash
bash scripts/thox/xvfb-session-check.sh
```

Look for a `PASS` line. The script checks for one request with one tool and no pixels. It uses a temporary standard-mode profile on a virtual display. It does not measure model quality or test physical confirmation.

## Try the model on an isolated Linux display

Use a disposable environment with no personal files. The [live harness](../scripts/thox/live/README.md) starts a test browser with its sandbox disabled, records the display and logs model requests and replies. Keep the test browser away from the public web. Use sample text only.

Start Ollama, install Xvfb, ImageMagick with `import`, and a Chromium-family browser. The default browser command is `google-chrome`. Set `BROWSER_BIN` if yours differs. In a Python environment with pip, run the following commands.

```bash
ollama pull Thox-ai/thoxqwen3.8-2b-reason:thoxkey
python3 -m pip install websocket-client
bash scripts/thox/live/setup.sh
python3 scripts/thox/live/suite.py smoke 1 K3 K5
```

K3 checks that the note field contains the requested text exactly once. K5 checks the field after opening a local page and typing. The harness scores the browser's state independently of the model's answer. Inspect `results-smoke.json` and the `runs/` directory under `$LIVE_DIR`, which defaults to `${TMPDIR:-/tmp}/thoxosdive-live`.

The harness uses `standard` mode for unattended tests. An action that needs confirmation can still pause. Keep the control gate intact and record the pause separately from task completion.

## Review a proposed action on your own computer

This is a manual acceptance procedure. See [the user guide](USER_GUIDE.md) for controls and [the macOS guide](macos.md) for desktop permissions.

1. Start Ollama and pull the model shown above. Use a disposable test document with no sensitive content.
2. Check the provider and desktop with `target/debug/thoxdive --config presets/thoxkey-text.toml doctor`.
3. Start a typed session with a short delay. During the delay, focus a blank field in the test document.

   ```bash
   sleep 5 && target/debug/thoxdive --config presets/thoxkey-text.toml run --text-only --prompt "Type this note: hello"
   ```

4. For the first run, let the confirmation countdown expire. Verify that the field stays empty. Press Escape twice to stop the session.
5. Run the same command again and focus the test field. Click Confirm in person only if the intended field has focus and the proposed text is exactly `hello`. If the terminal still has focus or you are unsure, cancel. Verify that the text appears exactly once after confirmation and the turn ends. Press Escape twice to stop the session.

The `--text-only` flag disables audio. The provider's `vision = false` setting controls whether the Brain receives images. When a request is unsupported or the outcome is uncertain, inspect the application before asking again.
