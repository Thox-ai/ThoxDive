# Action review

A page and a small companion for checking a ThoxMind reviewer before you start a desktop session. A check never captures the screen and sends no desktop input.

Status: engineering preview, like the rest of this fork. See [docs/thoxmind.md](../docs/thoxmind.md) for what the `thoxmind` provider does and for its limits.

## Open the page

Open `thoxmind/action-review.html` in a browser. It works from the file with no network. Pick one of the fixed actions and it shows what DeskDive's built-in rules do with it and the exact request the decider would send to ThoxMind. Offline it shows no model answer: those only come from a real check.

## Check a running reviewer

1. Start a ThoxMind daemon with a learned decision model on this machine. It serves decisions on `127.0.0.1:7488` by default.
2. From the repository folder:

   ```
   python3 thoxmind/panel.py
   ```

   Python 3.9 or newer, standard library only. Open the address it prints and press **Check reviewer**. Stop it with Ctrl+C.

Each check sends ThoxMind the request this fork's decider sends for that action in a session, and shows two verdicts side by side: the built-in rules and ThoxMind.

| The page says | What happened |
|---|---|
| No model flag | ThoxMind's gate passed, the reply is marked `automation_eligible`, and the probability of review is at or under 0.2. A low score does not authorize an action |
| DeskDive warning | The built-in rules stop this action, whatever ThoxMind said |
| Review requested | ThoxMind asked for review |
| Typed text withheld | The companion runs with `--typed-text withhold`. The typed text was not sent to ThoxMind. In a session the entry waits for you |
| Uncertain result | ThoxMind's gate did not pass, or the reply is not marked `automation_eligible`. In a session the action waits for you |
| Scripted reply | The daemon answered with scripted scores, not a model. Nothing is cleared |
| ThoxMind is stopped | Its killswitch is engaged |
| Decision budget spent | The daemon reached its hourly limit of decisions |
| Reviewer unavailable, Access denied, Response rejected, Check timed out | The daemon did not answer, refused the token, answered off the device, or was too slow |

Options: `--endpoint` (default `http://127.0.0.1:7488/v1`, loopback addresses only), `--port` (default: any free port), `--token-env` (default `THOXMIND_SERVE_TOKEN`, read only if the daemon requires a token), `--typed-text` (`read` or `withhold`, default `read`).

`--typed-text` mirrors the provider setting `typed_text`. With `read` the check sends the typed text of the "Enter private text" action to ThoxMind on this machine, as a session does by default. With `withhold` the companion makes no request for that action and the page says **Typed text withheld**. Clicks are checked the same way in both modes. See [Typed text](../docs/thoxmind.md#typed-text).

## What stays on the machine

- The companion binds to `127.0.0.1` and refuses a ThoxMind endpoint that is not a loopback address.
- The page is one file with its fonts inside it. It loads nothing from the network.
- Requests carry `locality: device_only`, `escalate: never` and `pin_state: false`, the same as in a session.
- With `--typed-text withhold` the typed text is not sent to ThoxMind at all.

## Files

| File | Purpose |
|---|---|
| `action-review.html` | The page. Opens offline; the companion serves the same file in local mode |
| `panel.py` | The companion |
| `check-cases.json` | The four fixed actions, the request for each and the built-in rule verdict. `tests/decision_wire_suite.rs` fails if this file differs from what the decider sends or what the rules say |
| `test_panel.py` | Tests for the companion: `python3 -m unittest discover -s thoxmind -p "test_*.py"` |

After changing `check-cases.json`, regenerate it from the decider and copy it into the page:

```
THOXMIND_WRITE_CASES=1 cargo test --locked --test decision_wire_suite thoxmind_companion_cases
python3 thoxmind/panel.py --sync
```

The page embeds the Inter and JetBrains Mono fonts under the SIL Open Font License 1.1. Both licenses are at the end of the file.
