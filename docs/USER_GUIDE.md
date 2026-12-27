# ThoxDive user guide

ThoxDive lets a model propose desktop actions. The local control layer decides whether each action can run. The [ThoxKey text profile](../presets/thoxkey-text.toml) uses a local Ollama model and asks you to confirm each step on the computer. It can enter a note, open a specific address or use a keyboard shortcut.

**Engineering preview.** Start in a disposable document. A supported command can still target the wrong window if you move focus. Check the proposed input and the active application before you confirm. See [validation](../VALIDATION.md) for the measured results and hardware limits.

## Try a note

Follow the [quick start](QUICKSTART.md) to build ThoxDive and load its model. In an empty text field, try this request.

> Type this note: Austin client visit, dinner $59.00

The model can propose only the typing step. If it proposes a new tab, a different amount or an extra Enter key, ThoxDive rejects the proposal before desktop input. Check the active field on the desktop. The review card can collapse whitespace or hide protected text. Cancel if you cannot verify the proposed action. Confirm in person to allow that step, or cancel to leave the field alone. Letting the timer expire cancels the pending action.

After the input is sent, ThoxDive ends the turn. Check the field yourself. A receipt for keyboard input cannot establish that an application saved a document or submitted a form.

## Write an explicit request

These rules apply to proposals from the model. ThoxDive handles some built-in commands locally, including certain page and scrolling shortcuts. Those commands still go through the control layer.

The shipped text profiles enable `grounded_steps = true`. ThoxDive reads up to eight ordered steps from your current request. It offers the model one tool at a time and compares each proposed action to the next step after translating shortcuts for your operating system. It never fills in a missing action for the model. Text from a window title or an earlier message cannot add a step.

| Request | What ThoxDive checks |
|---|---|
| `Open a new browser tab.` | The new-tab shortcut for your operating system |
| `Visit example.org/Report` | The exact address, including the case of the path |
| `Open example.org then type: Visit notes` | The exact address first. If the result is uncertain, ThoxDive stops before typing. |
| `Type: save and delete` | One literal text entry containing the words “save and delete” |
| `Type "Reviewed" then save` | Type the quoted words first, then propose the Save shortcut |
| `Press Ctrl+Shift+P` | One explicit chord, including all specified modifiers |
| `Select all then delete the selection` | Two ordered steps. The control layer still reviews deletion. |
| `Launch Editor` or `Switch to Editor` | The corresponding application or window action and the exact target |
| `Wait 250 ms then reload` | The requested delay, then one reload |

Use simple English commands. Your desktop backend must support the key names you specify. Separate steps with “then”, “and then”, “and” or a comma followed by “then”. Unquoted typing consumes the rest of the request as literal text. Use straight double quotes around the text when another step follows. Keep each note on one line. When entering an address, put sentence punctuation outside the request. Bare domains use HTTPS. Localhost and IPv4 literals without a scheme use HTTP. Explicit HTTP and HTTPS addresses retain their scheme.

Named shortcuts include `new_tab`, `close_tab`, `reopen_tab`, `next_tab`, `previous_tab`, `reload`, `history`, `back`, `forward`, `address_bar`, `find`, `new_window`, `save`, `copy`, `cut`, `paste`, `select_all`, `undo`, `redo` and `delete`. The [routine table](../src/models/brain/routines.rs) lists the platform shortcuts.

### When a page opens but the note stays empty

A browser may open a page successfully while the default OS verifier lacks enough evidence to confirm the destination. ThoxDive stops before typing. Check the address yourself, click in the intended field and issue only the remaining command, for example `Type: Visit notes`. Repeating the full request could open another tab. A visible change in a screen region alone cannot establish which site is open.

### What happens when a step fails

- **No action taken.** ThoxDive could not parse the complete request. It stops locally before sending it to the model. Break it into smaller commands. Use Guide mode for questions.
- **STEP_MISMATCH.** The model proposed a different action, a different argument or several actions at once. The entire batch is rejected. The model has a limited opportunity to correct the proposal.
- **Stopped.** The next proposal was missing, the action failed or the result was uncertain. Inspect the application before asking again. Input may already have reached it.
- **Requested steps sent.** The control layer reported execution or confirmed verification for each step. Verify the final state in the application.

## Choose a profile

The [root preset](../thoxdive.thox.toml) and the [ThoxKey text preset](../presets/thoxkey-text.toml) both contain these settings.

```toml
[providers.thox]
kind = "ollama"
endpoint = "http://127.0.0.1:11434"
model = "Thox-ai/thoxqwen3.8-2b-reason:thoxkey"
vision = false
grounded_steps = true
thinking = false
timeout_secs = 180

[control]
execution_mode = "step_confirm"
```

Copy a complete preset for the remaining routing settings. When updating an existing Ollama or OpenAI-compatible chat provider, add `grounded_steps = true` alongside `vision = false` and retain `step_confirm`. Older text-only profiles that omit the new option keep the general keyboard tools and immediate-repeat check. Vision profiles retain their screenshot path. A profile that combines grounded steps with screenshots is rejected.

- **Step confirm** asks for a physical click before each action. The model cannot authorize its own input.
- **Standard** holds risky actions for review. Use the provided virtual-display harness only in an isolated test environment.
- **Dry run** records a plan without sending input.
- **Guide** answers in words with no desktop tools available to a text-only Brain.

Moving the mouse or pressing a key can pause automation. Press Escape twice to stop. See the [safety documentation](../SECURITY.md).

## What the model receives

With `vision = false`, the Brain receives your request, tool results and a short description of the active window. A typical observation looks like this.

```json
{"active_window":{"app":"notes","title":"Untitled","accepts_text":true}}
```

Window metadata depends on the desktop backend. A missing window is reported as `null`. The title is clipped to 160 characters and JSON-quoted. ThoxDive can still observe the desktop locally for safety and verification. It does not attach a screenshot to a text-only Brain request. The preset sends requests to the local Ollama endpoint. If you configure a remote provider, window titles and task text may leave your computer. Review [configuration](configuration.md) and avoid sensitive test data.

## Desktop and companion support

The ThoxKey profile runs on the host computer. The Linux session tests use a virtual X11 display and a browser. Earlier Apple silicon builds and logic checks are recorded separately. Physical ThoxMini execution, USB delivery and a person completing the confirmation flow remain separate acceptance tasks. See the [development queue](../DEVELOPMENT_QUEUE.md).

A text-only Brain cannot point at a control. The separate `thoxdive mcp --thox-review --config <profile>` companion mode requires built-in routes and `step_confirm`. A companion can inspect status, observe the screen, stop, or propose one left click after checking its view again. Only the person at the computer can confirm the click. See the [ThoxDesk connection check](../VALIDATION.md) for the scope of the virtual test.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Ollama connection failed | Run `thoxdive --config presets/thoxkey-text.toml doctor` and check that the local service and model are available. |
| No active window on Linux | Start from a graphical session and focus the intended app. Check the display and the window manager. |
| The task requires a click | Use a supported keyboard route or take over manually. A text-only Brain cannot use pointer tools. |
| A request was refused | Give the exact target or literal text. Avoid conditional instructions. Check for a missing quote or an extra step. |
