# Recorded sessions, 2026-12-22

Five real ThoxDive sessions, each recorded from a fresh test browser, with seven screens taken from the recordings and one cut video. Nothing here is a mockup and nothing was staged between a request and its recording.

Conditions: Linux X11 virtual display at 1280 x 800, `thoxdive` built from `03d0e57`, `Thox-ai/thoxqwen3.8-2b-reason:thoxkey` on Ollama as the text-only Brain, a test browser showing `scripts/thox/live/notes.html`. The browser's own banner and sign-in prompt are part of the capture. The browser had a blank local new-tab page and no route to remote hosts.

How to repeat it: `scripts/thox/live/record_scenes.sh page tab reload confirm close`, then `scripts/thox/live/cut_scenes.py`.

| Session | Profile | Request | What happened |
|---|---|---|---|
| page | standard | Go to 127.0.0.1:8080/notes.html in this browser. | The model asked for `open_address`. The page opened in a second tab. The model then asked for three more steps over about 40 seconds. Nothing else changed on screen. |
| tab | standard | Open a new browser tab. | The model asked for `new_tab`. ThoxDive pressed Ctrl+T. The model asked for the same step again and the turn ended. |
| reload | standard | Reload this page. | The model asked for `reload`. ThoxDive pressed Ctrl+R and the page counter went from 1 to 2. The model then asked for four more steps over about 45 seconds. Nothing else changed on screen. |
| confirm | step_confirm, as shipped in `presets/thoxkey-text.toml` | Open a new browser tab. | The card showed Press Ctrl+t and waited ten seconds for a physical click. Nobody clicked. No tab opened. The session ended Paused. |
| close | standard | Close the current browser tab. | The safety gate held Ctrl+w behind the same card. Nobody clicked. Both tabs stayed open. |

The page request was recorded twice. In the first take the model asked for `new_tab` twice, the repeat guard ended the turn and no page was open. The table and the video show the second take.

A sixth request, the browser history page, also finished correctly. It is not in this folder because the history page shows the browser vendor's logo and sign-in promotion.

| File | What it shows |
|---|---|
| `01-thinking.png` | A request has been sent. The status pill reads Thinking, with Stop. |
| `02-page-open.png` | The notes page opened in a second tab by `open_address`. The pill reads Running. |
| `03-new-tab.png` | A new tab opened by `new_tab`, with the blank local new-tab page. |
| `04-reload.png` | After `reload`: the key label Ctrl+r under the pill, and the page reads Loaded 2 times in this tab. |
| `05-confirm-card.png` | `step_confirm`: Press Ctrl+t, Click Confirm physically, Cancels in 9s. |
| `06-close-held.png` | Standard mode: closing a tab is held behind Press Ctrl+w, Click Confirm physically. |
| `07-after-timeout.png` | The card expired with no click. Both tabs are still open. |
| `session.mp4` | The five sessions joined, 66 seconds, 12 frames per second, no sound, no text drawn on the picture. |
| `session.vtt` | Captions for the video. They state each request and say where a wait was cut. |

## What the video cuts

The recordings keep every second. The video does not. Inside each session it removes the wait before the first step (11 to 18 seconds on this two-core machine with no GPU) and, in the page and reload sessions, the 40 to 45 seconds during which the model kept asking for steps that changed nothing on screen. Each cut is a short dissolve. Sessions are joined with a fade through black. The uncut recordings are not in this repository because of their size.

![Closing a tab is held for a physical click](06-close-held.png)
