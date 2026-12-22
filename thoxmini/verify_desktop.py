"""End-to-end loopback test. Use only on a fresh isolated Xvfb display.

This test generates a synthetic window and simulates dialog decisions. It never
approves a real app launch. By default the vision reply is a test fixture.
"""

import argparse
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "app"), str(HERE / "host")]
import desk_guide as ui
import guide_client as client
import guide_host as host


def verify(args):
    if not args.synthetic_display:
        raise SystemExit("Run inside a private Xvfb display and specify --synthetic-display.")
    model = args.model or "fixture:vision"
    gui = tk.Tk()
    gui.withdraw()
    errors = []

    def report(typ, v, t):
        import traceback

        traceback.print_exception(typ, v, t)
        errors.append(typ.__name__)
        if gui.grab_current():
            gui.grab_current().destroy()

    gui.report_callback_exception = report
    bg = tk.Toplevel(gui)
    bg.overrideredirect(True)
    width, height = gui.winfo_screenwidth(), gui.winfo_screenheight()
    bg.geometry(f"{width}x{height}+0+0")
    c = tk.Canvas(bg, width=width, height=height, bg="#2a363b", highlightthickness=0)
    c.pack()
    x, y = width // 2, height // 2
    if args.files:
        # Additional synthetic desktop content outside the crop. No real user's files.
        c.configure(bg="#25272b")
        for left, right, title in ((32, 538, "Recent files"), (742, 1248, "My notes")):
            ui.box(c, left, 55, right, 747, 16, "#383a40", "#53555a")
            c.create_text(
                left + 30, 100, text=title, anchor="w", fill="#f4f4f5", font=("Inter", -24, "bold")
            )
            for i, label in enumerate(
                ("Budget", "Team roster", "Roadmap", "Workshop", "Checklist", "Drafts", "Archive")
            ):
                ry = 198 + i * 72
                c.create_line(left + 20, ry - 33, right - 20, ry - 33, fill="#55575b")
                c.create_text(
                    left + 32 if left == 32 else right - 32,
                    ry,
                    text=label,
                    fill="#e5e7eb",
                    anchor="w" if left == 32 else "e",
                    font=("Inter", -20),
                )
        c.create_rectangle(x - 448, y - 256, x + 448, y + 256, fill="#1d2024", outline="")
    c.create_rectangle(x - 412, y - 238, x + 412, y + 238, fill="#f5f7fa", outline="#f5f7fa")
    c.create_text(
        x - 357,
        y - 176,
        text="Files" if args.files else "Text editor",
        fill="#485566",
        anchor="w",
        font=("DejaVu Sans", -22),
    )
    c.create_line(x - 357, y - 134, x + 357, y - 134, fill="#c0c9d0", width=2)
    c.create_text(
        x - 357,
        y - 67,
        text="File already exists" if args.files else "Save your note?",
        fill="#172128",
        anchor="w",
        font=("DejaVu Sans", -46, "bold"),
    )
    c.create_text(
        x - 357,
        y + 11,
        text="Budget.xlsx is already in this folder." if args.files else "Project notes.txt",
        fill="#405261",
        anchor="w",
        font=("DejaVu Sans", -28),
    )
    primary = x - 210 if args.swap else x + 210
    cancel = x + 210 if args.swap else x - 210
    c.create_rectangle(cancel - 145, y + 96, cancel + 145, y + 184, fill="#dfe5ea", outline="")
    c.create_text(
        cancel,
        y + 140,
        text="Replace" if args.files else "Cancel",
        fill="#20262b",
        font=("DejaVu Sans", -30),
    )
    c.create_rectangle(
        primary - 145,
        y + 96,
        primary + 145,
        y + 184,
        fill="#168538" if args.swap else "#165dde",
        outline="",
    )
    c.create_text(
        primary,
        y + 140,
        text="Keep both" if args.files else "Save",
        fill="white",
        font=("DejaVu Sans", -32, "bold"),
    )
    gui.update()
    with ExitStack() as stack:
        stack.callback(gui.destroy)
        stack.enter_context(patch.object(ui, "HELPER", args.helper.resolve()))
        stack.enter_context(patch.object(host, "PORT", 0))
        stack.enter_context(patch.object(host, "OLLAMA_PORT", args.ollama_port))
        directory = stack.enter_context(tempfile.TemporaryDirectory())
        path = Path(directory) / "pair.json"
        context, cert = host.certificate(host.LOCAL)
        token = secrets.token_hex(32)
        host.write_pair(path, host.LOCAL, model, cert, token)
        server = host.Server(host.LOCAL, model, token, context)
        stack.enter_context(patch.object(client, "_PORT", server.server_address[1]))
        stack.callback(server.server_close)
        t = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        t.start()
        stack.callback(t.join)
        stack.callback(server.shutdown)
        if not args.model:
            stack.enter_context(
                patch.object(
                    host,
                    "ollama",
                    side_effect=lambda endpoint, *args: (
                        {"capabilities": ["vision"]}
                        if endpoint == "/api/show"
                        else {
                            "model": model,
                            "done": True,
                            "message": {"role": "assistant", "content": "Fixture reply."},
                        }
                    ),
                )
            )
        recorded = stack.enter_context(patch.object(host, "guide", wraps=host.guide))
        opens = stack.enter_context(patch.object(ui, "launch", return_value="Simulated."))
        app = ui.Guide(gui)
        gui.deiconify()
        gui.lift()
        gui.update()
        if args.small:
            gui.geometry("790x550+100+80")
            gui.update()

        def settle():
            stop = time.monotonic() + 130
            while app.busy and time.monotonic() < stop:
                gui.update()
                time.sleep(0.02)
            gui.update()
            assert not app.busy and not errors, errors

        def screen(name, modal=False):
            gui.update_idletasks()
            if args.screens:
                args.screens.mkdir(exist_ok=True, parents=True)
                target = args.screens / (name + ".png")
                if modal:
                    clip = f"{gui.winfo_width()}x{gui.winfo_height()}+{gui.winfo_rootx()}+{gui.winfo_rooty()}"
                    subprocess.run(
                        ["import", "-window", "root", "-crop", clip, str(target)], check=True
                    )
                else:
                    subprocess.run(
                        ["import", "-window", str(gui.winfo_id()), str(target)], check=True
                    )

        def review(yes):
            # Exercise the real modal through keyboard input. Default focus must be Cancel.
            def decide():
                modal = gui.grab_current()
                if not isinstance(modal, tk.Toplevel):
                    gui.after(30, decide)
                    return
                row = modal.winfo_children()[-1]
                cancel, approve = row.winfo_children()
                # Bare Xvfb has no window manager to activate a transient.
                target = modal.tk.call("focus", "-lastfor", modal)
                assert str(target) == str(cancel), (target, cancel)
                cancel.focus_force()
                modal.update()
                if modal.title().startswith("Share"):
                    screen("05-review", True)
                if yes:
                    approve.focus_force()
                modal.update()
                modal.focus_get().event_generate("<KeyPress-Return>")

            gui.after(150, decide)

        gui.focus_force()
        app.capture_btn.focus_set()
        gui.update()
        screen("01-capture")
        app.question.insert(
            "1.0",
            "How can I keep the original spreadsheet and the new copy? Name the button and its location."
            if args.files
            else "Which button keeps my note? Give its label, color and position.",
        )
        app.capture_btn.invoke()
        settle()
        assert app.frame and not recorded.called, app.notice["text"]
        assert app.question.get("1.0", "end-1c").strip()
        screen("02-preview")
        old = app.frame["image"]
        ox, oy = app.origin
        w, h = app.photo.width(), app.photo.height()
        for event, xx, yy in [
            ("<ButtonPress-1>", 0.15, 0.18),
            ("<B1-Motion>", 0.85, 0.82),
            ("<ButtonRelease-1>", 0.85, 0.82),
        ]:
            app.view.event_generate(event, x=ox + int(w * xx), y=oy + int(h * yy))
        gui.update()
        assert app.selection and app.send_btn["state"] == "disabled"
        screen("03-select")
        app.crop_btn.invoke()
        settle()
        assert app.frame and app.frame["image"] != old and not app.selection, app.notice["text"]
        with patch.object(ui.filedialog, "askopenfilename", return_value=str(path)):
            app.pair_dialog()
            settle()
        assert app.pair and app.fresh() and not recorded.called, app.notice["text"]
        screen("04-connected")
        review(False)
        app.send_btn.invoke()
        review(False)
        app.open_app("files")
        assert not recorded.called and not opens.called
        with patch.object(
            client, "verify", side_effect=client.GuideError("Check the connection and paired host.")
        ):
            review(True)
            app.send_btn.invoke()
            settle()
        assert (
            not recorded.called
            and app.problem
            and app.frame
            and app.question.get("1.0", "end-1c").strip()
        )
        screen("08-interrupted")
        app.retry_btn.invoke()
        settle()
        assert app.fresh() and not recorded.called
        review(True)
        app.send_btn.invoke()
        gui.update()
        screen("06-waiting")
        settle()
        assert recorded.call_count == 1, app.notice["text"]
        assert recorded.call_args.args[2] == app.frame["image"]
        assert app.notice["text"].startswith("Guidance only"), app.notice["text"]
        assert not opens.called
        reply = app.answer.get("1.0", "end-1c").strip()
        if not args.model:
            assert reply == "Fixture reply."
        else:
            print(
                "Expected",
                ("green Keep both on the left" if args.swap else "blue Keep both on the right")
                if args.files
                else ("green Save on the left" if args.swap else "blue Save on the right"),
            )
            print("Inspect the text for accuracy. A transport pass only proves delivery.")
        print("Passed preview, crop, consent, TLS and reply rendering.", flush=True)
        print(
            "Model",
            model,
            "Image",
            app.frame["width"],
            app.frame["height"],
            "Reply",
            repr(reply),
            flush=True,
        )
        screen("07-answer")
        if args.window_png:
            subprocess.run(
                ["import", "-window", str(gui.winfo_id()), str(args.window_png)], check=True
            )
        review(True)
        app.open_app("editor")
        settle()
        opens.assert_called_once_with("editor", approved=True)
        app.pair_button.invoke()
        gui.update()
        assert not app.pair and not app.frame and not app.photo and not app.original
        assert app.send_btn["state"] == "disabled"
        screen("09-cleared")
        print("Passed simulated launch, disconnect and discard.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--synthetic-display", action="store_true")
    p.add_argument("--screens", type=Path, help="Save synthetic views in this directory")
    p.add_argument(
        "--files", action="store_true", help="Show a synthetic file conflict with adjacent windows"
    )
    p.add_argument("--small", action="store_true")
    p.add_argument("--swap", action="store_true", help="Move Save to the left and turn it green")
    p.add_argument("--helper", required=True, type=Path)
    p.add_argument("--model", help="Use this installed local vision model instead of the fixture")
    p.add_argument("--ollama-port", type=int, default=11434)
    p.add_argument(
        "--window-png", type=Path, help="Optional synthetic test screenshot via ImageMagick"
    )
    verify(p.parse_args())
