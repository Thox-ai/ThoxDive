# ThoxOSDive quick start

Three parts. Part 1 is build and check. Part 2 is a live session with the THOX model on a virtual display, through the harness. Both were run and the commands are the ones used (Linux x86_64, Rust 1.97, 2026-12-22). Part 3 is a session on your own desktop, which **has not been run yet**; treat it as the intended path, not as tested instructions.

## Part 1: build and check (run)

Requires Rust 1.89 or newer.

```bash
git clone https://github.com/Thox-ai/ThoxOSDive
cd ThoxOSDive

# Build the binary
cargo build --locked

# The text-only Brain tests
cargo test --locked --lib sight
cargo test --locked --test text_brain_suite

# Confirm the THOX preset resolves
target/debug/thoxdive --config thoxdive.thox.toml config show --json
```

`config show` should print a provider named `thox` with `"vision":false` and `"execution_mode":"step_confirm"`.

On Linux with Xvfb installed, one more check runs a real session on a virtual display against a scripted stand-in for the model:

```bash
bash scripts/thox/xvfb-session-check.sh
```

Expected last line:

```text
PASS  2 requests, no pixels, 4 tools, key executed, request bytes: 2806, 3287
```

That check proves plumbing only. It does not run a model.

## Part 2: live sessions with ThoxQwen3.8-2B-Reason on a virtual display (run)

Needs Ollama running, Xvfb, ImageMagick, a Chromium-family browser and Python 3. Details in [scripts/thox/live/README.md](../scripts/thox/live/README.md).

```bash
ollama pull Thox-ai/thoxqwen3.8-2b-reason:thoxkey
pip install websocket-client
bash scripts/thox/live/setup.sh
python3 scripts/thox/live/suite.py smoke 1 K3 K2
```

Each task prints PASS or FAIL, scored from the browser's own state. Expect failures: the model completes few tasks today, and [VALIDATION.md](../VALIDATION.md) has the recorded results. Screenshots and the session transcript for each run are under `/tmp/thoxosdive-live/runs/`.

## Part 3: a session on your own desktop (not yet run)

1. Install Ollama 0.17.1 or newer, start it, and pull the tag for the machine that will run the model as in Part 2.
2. Build as in Part 1.
3. Check the setup:

   ```bash
   target/debug/thoxdive --config thoxdive.thox.toml doctor
   ```

4. Start a typed session:

   ```bash
   target/debug/thoxdive --config thoxdive.thox.toml run --text-only
   ```

5. Give it a one-step keyboard task first, for example with a text field focused: "Type this note: hello". A card names each action and waits for your physical Confirm click; it cancels itself after a short countdown.

On macOS, grant Screen Recording and Accessibility permission when prompted; see the upstream [macOS guide](macos.md).

When these steps have been run on a real desktop, their results go in [VALIDATION.md](../VALIDATION.md).
