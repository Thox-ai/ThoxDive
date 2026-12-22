#!/usr/bin/env python3
# SPDX-License-Identifier: MIT OR Apache-2.0
# Copyright (c) 2026 Thox.ai LLC
"""Acceptance checks for DeskDive on a streamed X desktop (ThoxMini Desk Edition).

It plays two parts against one display:

  * the AGENT, through `deskdive mcp` (line-delimited JSON-RPC on stdio);
  * the PERSON AT THE STREAM, through the display server's own RFB socket,
    which is the path a browser viewer takes.

and checks what the binary does when the two meet. Nothing here is mocked: the
pointer position is read back from the X server, and every refusal is paired
with a control run that proves the same input is accepted when the rule is off.

Usage
-----
  # start a throwaway TigerVNC display and test against it
  validate.py --binary target/debug/deskdive

  # test the desktop a device is already streaming (run as the desktop user)
  validate.py --binary /usr/lib/thox/deskdive/deskdive \
              --attach-display <display> --rfb-socket <stream-socket>

  # also check the installed command
  validate.py --binary ... --wrapper /usr/local/bin/thox-deskdive

Writes <out>/report.json and prints one line per check. Exit 0 only when every
check passed; a skipped check is not a pass and makes the exit code 3.

Needs python3 (standard library only), Xvnc (TigerVNC) unless attaching,
xdotool, xwininfo and xprop.
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import hashlib
import json
import os
import platform
import queue
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_PROFILE = HERE.parent / "thoxmini-desk" / "deskdive.toml"
EXPECTED_TOOLS = [
    "desktop_observe",
    "desktop_act",
    "overlay_annotate",
    "session_status",
    "session_resume",
    "session_stop",
]
# Where the Confirm button sits inside the review card at hud_scale 1.0,
# measured from the card's bottom-right corner. The control check C08 fails if
# this is ever wrong, so a moved button cannot turn the refusal checks green.
CONFIRM_FROM_RIGHT = 59
CONFIRM_FROM_BOTTOM = 33
CONFIRM_SETTLE_S = 1.2


class Skip(Exception):
    """A check could not run here. Reported as skipped, never as passed."""


# --------------------------------------------------------------------------
# The person at the stream: a minimal RFB 3.8 client.
# --------------------------------------------------------------------------
class Viewer:
    """Connects to the display server like a browser viewer and sends input."""

    def __init__(self, socket_path: str) -> None:
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(10)
        self.sock.connect(socket_path)
        self._recv(12)
        self.sock.sendall(b"RFB 003.008\n")
        count = self._recv(1)[0]
        if count == 0:
            size = struct.unpack(">I", self._recv(4))[0]
            raise ConnectionError("display server refused: " + self._recv(size).decode("utf-8", "replace"))
        offered = list(self._recv(count))
        if 1 not in offered:
            raise ConnectionError(f"the stream wants a password (security types {offered}); this client has none")
        self.sock.sendall(bytes([1]))
        if struct.unpack(">I", self._recv(4))[0] != 0:
            raise ConnectionError("security handshake failed")
        self.sock.sendall(bytes([1]))  # shared: never evict a real viewer
        self.width, self.height = struct.unpack(">HH", self._recv(4))
        self._recv(16)
        name_len = struct.unpack(">I", self._recv(4))[0]
        self.name = self._recv(name_len).decode("utf-8", "replace")

    def _recv(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("display server closed the connection")
            buf += chunk
        return buf

    def move(self, x: int, y: int, buttons: int = 0) -> None:
        self.sock.sendall(struct.pack(">BBHH", 5, buttons, x, y))

    def sweep(self, x0: int, y0: int, x1: int, y1: int, steps: int = 10) -> None:
        for i in range(1, steps + 1):
            self.move(x0 + (x1 - x0) * i // steps, y0 + (y1 - y0) * i // steps)
            time.sleep(0.02)

    def click(self, x: int, y: int) -> None:
        self.move(x, y)
        time.sleep(0.05)
        self.move(x, y, 1)
        time.sleep(0.06)
        self.move(x, y, 0)
        time.sleep(0.05)

    def key(self, keysym: int) -> None:
        self.sock.sendall(struct.pack(">BBHI", 4, 1, 0, keysym))
        time.sleep(0.04)
        self.sock.sendall(struct.pack(">BBHI", 4, 0, 0, keysym))
        time.sleep(0.04)

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


# --------------------------------------------------------------------------
# The agent: `deskdive mcp` over stdio.
# --------------------------------------------------------------------------
class Agent:
    def __init__(self, binary: str, config: Path, env: dict[str, str]) -> None:
        self.proc = subprocess.Popen(
            [binary, "--config", str(config), "mcp"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            env=env,
        )
        self._lines: queue.Queue[str | None] = queue.Queue()
        self._errors: list[str] = []
        threading.Thread(target=self._pump, args=(self.proc.stdout, self._lines.put), daemon=True).start()
        threading.Thread(target=self._pump, args=(self.proc.stderr, self._errors.append), daemon=True).start()
        self._next = 1
        self._pending: dict[int, dict] = {}
        init = self.call(
            "initialize",
            {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "thox-validate", "version": "1"}},
        )
        self.server = init.get("result", {}).get("serverInfo", {})
        self._write({"jsonrpc": "2.0", "method": "notifications/initialized"})

    @staticmethod
    def _pump(stream, sink) -> None:
        try:
            for line in stream:
                sink(line)
        finally:
            sink(None)

    def _write(self, message: dict) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def send(self, method: str, params: dict | None = None) -> int:
        ident = self._next
        self._next += 1
        message: dict = {"jsonrpc": "2.0", "id": ident, "method": method}
        if params is not None:
            message["params"] = params
        self._write(message)
        return ident

    def wait(self, ident: int, timeout: float = 45.0) -> dict:
        if ident in self._pending:
            return self._pending.pop(ident)
        deadline = time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError(f"no reply to request {ident} within {timeout:.0f} s")
            try:
                line = self._lines.get(timeout=left)
            except queue.Empty as exc:
                raise TimeoutError(f"no reply to request {ident} within {timeout:.0f} s") from exc
            if line is None:
                raise RuntimeError("deskdive mcp exited: " + self.stderr_tail())
            try:
                reply = json.loads(line)
            except json.JSONDecodeError:
                continue
            if reply.get("id") == ident:
                return reply
            if "id" in reply:
                self._pending[reply["id"]] = reply

    def call(self, method: str, params: dict | None = None, timeout: float = 45.0) -> dict:
        return self.wait(self.send(method, params), timeout)

    def tool(self, name: str, arguments: dict | None = None, timeout: float = 45.0) -> dict:
        return self.call("tools/call", {"name": name, "arguments": arguments or {}}, timeout)

    def tool_async(self, name: str, arguments: dict) -> int:
        return self.send("tools/call", {"name": name, "arguments": arguments})

    def status(self) -> dict:
        return structured(self.tool("session_status"))

    def observe(self, width: int, height: int) -> tuple[dict, bytes]:
        reply = self.tool("desktop_observe", {"max_size": [width, height]})
        meta, image = {}, b""
        for part in reply.get("result", {}).get("content", []):
            if part.get("type") == "text" and not meta:
                try:
                    meta = json.loads(part["text"])
                except json.JSONDecodeError:
                    meta = {}
            elif part.get("type") == "image" and not image:
                image = base64.b64decode(part.get("data", ""))
        if not meta and "error" in reply:
            meta = {"error": reply["error"]}
        return meta, image

    def stderr_tail(self) -> str:
        return "".join(line for line in self._errors if line)[-800:]

    def close(self) -> None:
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()
            try:
                self.proc.wait(timeout=5)
            except Exception:
                pass


def structured(reply: dict) -> dict:
    if "error" in reply:
        return {"error": reply["error"]}
    result = reply.get("result", {})
    if isinstance(result.get("structuredContent"), dict):
        return result["structuredContent"]
    for part in result.get("content", []):
        if part.get("type") == "text":
            try:
                value = json.loads(part["text"])
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                return value
    return {}


# --------------------------------------------------------------------------
# The display.
# --------------------------------------------------------------------------
class Display:
    """A TigerVNC display this run started, or one it was told to attach to."""

    def __init__(self, number: int, rfb_socket: str, owned: subprocess.Popen | None, workdir: Path | None) -> None:
        self.number = number
        self.rfb_socket = rfb_socket
        self.owned = owned
        self.workdir = workdir
        self.env = {"DISPLAY": f":{number}"}

    @classmethod
    def start(cls, geometry: str) -> "Display":
        xvnc = shutil.which("Xvnc") or shutil.which("Xtigervnc")
        if not xvnc:
            raise SystemExit("validate: Xvnc is not installed (package tigervnc-standalone-server)")
        workdir = Path(tempfile.mkdtemp(prefix="thox-validate-display-"))
        os.chmod(workdir, 0o700)
        sock = workdir / "rfb.sock"
        for number in range(91, 100):
            if Path(f"/tmp/.X11-unix/X{number}").exists():
                continue
            proc = subprocess.Popen(
                [xvnc, f":{number}", "-rfbunixpath", str(sock), "-rfbunixmode", "0600", "-rfbport", "-1",
                 "-SecurityTypes", "None", "-geometry", geometry, "-depth", "24", "-AlwaysShared=1",
                 "-nolisten", "tcp", "-desktop", "thox-validate"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            for _ in range(60):
                if sock.exists() or proc.poll() is not None:
                    break
                time.sleep(0.1)
            if proc.poll() is None and sock.exists():
                return cls(number, str(sock), proc, workdir)
            if proc.poll() is None:
                proc.kill()
        raise SystemExit("validate: could not start Xvnc on displays 91 to 99")

    def tcp_listening(self) -> bool:
        """True when 5900 + display is listening: the stream must be socket only."""
        port = f":{5900 + self.number:04X}"
        for table in ("/proc/net/tcp", "/proc/net/tcp6"):
            try:
                rows = Path(table).read_text().splitlines()[1:]
            except OSError:
                continue
            for row in rows:
                cols = row.split()
                if len(cols) > 3 and cols[3] == "0A" and cols[1].endswith(port):
                    return True
        return False

    def run(self, *argv: str, timeout: float = 10.0) -> str:
        env = dict(os.environ, **self.env)
        env.pop("WAYLAND_DISPLAY", None)
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=env).stdout

    def size(self) -> tuple[int, int]:
        for line in self.run("xwininfo", "-root").splitlines():
            line = line.strip()
            if line.startswith("-geometry"):
                dims = line.split()[1].split("+")[0]
                width, height = dims.split("x")
                return int(width), int(height)
        raise RuntimeError("could not read the display size (is xwininfo installed and the display up?)")

    def pointer(self) -> tuple[int, int]:
        out = self.run("xdotool", "getmouselocation")
        fields = dict(item.split(":", 1) for item in out.split() if ":" in item)
        return int(fields["x"]), int(fields["y"])

    def review_card(self, screen: tuple[int, int]) -> tuple[int, int, int, int]:
        """Geometry (x, y, w, h) of DeskDive's review card: the largest mapped
        top-level window that DeskDive tagged and that is not the full-screen canvas."""
        best: tuple[int, int, int, int] | None = None
        for line in self.run("xwininfo", "-root", "-children").splitlines():
            line = line.strip()
            if not line.startswith("0x"):
                continue
            wid = line.split()[0]
            geometry = next((tok for tok in line.split() if "x" in tok and "+" in tok and tok[0].isdigit()), None)
            if not geometry:
                continue
            try:
                dims, x, y = geometry.split("+", 2)
                width, height = (int(v) for v in dims.split("x"))
                x, y = int(x), int(y)
            except ValueError:
                continue
            if width < 200 or height < 80 or (width, height) == screen:
                continue
            props = self.run("xprop", "-id", wid, "_DESKDIVE_PILL", "_DESKDIVE_PANEL", "_DESKDIVE_CANVAS")
            if "= 1" not in props:
                continue
            if best is None or width * height > best[2] * best[3]:
                best = (x, y, width, height)
        if best is None:
            raise RuntimeError("no DeskDive review card is on the display")
        return best

    def stop(self) -> None:
        if self.owned is not None:
            self.owned.send_signal(signal.SIGTERM)
            try:
                self.owned.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.owned.kill()
        if self.workdir is not None:
            shutil.rmtree(self.workdir, ignore_errors=True)


# --------------------------------------------------------------------------
# Scenarios.
# --------------------------------------------------------------------------
def make_config(profile: Path, target: Path, **overrides: str) -> Path:
    """Copy the shipped profile with named [control] keys replaced. Every key
    must already be in the profile, so a renamed setting fails loudly here."""
    lines = profile.read_text().splitlines()
    for key, value in overrides.items():
        hits = [i for i, line in enumerate(lines) if line.split("=")[0].strip() == key]
        if key == "x11_remote_viewer" and value == "physical":
            # The upstream default. Removing the line is the faithful way to get it.
            lines = [line for i, line in enumerate(lines) if i not in hits]
            continue
        if len(hits) != 1:
            raise RuntimeError(f"profile {profile} must set {key} exactly once (found {len(hits)})")
        lines[hits[0]] = f"{key} = {value}"
    target.write_text("\n".join(lines) + "\n")
    return target


class Lab:
    def __init__(self, binary: str, profile: Path, display: Display, out: Path, wrapper: str | None) -> None:
        self.binary = binary
        self.profile = profile
        self.display = display
        self.out = out
        self.wrapper = wrapper
        self.screen = display.size()
        self.results: list[dict] = []
        self._scratch = Path(tempfile.mkdtemp(prefix="thox-validate-"))

    def env(self, name: str, sticky_external: bool) -> dict[str, str]:
        home = self._scratch / name
        runtime = home / "run"
        runtime.mkdir(parents=True, exist_ok=True)
        os.chmod(runtime, 0o700)
        env = {
            "HOME": str(home),
            "XDG_RUNTIME_DIR": str(runtime),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "LANG": "C.UTF-8",
            "DISPLAY": self.display.env["DISPLAY"],
            "DESKDIVE_SESSION": "x11",
        }
        if sticky_external:
            env["DESKDIVE_X11_REMOTE_VIEWER"] = "external"
        return env

    def agent(self, name: str, **overrides: str) -> Agent:
        sticky = overrides.get("x11_remote_viewer", '"external"') != "physical"
        env = self.env(name, sticky)
        config = make_config(self.profile, Path(env["HOME"]) / "deskdive.toml", **overrides)
        return Agent(self.binary, config, env)

    def viewer(self) -> Viewer:
        return Viewer(self.display.rfb_socket)

    # -- recording ----------------------------------------------------------
    def check(self, ident: str, title: str, body) -> None:
        started = time.monotonic()
        entry: dict = {"id": ident, "title": title}
        try:
            entry["evidence"] = body()
            entry["result"] = "pass"
        except Skip as exc:
            entry["result"] = "skip"
            entry["reason"] = str(exc)
        except AssertionError as exc:
            entry["result"] = "fail"
            entry["reason"] = str(exc)
        except Exception as exc:  # a crash in a check is a failure, with its cause
            entry["result"] = "fail"
            entry["reason"] = f"{type(exc).__name__}: {exc}"
        entry["seconds"] = round(time.monotonic() - started, 2)
        self.results.append(entry)
        mark = {"pass": "PASS", "fail": "FAIL", "skip": "SKIP"}[entry["result"]]
        tail = "" if entry["result"] == "pass" else f"  ({entry.get('reason', '')})"
        print(f"{mark}  {ident}  {title}{tail}", flush=True)

    # -- helpers ------------------------------------------------------------
    def park_pointer(self) -> None:
        """Put the pointer somewhere neutral with automation-style input, so no
        check starts from where the last one left it."""
        self.display.run("xdotool", "mousemove", str(self.screen[0] // 5), str(self.screen[1] * 4 // 5))
        time.sleep(0.2)

    def envelope(self, agent: Agent) -> dict:
        meta, _ = agent.observe(*self.screen)
        envelope = meta.get("envelope")
        assert isinstance(envelope, dict), f"observe returned no envelope: {meta}"
        return envelope

    def start_review(self, agent: Agent) -> tuple[tuple[int, int], tuple[int, int]]:
        """Ask for one click at the screen centre under step_confirm and wait
        for the review card. Returns (target pixel, Confirm button pixel)."""
        target = (self.screen[0] // 2, self.screen[1] // 2)
        reply = structured(agent.tool("desktop_act", {
            "envelope": self.envelope(agent),
            "action": {"click": {"target": {"point": {"x": 0.5, "y": 0.5}}, "button": "left", "count": 1}},
            "post_action": "client_managed",
        }))
        assert reply.get("status") == "reviewing", f"expected a review, got {reply}"
        card = None
        for _ in range(30):
            try:
                card = self.display.review_card(self.screen)
                break
            except RuntimeError:
                time.sleep(0.1)
        assert card is not None, "the review card never appeared on the display"
        # The card ignores a Confirm click for a short moment after it appears
        # (a guard against a click that was already on its way). A click sent
        # inside that window is dropped under every policy and the card then
        # times out, which would make the refusal checks pass for the wrong
        # reason. Wait well past it, and well inside the card's own timeout.
        time.sleep(CONFIRM_SETTLE_S)
        x, y, width, height = card
        return target, (x + width - CONFIRM_FROM_RIGHT, y + height - CONFIRM_FROM_BOTTOM)

    def settle_review(self, agent: Agent, seconds: float = 16.0) -> dict:
        """Wait until the review is over (approved, cancelled or timed out)."""
        status: dict = {}
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            status = agent.status()
            if status.get("review_id") is None:
                return status
            time.sleep(0.4)
        return status

    # -- checks -------------------------------------------------------------
    def c01_stream_is_socket_only(self) -> dict:
        assert Path(self.display.rfb_socket).is_socket(), f"{self.display.rfb_socket} is not a socket"
        assert not self.display.tcp_listening(), f"TCP port {5900 + self.display.number} is listening"
        viewer = self.viewer()
        try:
            name, size = viewer.name, (viewer.width, viewer.height)
        finally:
            viewer.close()
        assert size == self.screen, f"stream reports {size}, display is {self.screen}"
        return {"socket": "unix", "tcp_listener": False, "stream_name": name, "stream_size": list(size)}

    def _doctor(self, argv: list[str], env: dict[str, str]) -> dict:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=90, env=env)
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise AssertionError(f"doctor printed no JSON (exit {proc.returncode}): {proc.stderr[-300:]}") from exc

    def c02_doctor_with_profile(self) -> dict:
        env = self.env("doctor", sticky_external=True)
        config = make_config(self.profile, Path(env["HOME"]) / "deskdive.toml")
        report = self._doctor([self.binary, "--config", str(config), "doctor", "--json"], env)
        failed = [c["name"] for c in report["checks"] if not c["ok"]]
        assert report.get("status") == "ok" and not failed, f"doctor is not ok: {failed}"
        row = next((c for c in report["checks"] if c["name"] == "X11 remote viewer input"), None)
        assert row is not None, "doctor has no remote viewer row: the display reports no viewer devices"
        assert "external input" in row["detail"], f"viewer policy is not external: {row['detail']}"
        return {"checks": len(report["checks"]), "failed": failed, "viewer_row": row["detail"]}

    def c03_installed_command(self) -> dict:
        if not self.wrapper:
            raise Skip("no --wrapper given")
        env = self.env("wrapper", sticky_external=False)
        # No DESKDIVE_* and no --config from here: the installed command must
        # bring the profile and the policy itself.
        env.pop("DESKDIVE_SESSION", None)
        report = self._doctor([self.wrapper, "doctor", "--json"], env)
        failed = [c["name"] for c in report["checks"] if not c["ok"]]
        assert report.get("status") == "ok" and not failed, f"doctor is not ok: {failed}"
        row = next((c for c in report["checks"] if c["name"] == "X11 remote viewer input"), None)
        assert row is not None and "external input" in row["detail"], f"installed command is not external: {row}"
        return {"checks": len(report["checks"]), "viewer_row": row["detail"]}

    def c04_agent_sees_the_screen(self) -> dict:
        agent = self.agent("observe")
        try:
            tools = [t["name"] for t in agent.call("tools/list").get("result", {}).get("tools", [])]
            assert tools == EXPECTED_TOOLS, f"tool list changed: {tools}"
            meta, image = agent.observe(*self.screen)
            assert image[:3] == b"\xff\xd8\xff", "observe returned no JPEG"
            bounds = meta.get("bounds", {})
            assert (bounds.get("width"), bounds.get("height")) == self.screen, f"observe bounds {bounds}"
            (self.out / "observe.jpg").write_bytes(image)
            return {"server": agent.server, "tools": tools, "jpeg_bytes": len(image), "bounds": bounds}
        finally:
            agent.close()

    def c05_agent_moves_the_pointer(self) -> dict:
        self.park_pointer()
        agent = self.agent("act")
        try:
            before = self.display.pointer()
            reply = structured(agent.tool("desktop_act", {
                "envelope": self.envelope(agent),
                "action": {"move": {"target": {"point": {"x": 0.5, "y": 0.5}}}},
                "post_action": "client_managed",
            }))
            assert reply.get("status") == "executed", f"move was not executed: {reply}"
            after = self.display.pointer()
            target = (self.screen[0] // 2, self.screen[1] // 2)
            assert abs(after[0] - target[0]) <= 1 and abs(after[1] - target[1]) <= 1, f"pointer at {after}, wanted {target}"
            return {"before": list(before), "after": list(after), "target": list(target), "reply": reply}
        finally:
            agent.close()

    def _takeover(self, name: str, **overrides: str) -> dict:
        self.park_pointer()
        agent = self.agent(name, **overrides)
        viewer = self.viewer()
        try:
            ident = agent.tool_async("desktop_act", {
                "envelope": self.envelope(agent),
                "action": {"wait": {"secs": 4, "nanos": 0}},
            })
            time.sleep(1.0)
            viewer.sweep(200, 200, 420, 330, steps=14)
            reply = agent.wait(ident, timeout=30)
            status = agent.status()
            resume = agent.tool("session_resume")
            return {
                "act_reply": structured(reply),
                "state": status.get("state"),
                "pause_cause": status.get("pause_cause"),
                "resume_by_agent": structured(resume),
            }
        finally:
            viewer.close()
            agent.close()

    def c06_person_pauses_the_agent(self) -> dict:
        got = self._takeover("takeover-profile")
        assert got["state"] == "paused", f"the session was not paused: {got}"
        assert "error" in got["act_reply"], f"the action ran to completion: {got['act_reply']}"
        assert "error" in got["resume_by_agent"], "the agent cleared the pause itself"
        return got

    def c07_pause_needs_the_opt_in(self) -> dict:
        got = self._takeover("takeover-no-optin", interrupt_on_external_input="false")
        assert got["state"] != "paused", f"viewer input paused the agent without the opt-in: {got}"
        assert got["act_reply"].get("status") == "executed", f"the action did not finish: {got['act_reply']}"
        return got

    def _review(self, name: str, clicker: str, **overrides: str) -> dict:
        self.park_pointer()
        agent = self.agent(name, execution_mode='"step_confirm"', **overrides)
        viewer = self.viewer() if clicker == "viewer" else None
        try:
            before = agent.status()
            target, confirm = self.start_review(agent)
            if viewer is not None:
                viewer.click(*confirm)
            else:
                self.display.run("xdotool", "mousemove", str(confirm[0]), str(confirm[1]), "click", "1")
            status = self.settle_review(agent)
            time.sleep(0.6)
            pointer = self.display.pointer()
            executed = abs(pointer[0] - target[0]) <= 1 and abs(pointer[1] - target[1]) <= 1
            return {
                "clicked_by": clicker,
                "confirm_button": list(confirm),
                "target": list(target),
                "pointer_after": list(pointer),
                "action_ran": executed,
                "state_after": status.get("state"),
                "pause_cause": status.get("pause_cause"),
                "review_open_after": status.get("review_id") is not None,
                "next_seq": [before.get("next_seq"), status.get("next_seq")],
            }
        finally:
            if viewer is not None:
                viewer.close()
            agent.close()

    def c08_control_viewer_can_approve_upstream(self) -> dict:
        got = self._review("review-physical-viewer", "viewer", x11_remote_viewer="physical", interrupt_on_external_input="false")
        assert got["action_ran"], f"the control did not approve, so the refusal checks prove nothing: {got}"
        return got

    def c09_viewer_cannot_approve(self) -> dict:
        got = self._review("review-external-viewer", "viewer", interrupt_on_external_input="false")
        assert not got["action_ran"], f"a viewer click approved the action under the external policy: {got}"
        assert not got["review_open_after"], f"the review never closed: {got}"
        return got

    def c10_viewer_cannot_approve_with_shipped_profile(self) -> dict:
        got = self._review("review-profile-viewer", "viewer")
        assert not got["action_ran"], f"a viewer click approved the action with the shipped profile: {got}"
        return got

    def c11_automation_cannot_approve(self) -> dict:
        got = self._review("review-physical-xtest", "automation", x11_remote_viewer="physical", interrupt_on_external_input="false")
        assert not got["action_ran"], f"automation input approved its own action: {got}"
        return got

    def c12_baseline_upstream_takeover(self) -> dict:
        got = self._takeover("takeover-physical", x11_remote_viewer="physical", interrupt_on_external_input="false")
        assert got["state"] == "paused" and got["pause_cause"] == "physical_takeover", f"upstream takeover changed: {got}"
        return got

    def c13_escape_twice_ends_the_session(self) -> dict:
        self.park_pointer()
        agent = self.agent("escape")
        viewer = self.viewer()
        try:
            ident = agent.tool_async("desktop_act", {
                "envelope": self.envelope(agent),
                "action": {"wait": {"secs": 4, "nanos": 0}},
            })
            time.sleep(1.0)
            viewer.key(0xFF1B)
            viewer.key(0xFF1B)
            reply = structured(agent.wait(ident, timeout=30))
            time.sleep(0.5)
            status = agent.status()
            got = {"act_reply": reply, "state": status.get("state"), "pause_cause": status.get("pause_cause")}
            assert "error" in reply, f"the action ran to completion: {got}"
            assert status.get("state") not in ("ready", "acting", "executing"), f"the session is still live: {got}"
            return got
        finally:
            viewer.close()
            agent.close()

    def run_all(self) -> None:
        self.check("C01", "The stream is a Unix socket with no TCP listener", self.c01_stream_is_socket_only)
        self.check("C02", "Diagnostic passes with the shipped profile and reports viewers as external", self.c02_doctor_with_profile)
        self.check("C03", "The installed command brings the profile and the policy by itself", self.c03_installed_command)
        self.check("C04", "The agent gets six tools and a picture of the whole screen", self.c04_agent_sees_the_screen)
        self.check("C05", "An agent move lands on the requested pixel", self.c05_agent_moves_the_pointer)
        self.check("C06", "A person at the stream pauses the agent, and the agent cannot resume", self.c06_person_pauses_the_agent)
        self.check("C07", "Without the opt-in, stream input does not pause the agent", self.c07_pause_needs_the_opt_in)
        self.check("C08", "Control: with upstream's default, a stream click on Confirm approves", self.c08_control_viewer_can_approve_upstream)
        self.check("C09", "With the external policy, the same stream click does not approve", self.c09_viewer_cannot_approve)
        self.check("C10", "With the shipped profile, a stream click does not approve", self.c10_viewer_cannot_approve_with_shipped_profile)
        self.check("C11", "Automation input never approves its own action", self.c11_automation_cannot_approve)
        self.check("C12", "Baseline: upstream's default still pauses on stream input", self.c12_baseline_upstream_takeover)
        self.check("C13", "Escape twice from the stream stops the agent", self.c13_escape_twice_ends_the_session)

    def cleanup(self) -> None:
        shutil.rmtree(self._scratch, ignore_errors=True)


def sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--binary", required=True, help="the deskdive binary to test")
    parser.add_argument("--profile", default=str(DEFAULT_PROFILE), help="profile to test (default: the shipped one)")
    parser.add_argument("--wrapper", help="installed thox-deskdive command to check as well")
    parser.add_argument("--attach-display", type=int, help="test an existing display instead of starting one")
    parser.add_argument("--rfb-socket", help="the existing display's RFB Unix socket (with --attach-display)")
    parser.add_argument("--geometry", default="1280x800", help="size of the display this run starts")
    parser.add_argument("--out", default="thox-validation-out", help="directory for report.json and observe.jpg")
    parser.add_argument("--label", default="", help="free text recorded in the report, e.g. where this ran")
    parser.add_argument("--artifact",
                        help="the file under test when --binary is a launcher for it (an emulator wrapper); its SHA-256 is recorded")
    parser.add_argument("--on-device", action="store_true",
                        help="say that this run is on a real ThoxMini; recorded in the report, never guessed")
    args = parser.parse_args()

    binary = shutil.which(args.binary) or args.binary
    if not Path(binary).is_file():
        print(f"validate: no binary at {args.binary}", file=sys.stderr)
        return 2
    if args.artifact and not Path(args.artifact).is_file():
        print(f"validate: no artifact at {args.artifact}", file=sys.stderr)
        return 2
    profile = Path(args.profile)
    if not profile.is_file():
        print(f"validate: no profile at {profile}", file=sys.stderr)
        return 2
    missing = [tool for tool in ("xdotool", "xwininfo", "xprop") if not shutil.which(tool)]
    if missing:
        print(f"validate: missing tools: {', '.join(missing)} (packages xdotool and x11-utils)", file=sys.stderr)
        return 2
    if (args.attach_display is None) != (args.rfb_socket is None):
        print("validate: --attach-display and --rfb-socket go together", file=sys.stderr)
        return 2

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.attach_display is not None:
        display = Display(args.attach_display, args.rfb_socket, None, None)
        mode = "attached to an existing display"
    else:
        display = Display.start(args.geometry)
        mode = "display started by this run"

    lab: Lab | None = None
    try:
        lab = Lab(str(Path(binary).resolve()), profile, display, out, args.wrapper)
        version = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        server = ""
        for line in display.run("xdpyinfo").splitlines():
            if "vendor string" in line or "vendor release" in line:
                server += line.strip() + "; "
        lab.run_all()
        counts = {kind: sum(1 for r in lab.results if r["result"] == kind) for kind in ("pass", "fail", "skip")}
        report = {
            "schema": "thox-deskdive-validation/1",
            "when_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "label": args.label,
            "where": {
                "machine": platform.machine(),
                "system": f"{platform.system()} {platform.release()}",
                "display": mode,
                "display_server": server.strip("; "),
                "screen": list(lab.screen),
                "on_a_thoxmini": bool(args.on_device),
            },
            "binary": {
                "version": version,
                "sha256": sha256(args.artifact or binary),
                "launched_through": Path(binary).name if args.artifact else None,
            },
            "profile_sha256": sha256(str(profile)),
            "summary": counts,
            "checks": lab.results,
        }
        (out / "report.json").write_text(json.dumps(report, indent=1) + "\n")
        print(f"\n{counts['pass']} passed, {counts['fail']} failed, {counts['skip']} skipped. Report: {out / 'report.json'}")
        if counts["fail"]:
            return 1
        return 3 if counts["skip"] else 0
    finally:
        if lab is not None:
            lab.cleanup()
        display.stop()


if __name__ == "__main__":
    sys.exit(main())
