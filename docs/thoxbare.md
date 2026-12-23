# ThoxBare uplink

ThoxBareDive is the THOX.ai build of DeskDive. It adds a preset for ThoxBare, the THOX reviewed coding agent, as a local ACP uplink. ThoxBare and its adapter are distributed separately by THOX.ai. Upstream DeskDive v0.4.2 can use the same adapter through a hand-written `[uplinks.ThoxBare]` entry. The preset only adds detection in the setup wizard and `thoxdive uplink list`.

## Set up

1. Install ThoxBare or ThoxBareRS from the ThoxBare checkout so that `thoxbare harness` works.
2. Put the adapter on `PATH` as `thoxbare-acp`. It is `integrations/thoxdive/thoxbare_acp.py` in the ThoxBare repository.
3. Set `THOXBARE_ACP_WORKSPACE` to a disposable directory. Without it, commands run in the directory the DeskDive daemon was started from.
4. Choose the route in the environment DeskDive starts from: `THOXBARE_ACP_LOCAL=<served model id>` and `THOXBARE_ACP_PORT=<port>` for a loopback OpenAI-compatible server, or `AI_GATEWAY_API_KEY` for the THOX gateway.
5. Run `thoxdive ui`, pick the detected `thoxbare-acp` entry in step 2, or add it by hand:

```toml
[uplinks.ThoxBare]
enabled = true
kind = "acp"
executable = "thoxbare-acp"
argv = []
```

6. Send a job with `thoxdive uplink prompt ThoxBare "<task>"`. The card header then reads `ACP ThoxBare`.

## What you see

The setup console finds the adapter on `PATH`:

![Setup, step 2, with the ThoxBare uplink detected](previews/console-setup-2-thoxbare-detected.png)

Each step raises two cards, one after the other:

![Run card](previews/card-run.png)

![Send card](previews/card-send.png)

Both cards are also saved at twice the size as `previews/card-run@2x.png` and `previews/card-send@2x.png`. `tests/preview_capture.rs` writes all four.

These are frames from the real renderer and console. A capture of a whole session on a virtual X11 display:

![Run card from a real daemon session on a virtual display](previews/desktop-run-card.png)

See [DESIGN.md](DESIGN.md).

## What you approve

ThoxBare raises two Confirm cards per step. `Run: <command>` appears before anything executes. `Send: <result>` appears before the result goes back to the model. Only a physical click approves either. A command that does not fit on the card in full is refused. On the THOX gateway route a result that does not fit is withheld.

## Limits

- The card shows at most 256 characters, so long or multi-line commands are refused by the adapter.
- `tests/daemon_suite.rs` drives the real adapter through DeskDive's ACP client when `THOXBARE_ACP_SCRIPT` and `THOXBARE_ACP_TEST_CLIENT` are set. A full session ran on a virtual X11 display: daemon, uplink prompt, the real adapter and the card on screen. An injected pointer click did not approve the card and nothing ran, which is the gate working as designed. No session with a person clicking has been recorded yet.
