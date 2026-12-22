#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""ThoxMini Desk Guide. Manual capture, explicit sharing and operator-only launches."""

import json
import math
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

try:
    # Opening Files or the Text editor goes through the device's own Desk client
    # (desk_api.py), which ships with device builds and is not part of this source.
    from desk_api import DeskError, launch

    HAVE_DESK = True
except ImportError:
    HAVE_DESK = False

    class DeskError(Exception):
        """Stands in where this build has no Desk client."""

    def launch(app, *, approved):
        raise DeskError("This build has no Desk app launcher.")

from guide_client import GuideError, NotSent, ask, read_pair, valid_question, verify
from precision import BRAND, Button, Panel, Theme, box, confirm, traverse

BASE = Path(__file__).resolve().parent
HELPER = BASE / "thoxmini-capture"
FRESH = 180


class FrameError(Exception):
    pass


def helper(*args, image=None):
    # There is no temporary image, command-line question or model configuration.
    try:
        result = subprocess.run(
            [str(HELPER), *map(str, args)],
            capture_output=True,
            input=(image or "").encode("ascii"),
            timeout=18,
            check=False,
        )
        if result.returncode:
            raise FrameError("Capture unavailable. Check the local X11 display and its resolution.")
        data = json.loads(result.stdout)
        if (
            set(data) != {"width", "height", "image", "preview"}
            or not 0 < data["width"] <= 1024
            or not 0 < data["height"] <= 640
            or not 0 < len(data["image"]) <= 1048576
            or not 0 < len(data["preview"]) <= 1200000
        ):
            raise ValueError
        return data
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):
        raise FrameError("Check the capture helper, its permissions and the display.") from None


def rectangle(x1, y1, x2, y2, view_w, view_h, frame):
    """Map a preview selection inside the transmitted pixels, rounding inward."""

    def axis(a, b, pixels, extent):
        lo, hi = sorted((max(0, min(a, extent)), max(0, min(b, extent))))
        first, last = math.ceil(lo * pixels / extent), math.floor(hi * pixels / extent)
        if last - first < 16:
            raise FrameError("Select a larger area or choose Cancel crop.")
        return first, last - first

    x, w = axis(x1, x2, frame["width"], view_w)
    y, h = axis(y1, y2, frame["height"], view_h)
    return x, y, w, h


class Guide:
    def __init__(self, root):
        self.root = root
        root.title("Ask THOXY • ThoxMini Desk Edition")
        root.tk.call("tk", "scaling", 1.333333)
        t = self.t = Theme(root)
        t.tint(root, bg="bg")
        self.icon = tk.PhotoImage(file=BRAND / "mark-32.png")
        root.iconphoto(True, self.icon)
        self.frame = self.photo = self.original = self.pair = self.selection = self.start_xy = None
        self.origin = (0, 0)
        self.busy = self.blocked = self.cropped = self.answered = False
        self.check_time = None
        self.problem = False
        self.revision = self.job = 0
        self.pending = None
        self.events = queue.Queue()
        self.actions = []
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = min(1040, sw - 28), min(680, sh - 68)
        root.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 10)}")
        root.minsize(790, 550)
        self.brand = t.label(root)
        self.divider = t.tint(tk.Frame(root), bg="line")
        self.product = t.label(root, "ThoxMini Desk Edition", sz=15, strong=True)
        self.appearance_btn = Button(
            root, t, "Appearance", self.choose_theme, symbol="theme", style="flat"
        )
        self.toprule = t.tint(tk.Frame(root), bg="line")
        self.bottomrule = t.tint(tk.Frame(root), bg="line")
        self.left_title = t.label(root, "Screen preview", sz=18, strong=True)
        self.preview_state = t.label(root, sz=12, ink="muted")
        self.plate = Panel(root, t, radius=16)
        self.view = t.tint(
            tk.Canvas(self.plate, borderwidth=0, highlightthickness=0, takefocus=False), bg="panel"
        )
        self.view.bind("<Configure>", self.draw)
        self.view.bind("<ButtonPress-1>", self.begin)
        self.view.bind("<B1-Motion>", self.drag)
        self.view.bind("<ButtonRelease-1>", self.end)
        for value in ("Left", "Right", "Up", "Down"):
            self.view.bind("<" + value + ">", self.adjust)
        self.view.bind("<FocusIn>", lambda e: self.plate.focus(True))
        self.view.bind("<FocusOut>", lambda e: self.plate.focus(False))
        self.view.bind("<Return>", lambda e: self.crop() if self.selection else self.select())
        self.capture_btn = Button(
            root,
            t,
            "Capture screen",
            self.capture,
            style="primary",
            symbol="capture",
            bg="panel",
            sz=14,
        )
        self.size = t.label(root, "", sz=12, mono=True, ink="muted")
        self.cancel_btn = Button(root, t, "Cancel crop", self.cancel_crop, style="flat")
        self.crop_btn = Button(root, t, "Crop", self.select, symbol="crop")
        self.clear_btn = Button(root, t, "Discard", self.discard, style="flat")
        self.hint = t.label(root, "", sz=13, ink="muted")
        self.right_title = t.label(root, "Ask THOXY", sz=22, strong=True)
        self.subtitle = t.label(root, "AI desktop assistance", sz=12, ink="muted")
        self.q_label = t.label(root, "Your question", sz=13, strong=True)
        self.count = t.label(root, sz=12, mono=True, ink="muted")
        self.field = Panel(root, t, radius=10, edge="edge")
        self.question = t.tint(
            tk.Text(
                self.field,
                width=1,
                height=1,
                undo=False,
                autoseparators=False,
                wrap="word",
                font=t.font(15),
                relief="flat",
                bd=0,
                highlightthickness=0,
                exportselection=False,
                insertontime=0,
            ),
            bg="panel",
            fg="ink",
            insertbackground="ink",
            selectbackground="action",
            selectforeground="on",
        )
        self.question.place(x=12, y=11, relwidth=1, relheight=1, width=-24, height=-22)
        self.placeholder = t.label(
            self.field, "What do you need help with?", sz=14, bg="panel", ink="muted"
        )
        self.placeholder.bind("<Button-1>", lambda e: self.question.focus_set())
        self.question.bind("<<Modified>>", self.edited)
        self.question.bind("<FocusIn>", lambda e: self.edit_focus(True))
        self.question.bind("<FocusOut>", lambda e: self.edit_focus(False))
        traverse(self.question)
        self.question.bind("<Control-Return>", lambda e: (self.send(), "break")[1])
        self.replace_btn = Button(
            root, t, "Change workstation", lambda: self.pair_dialog(replace=True)
        )
        self.destination = Panel(root, t, radius=12)
        self.route = t.label(self.destination, "", sz=13, strong=True, bg="panel")
        self.address = t.label(self.destination, "", sz=12, ink="muted", bg="panel")
        self.pair_button = Button(self.destination, t, "Connect", self.pair_dialog, bg="panel")
        self.retry_btn = Button(root, t, "Recheck", self.recheck)
        self.send_btn = Button(root, t, "Review and send", self.send, symbol="arrow", sz=14)
        self.reply_title = t.label(root, "", sz=15, strong=True)
        self.reply_line = t.tint(tk.Frame(root), bg="line")
        self.reply_area = t.tint(tk.Frame(root), bg="bg")
        self.scroll = tk.Scrollbar(
            self.reply_area,
            orient="vertical",
            width=11,
            highlightthickness=0,
            relief="flat",
            bd=0,
            takefocus=0,
        )
        self.answer = t.tint(
            tk.Text(
                self.reply_area,
                wrap="word",
                width=1,
                height=1,
                bd=0,
                padx=0,
                pady=0,
                relief="flat",
                highlightthickness=1,
                font=t.font(15),
                spacing2=3,
                yscrollcommand=self.scroll_update,
                state="disabled",
                exportselection=False,
                takefocus=0,
            ),
            bg="bg",
            fg="ink",
            highlightbackground="bg",
            highlightcolor="focus",
            selectbackground="action",
            selectforeground="on",
        )
        self.scroll.configure(command=self.answer.yview)
        self.answer.pack(side="left", fill="both", expand=True)
        traverse(self.answer)
        self.receipt = t.label(root, "", sz=12, ink="muted")
        self.notice = t.label(root, sz=13, ink="muted", justify="left")
        self.local = t.label(root, "Open on Mini", sz=12, ink="muted")
        self.files_btn = Button(
            root, t, "Files", lambda: self.open_app("files"), symbol="files", style="flat"
        )
        self.editor_btn = Button(
            root, t, "Text editor", lambda: self.open_app("editor"), symbol="editor", style="flat"
        )
        # Without a Desk client the two launch buttons are never shown.
        self.actions = (
            [self.appearance_btn]
            if not HAVE_DESK
            else [self.files_btn, self.editor_btn, self.appearance_btn]
        )
        self.width, self.height = w, h
        self.appearance(t.name)
        self.status("Nothing captured or shared.")
        self.say("")
        self.refresh()
        root.bind("<Configure>", self.layout)
        root.bind("<Escape>", lambda e: self.cancel_crop() if self.blocked else self.discard())
        root.bind("<Control-Return>", lambda e: self.send())
        root.after(60, self.poll)
        root.after(1000, self.expiry)
        root.after_idle(self.capture_btn.focus_set)

    def appearance(self, name):
        self.t.set(name)
        self.logo = tk.PhotoImage(
            file=BRAND / ("lockup-on-dark.png" if self.t.dark else "lockup-on-light.png")
        )
        self.brand.configure(image=self.logo)
        for p in (self.field, self.plate, self.destination):
            p.paint()
        self.refresh()
        self.draw()

    def choose_theme(self):
        t = self.t
        menu = tk.Menu(
            self.root,
            tearoff=False,
            bg=t.panel,
            fg=t.ink,
            font=t.font(14),
            activebackground=t.action,
            activeforeground=t.on,
            bd=0,
            relief="flat",
        )
        v = tk.StringVar(value=t.name)
        for name in ("Dark", "Light", "Dark contrast", "Light contrast"):
            menu.add_radiobutton(
                label=name, variable=v, value=name, command=lambda n=name: self.appearance(n)
            )
        try:
            menu.tk_popup(
                self.appearance_btn.winfo_rootx() - 20, self.appearance_btn.winfo_rooty() + 44
            )
        finally:
            menu.grab_release()
            menu.destroy()

    def layout(self, event=None):
        if event is not None:
            if event.widget != self.root or (event.width, event.height) == (
                self.width,
                self.height,
            ):
                return
            self.width, self.height = event.width, event.height
        w, h = self.width, self.height
        compact = h < 620 or w < 926
        margin = 16 if compact else 24
        gap = 20 if compact else 28
        rw = min(392, max(308, round(w * 0.33)))
        rx = w - margin - rw
        lw = rx - gap - margin
        top = 52 if compact else 64
        foot = h - (56 if compact else 64)
        title = top + (12 if compact else 20)
        y = title + (42 if compact else 50)

        def at(obj, x, y, width, height):
            obj.place(x=x, y=y, width=width, height=height)

        at(self.brand, margin, (top - 24) // 2, 108, 24)
        at(self.divider, margin + 124, (top - 20) // 2, 1, 20)
        at(self.product, margin + 141, 0, 235, top)
        at(self.appearance_btn, w - margin - 134, (top - 44) // 2, 138, 44)
        at(self.toprule, 0, top, w, 1)
        at(self.left_title, margin, title, 180, 30)
        at(self.preview_state, margin + lw - 178, title, 178, 30)
        self.preview_state.configure(anchor="e")
        ph = foot - y - (60 if compact else 76)
        at(self.plate, margin, y, lw, ph)
        inset = 10
        at(self.view, inset, inset, lw - 2 * inset, ph - 2 * inset)
        if self.frame:
            self.capture_btn.surface = "bg"
            at(self.capture_btn, margin + lw - 100, title - 6, 104, 44)
            at(self.preview_state, margin + lw - 268, title, 156, 30)
            at(self.view, inset, inset, lw - 2 * inset, ph - 20)
            at(self.size, margin, y + ph + 8, 132, 40)
            at(self.clear_btn, margin + lw - 84, y + ph + 6, 88, 44)
            at(self.crop_btn, margin + lw - 200, y + ph + 6, 116, 44)
            if self.blocked:
                at(self.cancel_btn, margin + lw - 306, y + ph + 6, 106, 44)
            else:
                self.cancel_btn.place_forget()
            self.hint.place_forget()
        else:
            self.capture_btn.surface = "panel"
            at(self.capture_btn, margin + lw // 2 - 102, y + ph // 2 + 48, 204, 52)
            for btn in (self.size, self.clear_btn, self.crop_btn, self.cancel_btn):
                btn.place_forget()
            at(self.hint, margin, y + ph + 9, lw, 34)
        at(self.right_title, rx, title - 1, 154, 32)
        self.subtitle.configure(anchor="e")
        at(self.subtitle, rx + 152, title + 2, rw - 152, 28)
        at(self.q_label, rx, y - 2, 156, 20)
        self.count.configure(anchor="e")
        at(self.count, rx + rw - 142, y - 2, 142, 20)
        y += 25
        fh = 82 if compact else 94
        at(self.field, rx, y, rw, fh)
        y += fh + (10 if compact else 16)
        at(self.destination, rx, y, rw, 64)
        at(self.route, 14, 11, rw - 128, 22)
        at(self.address, 14, 33, rw - 128, 20)
        at(self.pair_button, rw - 112, 10, 104, 44)
        if event and self.pair:
            self.root.after_idle(self.refresh)
        y += 64 + (7 if compact else 12)
        retry = bool(self.pair and (self.problem or self.check_time is None) and not self.busy)
        if retry:
            at(self.retry_btn, rx - 4, y, 105, 50)
        else:
            self.retry_btn.place_forget()
        if retry:
            at(self.replace_btn, rx + 106, y, rw - 102, 50)
            self.send_btn.place_forget()
        else:
            self.replace_btn.place_forget()
            at(self.send_btn, rx - 4, y, rw + 8, 50)

        y += 50 + (6 if compact else 20)
        at(self.reply_line, rx, y, rw, 1)
        y += 7 if compact else 18
        at(self.reply_title, rx, y, rw, 22)
        y += 27 if compact else 32
        at(self.reply_area, rx - 1, y, rw + 2, max(26, foot - y - (31 if self.answered else 8)))
        if self.answered:
            at(self.receipt, rx, foot - 30, rw, 22)
            if self.pair:
                self.receipt.configure(
                    text=self.compact_model("Ollama  ·  ", "  ·  " + self.pair.host, self.receipt)
                )
        else:
            self.receipt.place_forget()
        at(self.bottomrule, 0, foot, w, 1)
        extra = 102 if w >= 940 else 0
        self.notice.configure(wraplength=w - margin * 2 - 246 - extra)
        at(self.notice, margin, foot + 2, w - margin * 2 - 240 - extra, h - foot - 4)
        if not HAVE_DESK:
            for hidden in (self.local, self.files_btn, self.editor_btn):
                hidden.place_forget()
            return
        if extra:
            at(self.local, w - margin - 330, foot + 1, 104, h - foot - 2)
        else:
            self.local.place_forget()
        mid = foot + (h - foot - 44) // 2
        at(self.files_btn, w - margin - 228, mid, 94, 44)
        at(self.editor_btn, w - margin - 132, mid, 136, 44)

    def scroll_update(self, first, last):
        if float(first) <= 0 and float(last) >= 1:
            self.scroll.pack_forget()
        elif not self.scroll.winfo_manager():
            self.scroll.pack(side="right", fill="y", before=self.answer)
        self.scroll.set(first, last)

    def say(self, s):
        self.answered = bool(s)
        self.answer.configure(state="normal", takefocus=int(bool(s)))
        self.answer.delete("1.0", "end")
        self.answer.insert("1.0", s)
        self.answer.configure(state="disabled")
        if not s:
            self.receipt.configure(text="")

    def status(self, s):
        self.notice.configure(text=s)

    def edited(self, event):
        if self.question.edit_modified():
            self.question.edit_modified(False)
            self.revision += 1
            if self.answered:
                self.say("")
            self.refresh()

    def edit_focus(self, focused):
        self.field.focus(focused)
        self.refresh()

    def fresh(self):
        return self.check_time is not None and 0 <= time.monotonic() - self.check_time < FRESH

    def expiry(self):
        if self.check_time is not None and not self.fresh() and not self.busy:
            self.check_time = None
            self.status("Connection check expired. Recheck the workstation before sharing.")
            self.refresh()
        self.root.after(1000, self.expiry)

    def draft(self):
        return self.question.get("1.0", "end-1c").strip()

    def allowed(self):
        return bool(
            not self.busy
            and self.pair
            and self.fresh()
            and self.frame
            and not self.blocked
            and not self.start_xy
            and not self.selection
            and self.draft()
            and valid_question(self.draft())
        )

    def compact_model(self, prefix, suffix, widget):
        tag = self.pair.model
        limit = int(widget.place_info().get("width") or 180)
        for count in range(len(tag), 0, -1):
            text = prefix + (tag if count == len(tag) else tag[:count] + "…") + suffix
            if self.root.tk.call("font", "measure", widget["font"], text) < limit:
                return text
        return prefix + "…" + suffix

    def refresh(self):
        t = self.t
        idle = not self.busy
        for b in self.actions:
            b.update_label(enabled=idle)
        self.question.configure(state="normal" if idle else "disabled")
        if not self.question.get("1.0", "end-1c") and not self.field.focused:
            self.placeholder.place(x=12, y=11)
        else:
            self.placeholder.place_forget()
        size = len(self.draft().encode("utf8"))
        self.count.configure(text=f"{size} / 512 bytes" if size else "")
        self.preview_state.configure(
            text=(
                "Crop pending"
                if self.blocked
                else "Selected area"
                if self.cropped
                else "Full screen"
            )
            if self.frame
            else "On this Mini"
        )
        self.hint.configure(text="You can crop private details before sharing.")
        self.clear_btn.update_label(enabled=bool(self.frame and idle))
        self.crop_btn.update_label(
            "Apply crop" if self.blocked else "Crop",
            symbol="" if self.blocked else "crop",
            style="primary" if self.selection else "quiet",
            enabled=bool(self.frame and idle and (self.selection or not self.blocked)),
        )
        self.cancel_btn.update_label(enabled=idle)
        self.capture_btn.surface = "bg" if self.frame else "panel"
        self.capture_btn.update_label(
            "Retake" if self.frame else "Capture screen",
            style="quiet" if self.frame else "primary",
            symbol="" if self.frame else "capture",
            enabled=idle,
        )
        self.view.configure(
            cursor="crosshair" if self.frame else "", takefocus=int(bool(self.frame and idle))
        )
        connected = self.pair is not None
        if connected:
            host = self.pair.host
            route = (
                "MeshStack"
                if getattr(self.pair, "mesh_device_id", None)
                else "Loopback"
                if host == "127.0.0.1"
                else "USB"
            )
            check = (
                "Checking"
                if self.pending == self.checked
                else "Checked"
                if self.fresh()
                else "Unavailable"
                if self.problem
                else "Expired"
            )
            self.route.configure(text=f"{route}  ·  {host}")
            self.address.configure(text=self.compact_model(check + "  ·  ", "", self.address))
        else:
            self.route.configure(text="Workstation")
            self.address.configure(text="No connection")
        self.pair_button.update_label(
            "Disconnect" if connected else "Connect",
            enabled=idle,
            style="primary" if self.frame and not connected and not self.blocked else "quiet",
        )
        self.retry_btn.update_label(
            enabled=idle, style="primary" if self.frame and not self.blocked else "quiet"
        )
        waiting = self.pending == self.reply
        self.send_btn.update_label(
            "Stop waiting" if waiting else "Review and send",
            enabled=waiting or self.allowed(),
            style="quiet" if waiting else "primary",
            symbol="" if waiting else "arrow",
        )
        if self.answered:
            self.reply_title.configure(text="THOXY’s answer")
            self.answer.configure(fg=t.ink)
        else:
            title, detail = (
                "Before you share",
                "Only the image and question you approve go to the paired workstation. You control every action.",
            )
            if waiting:
                title, detail = (
                    "Waiting for THOXY",
                    "Stopping hides any later answer. It cannot recall a sent image.",
                )
            elif self.blocked:
                title, detail = (
                    "Review the crop",
                    "Apply your selection to keep only that area. Cancel crop restores the previous image.",
                )
            elif self.problem:
                title, detail = (
                    "Connection interrupted",
                    "Your draft stays here. Recheck the connection or choose a new workstation.",
                )
            elif self.pending == self.checked:
                title, detail = (
                    "Checking the workstation",
                    "Verifying the paired host and vision model. No image or question is sent by this check.",
                )
            elif size > 512:
                title, detail = (
                    "Shorten your question",
                    f"Remove at least {size - 512} UTF-8 bytes.",
                )
            elif self.draft() and not valid_question(self.draft()):
                title, detail = (
                    "Use plain text",
                    "Remove tabs or control characters from the question.",
                )
            elif self.frame and not self.pair:
                title, detail = (
                    "Connect a workstation",
                    "Choose the private pairing file from the workstation that will answer your question.",
                )
            elif not self.fresh() and self.pair:
                title, detail = (
                    "Recheck the workstation",
                    "The last connection check expired. Your question and image stay on this Mini until you approve.",
                )
            elif self.frame and not self.draft():
                title, detail = (
                    "Ask about this image",
                    "Try “Which button will save my note?” You’ll see the destination before anything is sent.",
                )
            self.reply_title.configure(text=title)
            if self.answer.get("1.0", "end-1c") != detail:
                self.say(detail)
                self.answered = False
                self.answer.configure(takefocus=0)
            self.answer.configure(fg=t.muted)
        self.layout()

    def draw(self, event=None):
        c = self.view
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if min(w, h) < 3:
            return
        x, y = w // 2, h // 2
        t = self.t
        if not self.frame:
            # Layered windows and four framing marks are an affordance for a single capture.
            v = y - 61
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):

                def line(*p):
                    c.create_line(
                        *[x + a * dx if i % 2 == 0 else v + a * dy for i, a in enumerate(p)],
                        fill=t.muted,
                        width=2,
                        joinstyle="round",
                        capstyle="round",
                    )

                line(68, 26, 68, 40, 54, 40)
            box(c, x - 32, v - 34, x + 50, v + 16, 7, t.raised, t.edge)
            box(c, x - 49, v - 21, x + 36, v + 33, 7, t.panel, t.muted, 1.6)
            c.create_line(x - 48, v - 8, x + 36, v - 8, fill=t.edge)
            for dx in (-40, -34, -28):
                c.create_oval(x + dx - 1, v - 15, x + dx + 1, v - 13, fill=t.muted, outline="")
            for length, dy in ((38, 3), (24, 10), (33, 17)):
                c.create_line(
                    x - 37, v + dy, x - 37 + length, v + dy, width=2, fill=t.edge, capstyle="round"
                )
            c.create_polygon(
                x + 18,
                v + 9,
                x + 42,
                v + 21,
                x + 32,
                v + 24,
                x + 28,
                v + 34,
                outline=t.panel,
                width=2,
                fill=t.ink,
            )
            c.create_text(
                x, y + 4, text="Choose what THOXY sees", font=t.font(18, True), fill=t.ink
            )
            c.create_text(
                x, y + 29, text="This window hides for two seconds.", font=t.font(14), fill=t.muted
            )
            return
        if self.start_xy:
            self.start_xy = None
            self.blocked = True
            self.status("Preview resized. Select an area again or cancel the crop.")
        original = self.original
        self.photo = original
        if original.width() > w or original.height() > h:
            # Bound the resampling work to the target dimensions in Tk, without disk files.
            scale = min(w / original.width(), h / original.height())
            n = max(1, int(24 * scale))
            self.photo = tk.PhotoImage()
            # Integer subsampling keeps tiny text at a stable scale. Use a fractional
            # intermediate only on constrained windows where native Tk needs it.
            if n >= 12 and original.width() * original.height() <= 600 * 376:
                from fractions import Fraction

                ratio = Fraction(n, 24).limit_denominator(5)
                if float(ratio) > scale:
                    ratio = Fraction(1, 2)
                if ratio.numerator > 1:
                    self.photo = original.zoom(ratio.numerator).subsample(ratio.denominator)
                else:
                    self.photo = original.subsample(ratio.denominator)
            else:
                self.photo = original.subsample(math.ceil(1 / scale))
        self.origin = (x - self.photo.width() // 2, y - self.photo.height() // 2)
        c.create_image(*self.origin, image=self.photo, anchor="nw")
        self.overlay()

    def overlay(self):
        c = self.view
        c.delete("selection")
        if not self.selection:
            return
        x, y, w, h = self.selection
        ox, oy = self.origin
        px, py = (
            self.photo.width() / self.frame["width"],
            self.photo.height() / self.frame["height"],
        )
        l, r = ox + x * px, ox + (x + w) * px
        u, b = oy + y * py, oy + (y + h) * py
        for rect in (
            (ox, oy, ox + self.photo.width(), u),
            (ox, b, ox + self.photo.width(), oy + self.photo.height()),
            (ox, u, l, b),
            (r, u, ox + self.photo.width(), b),
        ):
            c.create_rectangle(*rect, fill="black", outline="", stipple="gray50", tags="selection")
        c.create_rectangle(l, u, r, b, outline="black", width=4, tags="selection")
        c.create_rectangle(l, u, r, b, outline=self.t.focus, width=2, tags="selection")

    def begin(self, e):
        if self.busy or not self.frame:
            return
        self.view.focus_set()
        self.view.delete("selection")
        self.start_xy = (e.x, e.y)
        self.selection = None
        self.blocked = True
        self.revision += 1
        self.say("")
        self.refresh()

    def drag(self, e):
        if not self.start_xy:
            return
        self.view.delete("selection")
        self.view.create_rectangle(
            *self.start_xy, e.x, e.y, outline=self.t.focus, width=2, tags="selection"
        )

    def end(self, e):
        if not self.start_xy:
            return
        x, y = self.start_xy
        self.start_xy = None
        ox, oy = self.origin
        try:
            self.selection = rectangle(
                x - ox,
                y - oy,
                e.x - ox,
                e.y - oy,
                self.photo.width(),
                self.photo.height(),
                self.frame,
            )
            self.status("Apply crop to keep only the outlined area.")
        except FrameError as err:
            self.status(str(err))
        self.overlay()
        self.refresh()

    def select(self):
        if self.blocked:
            return self.crop()
        if self.busy or not self.frame:
            return
        w, h = self.frame["width"], self.frame["height"]
        self.blocked = True
        self.revision += 1
        self.say("")
        self.selection = (w // 6, h // 6, w - 2 * (w // 6), h - 2 * (h // 6))
        self.view.focus_set()
        self.overlay()
        self.refresh()
        self.status("Arrows move the area. Shift + arrows resize it. Enter applies the crop.")

    def adjust(self, e):
        if self.busy or not self.selection:
            return
        x, y, w, h = self.selection
        dx = {"Left": -4, "Right": 4}.get(e.keysym, 0)
        dy = {"Up": -4, "Down": 4}.get(e.keysym, 0)
        W, H = self.frame["width"], self.frame["height"]
        if e.state & 1:
            w, h = min(max(16, w + dx), W - x), min(max(16, h + dy), H - y)
        else:
            x, y = min(max(0, x + dx), W - w), min(max(0, y + dy), H - h)
        self.selection = (x, y, w, h)
        self.overlay()
        self.status(f"Selection    {w} × {h} px     Enter applies the crop. Escape cancels.")
        return "break"

    def cancel_crop(self):
        if self.busy:
            return
        self.blocked = False
        self.start_xy = self.selection = None
        self.revision += 1
        self.view.delete("selection")
        self.status("Previous image restored. Review it before sharing.")
        self.refresh()

    def run(self, work, done):
        if self.busy:
            return
        self.job += 1
        job = self.job
        self.pending = done
        self.busy = True
        self.refresh()

        def worker():
            try:
                result, err = work(), None
            except (DeskError, GuideError, FrameError) as exc:
                result, err = None, (str(exc), isinstance(exc, NotSent))
            except Exception:
                result, err = None, ("Check the desktop and workstation setup.", False)
            self.events.put((job, done, result, err))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            job, done, value, err = self.events.get_nowait()
            if job != self.job:
                return
            self.busy = False
            self.pending = None
            if self.root.state() == "withdrawn":
                self.root.deiconify()
                self.root.lift()
            if err:
                why, not_sent = err
                if done in (self.checked, self.reply):
                    self.check_time = None
                    self.problem = True
                    self.say("")
                    why = (
                        "No image sent. "
                        if not_sent or done == self.checked
                        else "Delivery unconfirmed. "
                    ) + why
                self.status(why)
            else:
                done(value)
            self.refresh()
        except queue.Empty:
            pass
        finally:
            self.root.after(60, self.poll)

    def show(self, frame):
        try:
            photo = tk.PhotoImage(data=frame["preview"], format="png")
        except tk.TclError:
            self.status("Preview unavailable. Retake the screen.")
            return
        self.cropped = self.frame is not None and self.blocked
        self.selection = self.start_xy = None
        self.blocked = False
        self.original = photo
        self.frame = frame
        self.revision += 1
        self.say("")
        self.size.configure(text=f"{frame['width']} × {frame['height']} px")
        self.refresh()
        self.draw()
        self.status(
            "Only the cropped area remains. Review it before sharing."
            if self.cropped
            else "Drag over the image to crop private details."
        )
        self.view.focus_set()

    def clear_frame(self):
        self.frame = self.original = self.photo = self.start_xy = self.selection = None
        self.cropped = self.blocked = False
        self.revision += 1
        self.say("")
        self.draw()

    def discard(self):
        if self.busy:
            return
        self.clear_frame()
        self.question.delete("1.0", "end")
        self.refresh()
        self.status("Preview, question and answer cleared.")
        self.capture_btn.focus_set()

    def capture(self):
        if self.busy:
            return
        self.clear_frame()
        self.busy = True
        self.refresh()
        self.root.withdraw()

        def start():
            self.busy = False
            self.run(lambda: helper("capture"), self.show)

        self.root.after(2000, start)

    def crop(self):
        if self.busy or not self.selection or not self.frame:
            return
        dims, frame = self.selection, self.frame["image"]
        self.status("Cropping on this Mini…")
        self.run(lambda: helper("crop", *dims, image=frame), self.show)

    def pair_dialog(self, replace=False):
        if self.busy:
            return
        if self.pair and not replace:
            self.pair = self.check_time = None
            self.problem = False
            self.discard()
            self.status("Disconnected and cleared. Remove the pairing file when finished.")
            return
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Choose a private pairing file",
            filetypes=[("Pairing file", "*.json")],
        )
        if not path:
            return
        try:
            self.pair = read_pair(path)
        except GuideError as exc:
            self.status(str(exc))
            return
        self.revision += 1
        self.say("")
        self.recheck()

    def recheck(self):
        if self.busy or not self.pair:
            return
        self.problem = False
        self.check_time = None
        pair = self.pair
        self.status("Checking the connection without sharing an image.")
        self.run(lambda: verify(pair), self.checked)

    def checked(self, model):
        if not self.pair or model != self.pair.model:
            self.problem = True
            self.status("Model changed. Disconnect and choose a current pairing file.")
            return
        self.check_time = time.monotonic()
        self.problem = False
        self.status("Workstation and vision capability checked. No image sent by this check.")

    def snapshot(self):
        return (
            self.revision,
            self.pair,
            self.draft(),
            self.frame["image"],
            self.frame["preview"],
            self.frame["width"],
            self.frame["height"],
            self.check_time,
        )

    def send(self):
        if self.pending == self.reply:
            self.job += 1
            self.pending = None
            self.busy = False
            self.problem = True
            self.check_time = None
            self.status("Stopped waiting. An approved request may still reach the workstation.")
            self.refresh()
            return
        if self.busy or self.start_xy or self.selection or self.blocked or not self.allowed():
            return
        snapshot = self.snapshot()
        _, pair, q, image, _, width, height, _ = snapshot
        link = (
            "MeshStack check over USB"
            if getattr(pair, "mesh_device_id", None)
            else "Loopback"
            if pair.host == "127.0.0.1"
            else "USB"
        )
        started = time.monotonic()
        details = f"{width} × {height} px  ·  {link}  ·  {pair.host}\nOllama  ·  {pair.model}\n\nThe workstation receives the image and question below. Review every visible detail."
        self.send_btn.update_label(enabled=False)
        try:
            approved = confirm(
                self.root, self.t, "Share this image?", details, "Send once", q, self.original
            )
        finally:
            self.refresh()
        if not approved:
            self.status("Review closed. No image sent.")
            return
        if not self.allowed() or self.snapshot() != snapshot or time.monotonic() - started >= 60:
            self.status("Review changed or expired. Check the details again. Nothing sent.")
            self.refresh()
            return
        self.say("")
        self.status("One request approved. Checking the destination and waiting for a reply.")
        self.run(lambda: ask(pair, q, image), self.reply)

    def reply(self, advice):
        self.say(advice)

        self.status("Guidance only. Check the suggestion before acting.")

    def open_app(self, app):
        if self.busy or app not in ("files", "editor"):
            return
        name = "Files" if app == "files" else "Text editor"
        if confirm(
            self.root,
            self.t,
            "Open " + name + "?",
            "ThoxOS Desk will open this app on the shared desktop. No screen or question is sent.",
            "Open " + name,
        ):
            self.status("Requesting " + name + "…")
            self.run(lambda: launch(app, approved=True), self.status)


if __name__ == "__main__":
    if os.geteuid() == 0:
        sys.exit("Run as the signed-in desktop user.")
    try:
        window = tk.Tk(className="ThoxMiniDeskGuide")
    except tk.TclError:
        sys.exit("Start Ask THOXY from your local ThoxOS Desk X11 session.")
    Guide(window)
    window.mainloop()
