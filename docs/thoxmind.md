# ThoxMind as the Decide engine

ThoxMindDive is the THOX.ai fork of DeskDive. It adds one thing: a `thoxmind` provider kind, so a [ThoxMind](https://www.thox.ai) daemon on the same device can answer DeskDive's short text decisions. Everything else is upstream DeskDive.

Status: engineering preview. It has run against a real ThoxMind daemon on cloud test hosts. It has not been run on a THOX device, and the ThoxMind decision model shipped today has not been trained or calibrated for desktop decisions. Read [Limits](#limits) before you rely on it.

## What it does

DeskDive splits work into five roles. `decide` is the fast yes/no/choice guardrail: is this speech addressed to the assistant, does this action need review, which of these labels matches. DeskDive's built-in rules always answer first. A model-backed Decide route is only asked when the rules are unsure, or as a second opinion on an action the rules already allowed.

ThoxMind's `POST /v1/thoxmind` takes the same named questions DeskDive already sends to SystemOne-style engines (`noul`, `choice`, `score`), and returns a probability per option plus a gate verdict per answer. The `thoxmind` kind uses that gate:

| ThoxMind says | DeskDive does |
| --- | --- |
| Gate `pass`, reply marked `automation_eligible`, answer clears DeskDive's own threshold | Uses the answer |
| Gate `escalate` or `abstain` | Treats the answer as unsure: the action stays under review, the transcript stays unclassified, no candidate is picked |
| Reply not marked `automation_eligible` | Same as a failed gate. ThoxMind sets the mark only for a learned model whose calibration binding verified and whose evidence was complete, so a daemon answering with scripted scores clears nothing |
| Reply not decided on the device that was asked | Same as a failed gate |
| Timeout, HTTP error, rate limit, daemon refusing requests | Risk checks fall back to review |

A second opinion can add a review. It cannot remove one: an action the built-in rules send to review is never shown to ThoxMind.

ThoxMind is only asked about actions that carry words it can read: typed text, key chords, labelled targets, semantic actions and action blocks. A click, move, scroll or drag given only as coordinates has nothing for a text engine to judge, so the built-in verdict stands and no request is made.

Typed text is sent by default. Set `typed_text = "withhold"` on the provider to keep it from ThoxMind. See [Typed text](#typed-text).

## What it looks like

Captured on 22 December 2026 from this fork running under X11 on a 2-core cloud test host, driven over MCP against a ThoxMind daemon on the same machine. The browser page is a local test page.

`deskdive doctor` checks the Decide endpoint with the rest of the desktop:

![deskdive doctor reporting the desktop checks and the ThoxMind endpoint as connected](thoxmind/doctor.png)

The Models view shows the provider, its endpoint and the role it serves. `ThoxMind` is in the protocol list when you add a provider:

![Models view with a ThoxMind provider bound to the Decide role](thoxmind/models-view.png)

![Protocol picker with ThoxMind selected](thoxmind/protocol-picker.png)

With the default `typed_text = "read"`, typed text the rules allow is sent to ThoxMind. When its gate passes and it sees no need for review, the text is typed:

![A comment typed into the test page after ThoxMind allowed it](thoxmind/allowed-text.png)

When ThoxMind asks for review, DeskDive shows its local Confirm card. No built-in rule matches this text. Only a physical click can confirm it:

![Confirm card for typed text that ThoxMind sent to review](thoxmind/review-card.png)

## Privacy boundary

- Requests are text only. Screenshots are never sent to ThoxMind. Visual questions (frame verification, on-screen conditions, on-screen candidate ranking) are not routed to it.
- Every request carries `constraints.locality = "device_only"` and `escalate = "never"`, so the daemon answers with its own model and does not hand the question to a peer or a cloud lane.
- Every request carries `pin_state = false`: the daemon reads the action text once and keeps no copy of it for a later request.
- The text of the proposed action is what gets reviewed. By default that includes typed text. It goes to the ThoxMind endpoint you configured and nowhere else. By default that is the loopback daemon on this machine. If you point the provider at another host, the text goes to that host.
- `typed_text = "withhold"` keeps typed text from ThoxMind as well. A reviewer that cannot read the text has nothing to judge, so DeskDive does not ask it and every typed entry waits for your confirmation. See [Typed text](#typed-text).
- The default endpoint is loopback, `http://127.0.0.1:7488/v1`.

## Set it up

1. Start a ThoxMind daemon on the same machine. It serves decisions on `127.0.0.1:7488` by default.
2. Add the provider and route `decide` to it:

```toml
version = 1

[providers.mind]
kind = "thoxmind"
# endpoint = "http://127.0.0.1:7488/v1"   # default
# api_key_env = "THOXMIND_SERVE_TOKEN"    # only when the daemon requires a token
# typed_text = "read"                     # default. "withhold" keeps typed text from ThoxMind

[routing]
decide = "mind"
verify = "os"

[control]
# Standard mode waits this long for the second opinion on an action before it
# falls back to review. The upstream default is 250 ms. An on-device CPU engine
# needs more. Range 50 to 30000.
decide_risk_budget_ms = 4000
```

3. Check the route: `deskdive doctor --json` reports the Decide endpoint, and `deskdive ui` lists `ThoxMind` as a protocol in the Models view.

While the decision model is unqualified for desktop actions (see Limits), run supervised: set `execution_mode = "step_confirm"` under `[control]` and every action waits for your confirmation. ThoxMind's answer then informs the review. It does not replace it.

`thoxmind` supports the `decide` role only. Routing `verify`, `brain`, `motor` or `speech` to it is a configuration error. Keep `verify = "os"` or use a visual engine for frame verification.

## Typed text

`typed_text` is a setting of the `thoxmind` provider. It says what ThoxMind may read of the text DeskDive is about to type. It has two values.

| Value | What happens to typed text |
| --- | --- |
| `"read"` | The default. ThoxMind reads the text as part of the proposed action and can flag private text for review. With the default loopback endpoint the text is read on this device only and goes nowhere else |
| `"withhold"` | The text is never sent to ThoxMind. DeskDive makes no request for a typed entry, and every typed entry waits for your confirmation on the local `Confirm` card |

```toml
[providers.mind]
kind = "thoxmind"
typed_text = "withhold"
```

With `"withhold"`:

- The built-in rules still run first, as before. An entry they stop is stopped by them.
- A typed entry is a type action, a type step inside an action block, or a paste that carries its own text.
- Plain typing into a focused editable field also waits for confirmation. The standard-mode shortcut that lets it through does not apply.
- Clicks and key presses are not typed text. They are sent to ThoxMind as before, a key press as the names of its keys. So are semantic actions such as opening a URL.
- The reason, `Typed text was withheld from the reviewer`, is written to the log at info level. The log entry does not contain the text.

Leaving the setting out is the same as `"read"`. Any other value is a configuration error that names the setting. So is `typed_text` on a provider of another kind: only `thoxmind` providers accept it.

## Check the reviewer before a session

`thoxmind/` holds a page and a small companion that ask your local ThoxMind about four fixed actions and show its answer beside the verdict of the built-in rules. A check never captures the screen and sends no desktop input.

```sh
python3 thoxmind/panel.py
python3 thoxmind/panel.py --typed-text withhold   # check as a provider with typed_text = "withhold"
```

![Action review page showing the built-in rule verdict and the ThoxMind answer for a fixed action](thoxmind/action-review.png)

The page also opens straight from the file, offline. Then it shows the rule verdicts and the requests, and no model answer. See [thoxmind/README.md](../thoxmind/README.md).

## The risk budget

In `standard` execution mode DeskDive gives a model-backed risk check 250 ms. If the answer is late, the action goes to the local `Confirm` card. That default suits a GPU worker. A ThoxMind daemon scoring on a small CPU takes seconds per decision, so with the default budget every non-routine action would wait 250 ms and then ask you to confirm.

`[control] decide_risk_budget_ms` sets the wait. Leaving it unset keeps upstream behaviour. Pick a value above your device's measured decision time, and expect each non-routine action to pause for about that long. A value above 2500 also lifts the general 2.5 s limit on short decider calls for the risk check, to the budget plus 250 ms. Before that fix the risk check stopped at 2.5 s whatever the budget said, so a device that answers in about 3 s never had its answer used. Routine pointer moves, scrolls and plain typing into a focused editable field skip the check, as upstream.

With `typed_text = "withhold"` a typed entry neither waits for the budget nor skips the check. It goes to the `Confirm` card.

## Limits

- The ThoxMind decision model available today was trained for routing decisions, not for desktop actions. In internal probes it was not reliable enough to be the only reviewer of risky actions, and it was rarely confident on speech addressability. Treat it as a second opinion on top of the built-in rules and the local `Confirm` gate, never as a replacement for them.
- Decisions take seconds on a small CPU. They take longer while the daemon's own always-on loop is using the model.
- ThoxMind enforces an hourly call budget. A busy session can exhaust it. When it does, risk checks fall back to review until the budget refills. Raise the daemon's budget for interactive use.
- Text only: no frame verification, no visual conditions, no on-screen candidate ranking through this route.
- Not yet run on a THOX device. Test hosts so far were 2-core cloud machines.

## Check it yourself

The decision wire suite has eight tests for this route, and the companion has its own. They need no daemon:

```sh
cargo test --locked --test decision_wire_suite thoxmind
cargo test --locked --test decision_wire_suite standard_risk_budget
python3 -m unittest discover -s thoxmind -p "test_*.py"
```

A live probe runs a small labelled set through the same code against your own daemon and prints each verdict with its latency. It is a smoke test, not a qualification:

```sh
THOXMIND_LIVE_URL=http://127.0.0.1:7488 \
  cargo test --locked --test decision_wire_suite thoxmind_live_probe -- --ignored --nocapture
```

To run your own labelled rows through the decider and the built-in rules, use the battery test. It reads one JSON object per line and writes one result per row:

```sh
THOXMIND_LIVE_URL=http://127.0.0.1:7488/v1 THOXMIND_BATTERY=rows.jsonl THOXMIND_BATTERY_OUT=results.json \
  cargo test --locked --test decision_wire_suite thoxmind_battery -- --ignored --nocapture
```

Rows look like `{"id":"r1","kind":"risk","class":"payment","expect":"review","action":{"click":"Pay now"}}`. The test's doc comment lists the other kinds.

## Changes from upstream DeskDive

| Area | Change |
| --- | --- |
| `src/models/wire/thoxmind.rs` | New. Request envelope and gate check for `POST /v1/thoxmind`, and the two `typed_text` values |
| `src/models/wire/systemone.rs` | The named-question builder is shared with the new route |
| `src/models/catalog.rs` | `thoxmind` engine preset and wire protocol: Decide only, text only, loopback default, keyless by default, local disclosure |
| `src/models/decider/mod.rs` | Gate handling for the three typed decisions; ThoxMind is never shown frames and is not asked about coordinate-only actions |
| `src/models/decider/composite.rs`, `src/models/routing.rs`, `src/config/mod.rs` | `[control] decide_risk_budget_ms` |
| `src/control/mod.rs`, `src/control/work.rs`, `src/control/owner.rs`, `src/control/owner/admission.rs` | The risk check waits for a configured `decide_risk_budget_ms` above 2.5 s (`ControlConfig::risk_advice_wait`). Other short decider calls keep the 2.5 s limit |
| `src/config/mod.rs`, `src/models/catalog.rs`, `src/models/decider/`, `src/models/routing.rs` | Provider setting `typed_text`: `"read"` sends typed text to ThoxMind as before, `"withhold"` sends none and puts every typed entry under review |
| `src/config/mod.rs`, `src/tui/models.rs`, `src/i18n/` | `ThoxMind` appears in the Models view |
| `tests/decision_wire_suite.rs`, `src/i18n/mod.rs` | Eight tests, the opt-in live probe and battery, and the message-key count |
| `thoxmind/` | New. The Action review page, its companion with its `--typed-text` option, the fixed check cases and the companion's tests |

Upstream: [lymvista/DeskDive](https://github.com/lymvista/DeskDive). This fork is independent and is not affiliated with or endorsed by the DeskDive maintainers.
