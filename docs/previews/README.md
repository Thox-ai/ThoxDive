# Previews

Seven frames of one short session on a ThoxOS Desktop Mini desktop, in the
order a person watching the stream sees them.

**Where these were taken.** On a build host (x86_64), not on a ThoxMini. The
desktop is the ThoxOS Desktop Mini session on a TigerVNC virtual display, the
same kind of display a ThoxMini streams. The backdrop says so itself: "Demo in
the cloud · not a THOX device". Pictures from a real board replace these when
the board run is done.

**How.** `thox/validation/capture_story.py` drove the session and grabbed each
frame from the X display with ffmpeg. Nothing was drawn on, composited or
retouched. The agent in these frames is that script calling the six MCP tools
in a fixed order. No model is involved.

**The overlay's look.** The pill and the card are upstream DeskDive's design,
unchanged. They are not yet in the THOX design system.

| Frame | What it shows |
|---|---|
| ![](01-desktop.png) | **01. The desktop before the agent connects.** |
| ![](02-agent-opens-terminal.png) | **02. The agent opened the terminal.** It clicked the launcher in the bar, then clicked into the new window. The pill at the top says the agent is connected and ready, with a Stop control. |
| ![](03-agent-types.png) | **03. The agent typed a line.** Typing text is allowed. Nothing has run yet. |
| ![](04-review-card.png) | **04. The agent asked to press Return.** Running a command is an action that needs approval, so a review card appears and counts down. |
| ![](05-not-approved.png) | **05. Nobody approved, so nothing ran.** On ThoxMini Desk Edition a click from the stream does not approve a card. The card expired, the agent is paused, and the typed line is still sitting at the prompt with no output under it. |
| ![](06-person-takes-over.png) | **06. A person moved the pointer through the stream.** In a second session, the agent was in the middle of an action when the person at the stream moved the mouse. The agent stopped at once and cannot resume by itself. |
| ![](07-diagnostic.png) | **07. The diagnostic.** `thox-deskdive doctor` in the terminal. The remote viewer row states the rule in force. |

## Limits of what these show

- Frame 04's card says "Click Confirm physically". On this device nobody can,
  by design, so the card is a dead end for now. Replacing it with a clear
  refusal, or an approval step outside the stream, is open work.
- Frame 05 and 06 show a resume control. From the stream it does nothing, for
  the same reason. The agent starts a new session instead.
- Frame 06's wording ("External input paused automation under opt-in.") is
  upstream's developer wording, not end-user copy.

## Ask THOXY

Three frames from the Ask THOXY walkthrough (`thoxmini/verify_desktop.py
--synthetic-display --screens <folder>`), taken on the same build host on
2026-12-22 from the source in this repository. The app window is real. The
desktop behind it is a drawn test dialog, the workstation is a fixture on
loopback, and the reply is the fixture's: no model is involved, which the
frames say themselves ("fixture:vision", "Fixture reply."). Not a THOX device.

| Frame | What it shows |
|---|---|
| ![](ask-thoxy-01-select.png) | **Crop to the one dialog.** The outlined area is what would be shared. Sending stays off until the crop is applied. |
| ![](ask-thoxy-02-review.png) | **Review before sharing.** The exact picture, the question, the model and the address. Cancel has focus. |
| ![](ask-thoxy-03-answer.png) | **A text suggestion.** The person decides what to click. This source has no Desk client, so the two app launch buttons of a device build are absent. |
