# ThoxOS DeskDive: user guide

For ThoxMini Desk Edition. Status: engineering preview, not yet run on a
ThoxMini. Where a behaviour below was observed, it was observed on a build host
with the ThoxOS Desktop Mini session on a virtual display. See
[thox/VALIDATION.md](../thox/VALIDATION.md).

## What it does

Your ThoxMini can show its desktop in a browser. ThoxOS DeskDive lets an AI
agent use that same desktop: it can look at the screen, move the pointer, click,
scroll and type. You watch it happen in the stream.

It is built on [DeskDive](https://github.com/lymvista/DeskDive). This fork adds
the rules that make sense for a desktop nobody sits in front of.

This repository also holds **Ask THOXY**, which is a different thing for a
different device: you take one picture of your own screen, crop it, approve one
send, and read a text suggestion. No agent touches the desktop. Its guide is
[thoxmini/README.md](../thoxmini/README.md); the rest of this page is about
agent control.

## Who it is for

- **People with a ThoxMini** who want an agent to do something on the desktop
  while they watch and can stop it.
- **Developers** connecting an agent to a ThoxMini over the Model Context
  Protocol (MCP).

## The three rules

1. **You can always stop it.** Move the pointer or press a key in the stream
   and the agent pauses at once. Press Escape twice and its session ends.
2. **A paused agent stays paused.** The agent cannot resume by itself. To
   continue, it starts a new session.
3. **Nothing from the stream can approve a risky action.** When the agent asks
   to do something that needs approval, such as running a command it typed, a
   review card appears. On this device a click from the stream does not approve
   it. The card expires and the action is not run.

Why rule 3 is this strict: on a ThoxMini every person arrives through the
stream, and software on the device could reach the stream's connection too. The
device cannot tell the two apart, so it does not let either approve. An approval
step outside the stream is planned work.

## What you see

| On screen | Meaning |
|---|---|
| A pill at the top: **Ready**, a pencil, **Stop** | An agent is connected. Stop ends its session. |
| The pointer moving and windows opening | The agent is acting. |
| A card with a countdown, **Cancel** and **Confirm** | The agent asked for something that needs approval. From the stream, Confirm does nothing. The card expires and the action is not run. |
| **Paused (you have control)** | A card expired or was cancelled. The agent is stopped. |
| **External input paused automation under opt-in.** | You moved the pointer or pressed a key. The agent is stopped. |

Pictures of each state are in [docs/previews](previews/README.md).

The resume arrow on a paused pill does nothing from the stream, for the same
reason Confirm does nothing. This is a known rough edge.

## Workflows

### Install

See [QUICKSTART.md](QUICKSTART.md). In short: build the ARM64 binary, run the
installer on the device, run `thox-deskdive doctor`.

### Check that it is healthy

With the desktop running:

```sh
thox-deskdive doctor
```

Every line should start with `[ok]`. The line that matters most on this device:

```
[ok] X11 remote viewer input TigerVNC pointer, TigerVNC keyboard: counted as external input. Never approves Confirm; pauses automation only when interrupt_on_external_input = true.
```

If that line is missing, or says `counted as physical input`, stop and read
Troubleshooting below.

### Connect an agent

An agent that speaks MCP starts this command and talks to it on standard input
and output:

```sh
thox-deskdive mcp
```

It gets six tools:

| Tool | What it does |
|---|---|
| `desktop_observe` | A picture of the screen, without the overlay |
| `desktop_act` | One action: move, click, drag, scroll, a key, text, or wait |
| `overlay_annotate` | Draw a box, arrow, circle or label for the person watching |
| `session_status` | The session's state |
| `session_resume` | Ask whether control has come back. It cannot clear a pause. |
| `session_stop` | End the session |

The agent brings its own reasoning. This device supplies the screen, the pointer,
the keyboard and the rules. No model is bound in the shipped profile.

What an agent should expect on this device:

- `desktop_act` can answer `"status": "reviewing"`. Nobody will approve from
  the stream. The session then becomes `paused`.
- In a `paused` session `desktop_observe`, `desktop_act` and `session_resume`
  are refused. `session_status` and `session_stop` still answer. Tell the
  person what you wanted to do and stop. Start a new session only when they
  ask you to continue.

### Stop the agent

- Move the pointer or press a key in the stream: the agent pauses.
- Press Escape twice: the session ends.
- Stop the desktop from the device's Desktop page: everything on it ends.

### Remove it

```sh
sudo sh thox/thoxmini-desk/install.sh --uninstall
```

This reads the list of paths the installer wrote and removes exactly those. Your
profile in `/etc/thox/deskdive` is kept. Add `--purge` to remove it too.

## Configuration

The profile is `/etc/thox/deskdive/deskdive.toml`. The settings that define this
edition:

| Setting | Shipped value | What it does |
|---|---|---|
| `[control] x11_remote_viewer` | `"external"` | Input from the stream is external input: it can pause, it cannot approve |
| `[control] interrupt_on_external_input` | `true` | Lets that input pause the agent. With `false`, you could not stop the agent from the stream. |
| `[control] execution_mode` | `"standard"` | Routine actions run. Risky ones raise a review card. |
| `[control] unknown_text_focus` | `"block"` | Typing into a field the system cannot identify is blocked |
| `[routing]` | no model | The agent brings its own reasoning |

`thox-deskdive` also sets `DESKDIVE_X11_REMOTE_VIEWER=external` for every run.
The binary treats that as fixed: a config file that says otherwise cannot loosen
it for that process.

The display: `thox-deskdive` uses the session it is started in, or the device's
own desktop setting. To name one yourself, put `THOX_DESKDIVE_DISPLAY=<number>`
in `/etc/thox/deskdive/settings.env`, or install with `--display <number>`.

Keeping the desktop up for an agent: a device may stop a desktop nobody is
watching. Put `THOX_DESKDIVE_HOLD=<absolute path>` in the same file, or install
with `--hold <path>`, and `thox-deskdive` touches that file every 30 seconds for
as long as an `mcp`, `run` or `ui` session lives. A device that reads the file
can tell an agent is working. The file says nothing by itself: the device
decides whether to honour it and for how long, and without the setting nothing
changes.

Every other setting is upstream's and is described in
[configuration.md](configuration.md).

To run a brain on the device itself, start from
`thox/thoxmini-desk/deskdive.local-engine.example.toml`. It is an example only:
it has not been run on a board, and the model must read images and return tool
calls.

## What this is not

The review card is a guardrail for an agent that follows the rules. It is not a
sandbox. An agent runs with the rights of the desktop's user, and software with
those rights can do what that user can do without going through DeskDive at all.
Give an agent access to this desktop the way you would give a person access to
it.

## Troubleshooting

| What you see | Cause | What to do |
|---|---|---|
| `thox-deskdive: no display` | The desktop is not running, or the command was started outside it and no display is set | Start the desktop, or set `THOX_DESKDIVE_DISPLAY` as above |
| ``version `GLIBC_2.39' not found`` | The binary was built for a newer system than the device | Build with `thox/build/build-aarch64.sh`, which links against glibc 2.35 |
| `doctor` has a failing `X11 remote viewer input` line | The display has no viewer device this version recognizes | Run `xinput list` on that display and report the device names. Do not rely on rule 3 until it passes. |
| `doctor` says viewers are `counted as physical input` | The binary was started directly with another config, not through `thox-deskdive` | Use `thox-deskdive` |
| The agent stops when nobody touched anything | Something else sent input through the stream connection | Check who else has the Desktop page open |
| The desktop stops while an agent is working | The device stops an unwatched desktop after its idle time | Keep the Desktop page open. If your device image reads a hold file, set `THOX_DESKDIVE_HOLD` as described under Configuration. |
| `doctor` fails on a desktop shared by x11vnc | That kind of session is out of scope: a person at the stream could not pause or stop the agent there | Do not run an agent on it. See [the validation record](../thox/VALIDATION.md). |

## Questions

**Can the agent approve its own actions?** No. Its own input is marked as
automation and never counts, on any setting. This is checked (C11).

**Can I approve from the stream if I really want to?** Not in this edition. The
upstream behaviour, where a viewer counts as a person at the machine, is still
in the binary and is what you get if you run it without the profile. It is not
supported on ThoxMini Desk Edition.

**Does anything leave the device?** This software opens no network port and
starts no service. What an agent does with the pictures it receives depends on
that agent.

**Which model does it use?** None. See Configuration.

**Does it work on the HDMI desktop?** It has only been tried on the streamed
desktop.
