# ThoxOSDive quick start

Two parts. Part 1 lists commands that were run and passed (Linux x86_64, Rust 1.97, 2026-12-22). Part 2 lists the steps for a live session with the THOX model, which **have not been run yet**; treat them as the intended path, not as tested instructions.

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
target/debug/deskdive --config deskdive.thox.toml config show --json
```

`config show` should print a provider named `thox` with `"vision":false` and `"execution_mode":"step_confirm"`.

On Linux with Xvfb installed, one more check runs a real session on a virtual display against a scripted stand-in for the model:

```bash
bash scripts/thox/xvfb-session-check.sh
```

Expected last line:

```text
PASS  2 requests, no pixels, 5 tools, key executed, request bytes: 2733, 3109
```

That check proves plumbing only. It does not run a model.

## Part 2: a live session with ThoxQwen3.8-2B-Reason (not yet run)

1. Install Ollama 0.17.1 or newer and start it.
2. Pull the tag for the machine that will run the model. For a computer with a ThoxKey plugged in:

   ```bash
   ollama pull Thox-ai/thoxqwen3.8-2b-reason:thoxkey
   ```

3. Check the setup:

   ```bash
   target/debug/deskdive --config deskdive.thox.toml doctor
   ```

4. Start a typed session:

   ```bash
   target/debug/deskdive --config deskdive.thox.toml run --text-only
   ```

5. Give it a keyboard task, for example "Open a text editor and type hello". Each action waits for your Confirm click.

On macOS, grant Screen Recording and Accessibility permission when prompted; see the upstream [macOS guide](macos.md).

When these steps have been run, their results go in [VALIDATION.md](../VALIDATION.md) and this section moves into Part 1.
