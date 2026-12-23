# ThoxMind provider, live check (DQ-27), 22 December 2026

Checks the two changes merged from ThoxMindDive at `c4aa5ec` against a real ThoxMind daemon: the risk budget above 2.5 s, and `typed_text`.

- `results.json`: one row per run.
- `proxy.py`: the counting pass-through that sat between the engine and the daemon. It logs path, size, status and seconds for each request. It does not log bodies.
- `drive.py`: drives `thoxdive mcp` through one click and one typed entry.

Setup: a ThoxMind v0.1.3 daemon with its packed model on the same machine, the pass-through on a second local port, and a provider of kind `thoxmind` pointed at the pass-through, `decide = "mind"`, `decide_risk_budget_ms = 4000`, standard mode.

## What the runs show

| `typed_text` | Runs | Requests the daemon received per typed entry | Result |
|---|---|---|---|
| `read` (default) | 7 | 1 | 5 typed without review, after answers of 2.26 to 3.42 s. Three of those answers took longer than 2.5 s. 2 went to review because the answer took longer than the 4 s budget (8.58 s on the first request, which loads the model, and 6.61 s with another job on the cores). |
| `withhold` | 2 | 0 | Both went to review at once, in 0.31 and 0.44 s. |

Limits: one short benign entry, one host (a 2-core cloud workspace on a virtual display), a debug build of the engine, and another job used the cores during some runs. This shows the two settings do what the guide says. It is not a measure of how well the model judges typed text.
