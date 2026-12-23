# Previews

Real screenshots from live ThoxOSDive sessions on 2026-12-22. Nothing here is a mockup.

Conditions for all four: Linux X11 virtual display at 1280 x 800, ThoxQwen3.8-2B-Reason on Ollama as the text-only Brain, a test browser showing the local notes page from `scripts/thox/live/notes.html`. The browser's own banner is part of the capture.

| File | What it shows |
|---|---|
| `hud-thinking.png` | The status pill while the model decides its next step: Thinking, the annotate control and Stop. |
| `hud-running.png` | The pill while an action is being carried out: Running. |
| `confirm-card.png` | The shipped preset (`step_confirm`): the model proposed typing a note. The card names the action, shows the text, counts down and offers Cancel and Confirm. The click must be physical. |
| `note-typed.png` | The result of a passing run: the note typed by the model, 21 characters, and the window title updated. |

![Status pill: Thinking](hud-thinking.png)

![Status pill: Running](hud-running.png)

![Confirm card](confirm-card.png)

![Note typed](note-typed.png)

Not captured yet: macOS and Windows, the terminal console (`thoxdive ui`), and a session on a full desktop with several windows.

## Recorded sessions, 2026-12-22

Five sessions recorded end to end with the renamed `thoxdive` binary, with seven screens and one cut video: [sessions-2026-12-22/](sessions-2026-12-22/). That folder's README lists each request, what happened and what the video cuts.

![Closing a tab is held for a physical click](sessions-2026-12-22/06-close-held.png)
