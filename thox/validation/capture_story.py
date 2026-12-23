#!/usr/bin/env python3
# SPDX-License-Identifier: MIT OR Apache-2.0
# Copyright (c) 2026 Thox.ai LLC
"""Capture the end-user screens for the documentation, from a live desktop.

Drives a streamed desktop through one short session and saves what a person
watching the stream sees at each step. The "agent" here is this script calling
the six MCP tools in a fixed order: no model is involved, and the captions in
docs/previews/README.md say so.

Every frame is a full-screen grab of the X display (so the on-screen overlay is
in it), taken with ffmpeg. Nothing is drawn, composited or retouched afterwards.

Usage (as the desktop user, with the desktop running):
  capture_story.py --binary /usr/lib/thox/thoxdive/thoxdive \
      --attach-display <display> --rfb-socket <stream-socket> --out docs/previews

The terminal launcher's position is passed in (--terminal-at X,Y) because it
depends on the desktop's panel; the default is the ThoxOS Desktop Mini panel.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import DEFAULT_PROFILE, Display, Lab, structured  # noqa: E402


def grab(display: Display, screen: tuple[int, int], path: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "x11grab", "-draw_mouse", "1",
         "-video_size", f"{screen[0]}x{screen[1]}", "-i", display.env["DISPLAY"], "-frames:v", "1", str(path)],
        check=True,
        timeout=30,
    )
    print(f"saved {path.name}", flush=True)


def act(agent, lab: Lab, action: dict, **extra) -> dict:
    arguments = {"envelope": lab.envelope(agent), "action": action}
    arguments.update(extra)
    return structured(agent.tool("desktop_act", arguments))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--binary", required=True)
    parser.add_argument("--profile", default=str(DEFAULT_PROFILE))
    parser.add_argument("--attach-display", type=int, required=True)
    parser.add_argument("--rfb-socket", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--terminal-at", default="100,20", help="pixel position of the terminal launcher")
    parser.add_argument("--doctor-command", default="thox-thoxdive doctor", help="typed into the terminal for the last frame")
    args = parser.parse_args()

    for tool in ("ffmpeg", "xdotool", "xwininfo", "xprop"):
        if not shutil.which(tool):
            print(f"capture: {tool} is missing", file=sys.stderr)
            return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    display = Display(args.attach_display, args.rfb_socket, None, None)
    lab = Lab(str(Path(args.binary).resolve()), Path(args.profile), display, out, None)
    width, height = lab.screen
    term_x, term_y = (int(v) for v in args.terminal_at.split(","))
    log: dict = {"screen": [width, height], "steps": []}

    def note(step: str, **data) -> None:
        log["steps"].append({"step": step, **data})

    try:
        lab.park_pointer()
        time.sleep(0.5)
        grab(display, lab.screen, out / "01-desktop.png")

        # --- session A: the agent works until an action needs approval -------
        agent = lab.agent("story")
        try:
            reply = act(agent, lab, {"click": {"target": {"point": {"x": term_x / width, "y": term_y / height}}, "button": "left", "count": 1}},
                        post_action="client_managed")
            note("agent clicks the terminal launcher", reply=reply)
            time.sleep(2.5)
            # Off the launcher, so its tooltip is not in the picture, and into
            # the new window, so the typing below has somewhere to go.
            reply = act(agent, lab, {"click": {"target": {"point": {"x": 0.25, "y": 0.45}}, "button": "left", "count": 1}},
                        post_action="client_managed")
            note("agent clicks into the terminal", reply=reply)
            time.sleep(1.2)
            grab(display, lab.screen, out / "02-agent-opens-terminal.png")

            reply = act(agent, lab, {"text": "echo Hello from the agent on ThoxOS"})
            note("agent types a line", reply=reply)
            time.sleep(0.8)
            grab(display, lab.screen, out / "03-agent-types.png")

            reply = act(agent, lab, {"key": {"chord": ["Return"]}})
            note("agent asks to press Return", reply=reply)
            if reply.get("status") == "reviewing":
                time.sleep(1.5)
                grab(display, lab.screen, out / "04-review-card.png")
                status = lab.settle_review(agent)
                time.sleep(1.0)
                grab(display, lab.screen, out / "05-not-approved.png")
                after = {
                    "state": status.get("state"),
                    "pause_cause": status.get("pause_cause"),
                    "agent_can_observe": "envelope" in agent.observe(width, height)[0],
                    "agent_resume": structured(agent.tool("session_resume")),
                }
                note("nobody approved; the card expired", **after)
            else:
                note("no review was raised for Return", reply=reply)
        finally:
            agent.close()

        # --- session B: the person at the stream takes over ------------------
        time.sleep(1.0)
        agent = lab.agent("story-takeover")
        viewer = lab.viewer()
        try:
            ident = agent.tool_async("desktop_act", {"envelope": lab.envelope(agent), "action": {"wait": {"secs": 5, "nanos": 0}}})
            time.sleep(1.0)
            viewer.sweep(width // 2 + 220, height // 2 + 200, width // 2 + 40, height // 2 + 90, steps=16)
            reply = structured(agent.wait(ident, timeout=30))
            status = agent.status()
            note("person moves the pointer through the stream", act_reply=reply, state=status.get("state"), pause_cause=status.get("pause_cause"))
            time.sleep(0.8)
            grab(display, lab.screen, out / "06-person-takes-over.png")
            stop = structured(agent.tool("session_stop"))
            note("agent stops its session", stop=stop, status_after_stop=agent.status())
        finally:
            viewer.close()
            agent.close()

        # --- the diagnostic, typed by this script into the open terminal -----
        time.sleep(1.0)
        display.run("xdotool", "key", "ctrl+u")
        display.run("xdotool", "type", "--delay", "12", "clear; " + args.doctor_command)
        display.run("xdotool", "key", "Return")
        time.sleep(9.0)
        grab(display, lab.screen, out / "07-diagnostic.png")
        note("diagnostic run in the terminal", command=args.doctor_command)
    finally:
        (out / "_story_log.json").write_text(json.dumps(log, indent=1, default=str) + "\n")
        lab.cleanup()
    print(json.dumps(log, indent=1, default=str)[:3500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
