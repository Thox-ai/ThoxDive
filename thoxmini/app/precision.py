# SPDX-License-Identifier: MIT
"""Local TXF controls. No web view, downloaded fonts or animation loop."""

import os
import tkinter as tk
from pathlib import Path
from tkinter import font

BRAND = Path(__file__).resolve().parent / "brand"
if (BRAND / "fonts.conf").is_file():
    os.environ.setdefault("FONTCONFIG_FILE", str(BRAND / "fonts.conf"))

_THEMES = {
    # canvas, surface, elevated, separator, field edge, ink, secondary, primary, on-primary, focus
    "Dark": (
        "09090B",
        "18181B",
        "27272A",
        "333337",
        "71717A",
        "FAFAFA",
        "B0B0B9",
        "05A451",
        "09090B",
        "37C77A",
    ),
    "Light": (
        "FFFFFF",
        "F4F4F5",
        "E4E4E7",
        "D4D4D8",
        "71717A",
        "09090B",
        "52525B",
        "047C3D",
        "FFFFFF",
        "02612F",
    ),
    "Dark contrast": (
        "000000",
        "09090B",
        "18181B",
        "A1A1AA",
        "D4D4D8",
        "FFFFFF",
        "E4E4E7",
        "4ADE80",
        "000000",
        "86EFAC",
    ),
    "Light contrast": (
        "FFFFFF",
        "FAFAFA",
        "F4F4F5",
        "52525B",
        "27272A",
        "000000",
        "27272A",
        "015A2B",
        "FFFFFF",
        "014421",
    ),
}


def scheme():
    system = os.environ.get("GTK_THEME", "").lower()
    if "highcontrast" in system:
        return "Dark contrast" if "inverse" in system or "dark" in system else "Light contrast"
    return "Light" if "light" in system else "Dark"


class Theme:
    def __init__(self, root):
        self.family = next(
            (f for f in ("Inter", "Noto Sans", "DejaVu Sans") if f in font.families(root)),
            "TkDefaultFont",
        )
        self.mono = next(
            (f for f in ("JetBrains Mono", "DejaVu Sans Mono") if f in font.families(root)),
            "Courier",
        )
        self.inks = []
        self.set(scheme())

    def set(self, name):
        self.name = name
        (
            self.bg,
            self.panel,
            self.raised,
            self.line,
            self.edge,
            self.ink,
            self.muted,
            self.action,
            self.on,
            self.focus,
        ) = ("#" + v for v in _THEMES[name])
        self.dark = name.startswith("Dark")
        for w, attrs in self.inks:
            if w.winfo_exists():
                w.configure(**{k: getattr(self, v) for k, v in attrs.items()})

    def tint(self, w, **attrs):
        self.inks.append((w, attrs))
        w.configure(**{k: getattr(self, v) for k, v in attrs.items()})
        return w

    def font(self, sz=13, strong=False, mono=False):
        return (self.mono if mono else self.family, -sz, "bold" if strong else "normal")

    def label(self, parent, text="", *, sz=13, strong=False, mono=False, ink="ink", bg="bg", **kw):
        return self.tint(
            tk.Label(
                parent,
                text=text,
                font=self.font(sz, strong, mono),
                bd=0,
                padx=0,
                pady=0,
                anchor="w",
                **kw,
            ),
            bg=bg,
            fg=ink,
        )


def box(c, x, y, r, b, rad, fill, outline="", width=1):
    rad = max(0, min(rad, (r - x) / 2, (b - y) / 2))
    return c.create_polygon(
        x + rad,
        y,
        r - rad,
        y,
        r,
        y,
        r,
        y + rad,
        r,
        b - rad,
        r,
        b,
        r - rad,
        b,
        x + rad,
        b,
        x,
        b,
        x,
        b - rad,
        x,
        y + rad,
        x,
        y,
        fill=fill,
        outline=outline,
        width=width,
        smooth=True,
        splinesteps=12,
    )


def icon(c, name, x, y, color):
    def line(*p, w=1.55):
        c.create_line(
            *[a + (x if i % 2 == 0 else y) for i, a in enumerate(p)],
            fill=color,
            width=w,
            capstyle="round",
            joinstyle="round",
        )

    if name == "capture":
        for i in (-1, 1):
            for j in (-1, 1):
                line(i * 3, j * 7, i * 7, j * 7, i * 7, j * 3)
        c.create_oval(x - 3, y - 3, x + 3, y + 3, width=1.5, outline=color)
    if name == "arrow":
        line(-6, 0, 6, 0, 1, -5)
        line(6, 0, 1, 5)
    if name == "files":
        line(-8, -5, -2, -5, 0, -3, 8, -3, 8, 6, -8, 6, -8, -5)
        line(-7, -1, 7, -1, w=1)
    if name == "editor":
        line(-6, -8, 2, -8, 6, -4, 6, 8, -6, 8, -6, -8)
        line(-3, 0, 3, 0)
        line(-3, 4, 1, 4)
    if name == "screen":
        box(c, x - 8, y - 6, x + 8, y + 4, 2, "", color, 1.5)
        line(0, 4, 0, 7)
        line(-4, 7, 4, 7)
    if name == "theme":
        c.create_oval(x - 7, y - 7, x + 7, y + 7, width=1.5, outline=color)
        c.create_arc(x - 7, y - 7, x + 7, y + 7, start=90, extent=180, fill=color, outline=color)
    if name == "crop":
        line(-4, -8, -4, 4, 8, 4)
        line(-8, -4, 4, -4, 4, 8)
    if name == "lock":
        box(c, x - 6, y - 1, x + 6, y + 7, 2, "", color, 1.5)
        c.create_arc(
            x - 4, y - 8, x + 4, y + 3, start=0, extent=180, style="arc", width=1.5, outline=color
        )
        line(0, 2, 0, 4)
    if name == "check":
        line(-6, 0, -2, 4, 6, -5, w=2)


class Button(tk.Canvas):
    """Keyboard-activatable control with a visible focus outline and text label."""

    def __init__(
        self,
        parent,
        theme,
        text,
        cmd,
        *,
        size=108,
        height=40,
        style="quiet",
        bg="bg",
        symbol="",
        sz=13,
    ):
        super().__init__(
            parent, width=size, height=height, highlightthickness=0, bd=0, takefocus=True
        )
        self.t = theme
        self.surface = bg
        self.style = style
        self.text = text
        self.symbol = symbol
        self.cmd = cmd
        self.sz = sz
        self.hover = self.pressed = False
        self.bind("<Enter>", lambda e: self.hovered(True))
        self.bind("<Leave>", lambda e: self.hovered(False))
        self.bind("<ButtonPress-1>", self.down)
        self.bind("<ButtonRelease-1>", self.up)
        for key in ("<Return>", "<space>", "<KP_Enter>"):
            self.bind(key, self.invoke)
        for event in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            self.bind(event, self.paint)
        self.paint()

    def hovered(self, value):
        self.hover = value
        self.paint()

    def down(self, event):
        if self["state"] == "normal":
            self.focus_set()
            self.pressed = True
            self.paint()

    def up(self, event):
        pressed, self.pressed = self.pressed, False
        self.paint()
        if pressed and 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self.invoke()

    def invoke(self, event=None):
        if self["state"] == "normal" and self.winfo_viewable():
            self.cmd()
        return "break"

    def update_label(self, text=None, *, enabled=True, style=None, symbol=None):
        if text is not None:
            self.text = text
        if style is not None:
            self.style = style
        if symbol is not None:
            self.symbol = symbol
        self.configure(
            state="normal" if enabled else "disabled",
            takefocus=int(enabled),
            cursor="hand2" if enabled else "",
        )
        self.paint()

    def paint(self, event=None):
        t = self.t
        bg = getattr(t, self.surface)
        self.configure(bg=bg)
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 5 or h < 5:
            return
        off = self["state"] == "disabled"
        active = self.hover and not off
        if off:
            fill, ink, edge = t.raised, t.muted, ""
        elif self.style == "primary":
            fill, ink, edge = (t.focus if active else t.action), t.on, ""
        elif self.style == "flat":
            fill, ink, edge = (t.raised if active else bg), t.ink, ""
        else:
            fill, ink, edge = (t.raised if active else bg), t.ink, t.edge
        focused = self.focus_get() == self and not off
        if focused:
            box(self, 1, 1, w - 1, h - 1, 11, bg, t.focus, 2)
        box(self, 4, 4, w - 4, h - 4, 8, fill, edge)
        f = t.font(self.sz, True)
        x = w // 2
        y = h // 2 + int(self.pressed)
        if self.symbol:
            tw = self.tk.call("font", "measure", f, self.text)
            icon(self, self.symbol, x - (tw // 2 + 5) if self.text else x, y, ink)
            if self.text:
                x += 12
        if self.text:
            self.create_text(x, y, text=self.text, font=f, fill=ink)


class Panel(tk.Canvas):
    def __init__(self, parent, theme, surface="panel", radius=14, edge=None, **kw):
        super().__init__(parent, bd=0, highlightthickness=0, width=1, height=1, **kw)
        self.t, self.surface, self.radius, self.edge = theme, surface, radius, edge
        self.focused = False
        self.bind("<Configure>", self.paint)

    def paint(self, event=None):
        self.delete("plate")
        t = self.t
        self.configure(bg=t.bg)
        w, h = self.winfo_width(), self.winfo_height()
        if min(w, h) < 4:
            return
        border = t.focus if self.focused else getattr(t, self.edge) if self.edge else ""
        item = box(
            self,
            1,
            1,
            w - 1,
            h - 1,
            self.radius,
            getattr(t, self.surface),
            border,
            2 if self.focused else 1,
        )
        self.itemconfigure(item, tags="plate")
        self.tag_lower(item)

    def focus(self, value):
        self.focused = value
        self.paint()


def confirm(parent, t, title, description, accept, question=None, photo=None):
    """Bound review dialog. Default to cancellation, including on timeout."""
    top = tk.Toplevel(parent)
    top.withdraw()
    top.title(title)
    top.transient(parent)
    top.configure(bg=t.bg, highlightbackground=t.edge, highlightcolor=t.edge, highlightthickness=2)
    top.resizable(False, False)
    width = min(524, parent.winfo_width() - 32)
    result = False
    prev = parent.focus_get()

    def finish(yes):
        nonlocal result
        result = yes
        top.destroy()

    tlabel = lambda text, sz, strong, color: tk.Label(
        top,
        text=text,
        justify="left",
        anchor="w",
        fg=color,
        bg=t.bg,
        font=t.font(sz, strong),
        bd=0,
        padx=0,
        pady=0,
        wraplength=width - 48,
    )
    tlabel(title, 22, True, t.ink).pack(fill="x", padx=24, pady=(20, 8))
    tlabel(description, 14, False, t.muted).pack(fill="x", padx=24)
    if photo:
        thumb = photo.subsample(
            max(1, (photo.width() + width - 49) // (width - 48), (photo.height() + 127) // 128)
        )
        tk.Label(top, image=thumb, bg=t.panel, bd=0).pack(fill="x", padx=24, pady=(12, 0))
    if question:
        field = tk.Text(
            top,
            wrap="word",
            height=3,
            width=1,
            bg=t.panel,
            fg=t.ink,
            relief="flat",
            font=t.font(14),
            highlightthickness=1,
            highlightbackground=t.line,
            highlightcolor=t.focus,
            padx=10,
            pady=8,
            takefocus=True,
            exportselection=False,
        )
        field.insert("1.0", question)
        field.configure(state="disabled")
        traverse(field)
        field.pack(fill="x", padx=24, pady=(12, 0))
    buttons = tk.Frame(top, bg=t.bg)
    buttons.pack(fill="x", padx=20, pady=(12, 16))
    cancel = Button(buttons, t, "Cancel", lambda: finish(False), size=110, height=48)
    cancel.pack(side="left")
    Button(buttons, t, accept, lambda: finish(True), size=172, height=48, style="primary").pack(
        side="right"
    )
    top.bind("<Escape>", lambda e: finish(False))
    top.protocol("WM_DELETE_WINDOW", lambda: finish(False))
    top.update_idletasks()
    h = top.winfo_reqheight()
    top.geometry(
        f"{width}x{h}+{max(0, parent.winfo_rootx() + (parent.winfo_width() - width) // 2)}+{max(0, parent.winfo_rooty() + (parent.winfo_height() - h) // 2)}"
    )
    top.deiconify()
    top.wait_visibility()
    top.grab_set()
    cancel.focus_set()
    top.after(60000, lambda: finish(False))
    parent.wait_window(top)
    if prev and prev.winfo_exists():
        prev.focus_set()
    return result


def traverse(widget):
    def move(back):
        (widget.tk_focusPrev() if back else widget.tk_focusNext()).focus_set()
        return "break"

    widget.bind("<Tab>", lambda e: move(False))
    widget.bind("<ISO_Left_Tab>", lambda e: move(True))
    widget.bind("<Shift-Tab>", lambda e: move(True))
