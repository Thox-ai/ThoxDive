# Design notes: TXF on the HUD and console

ThoxBareDive applies the THOX Experience Fabric (TXF 5.1) tokens to the DeskDive HUD, and reads the Quiet Precision principles as rules for a screen surface. Layout, motion, sizes and wording are upstream's and unchanged.

## Tokens

| Role | Value | Where |
| --- | --- | --- |
| Canvas | `#0A0A0A` | Pill, card and panel body |
| Text | `#FAFAFA` | Labels, card title, primary button |
| Secondary text | `#A3A3A3` | Card detail line, hints |
| Active | `#05A451` | Running orb, card border, on-screen marks, companion |
| Active tint | `#37C77A` | Pointer trail, selection glow, companion highlight |
| Pause and timers | `#FFD394` | Paused state, auto-cancel countdown |
| Control surface | `#303030` | Secondary button |

## Rules applied

| Principle | Reading for this surface | Result |
| --- | --- | --- |
| H1 One job | Each mark has one named job | Green means the agent is acting. Amber means paused or timed. |
| H6 Neutral field | Colour only by meaning | The Stop control is neutral. It is a control, not a state. The blue glow is gone. |
| H9 State without noise | Few controls, no wrong path | One card at a time, two buttons, unchanged from upstream. |
| H10 One object | Same words everywhere | ThoxBare cards read `Run:` then `Send:`, the same two decisions as its terminal. |

## Evidence and limits

- Frames in `docs/previews/` come from the real renderer through `tests/preview_capture.rs`, composited over flat grey. They are not photographs of a desktop.
- Console screens come from the real `deskdive ui` in a virtual terminal. The console uses the terminal's own colours by default, so the colours shown are an example.
- Secondary text, control surface and the light-palette warning colour are choices made here. TXF does not publish them for this surface.
- Not reviewed on a physical display, in light surroundings, or for colour-vision deficiency. Green and amber are also separated by shape (dot and bars).
- The uplink is saved and shown as ThoxBare. The console and binary keep the DeskDive name so upstream merges stay small. The companion figure is upstream's optional, non-default HUD style and is kept. Deny and Allow once are the host's fixed labels, because agent-supplied button text is untrusted. These are recommended defaults and can be reversed.
- `previews/desktop-run-card.png` is a capture of a real daemon session on a virtual X11 display with no other windows.
