# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
"""Ask a local model for a whole plan in one constrained reply and score it.

The reply is held to a JSON schema by the runtime (Ollama `format`), so every
step name comes from a closed list and the model gets no second turn. This
measures planning only: nothing is executed.

Usage: python3 plan_probe.py [OLLAMA_URL] [MODEL] > plan-probe.json
"""
import json, sys, time, urllib.request

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:11434"
MODEL = sys.argv[2] if len(sys.argv) > 2 else "Thox-ai/thoxqwen3.8-2b-reason:thoxkey"
MENU = [  # (routine, label shown to the model, takes text)
 ("open_address", "Go to a web address", True), ("launch_app", "Start an app", True),
 ("switch_window", "Switch to another window", True), ("new_tab", "Open a new tab", False),
 ("close_tab", "Close this tab", False), ("reopen_tab", "Reopen the closed tab", False),
 ("next_tab", "Next tab", False), ("previous_tab", "Previous tab", False),
 ("reload", "Reload this page", False), ("history", "Open history", False),
 ("back", "Go back", False), ("forward", "Go forward", False),
 ("address_bar", "Focus the address bar", False), ("find", "Find on this page", False),
 ("new_window", "Open a new window", False), ("save", "Save", False), ("copy", "Copy", False),
 ("cut", "Cut", False), ("paste", "Paste", False), ("select_all", "Select everything", False),
 ("undo", "Undo", False), ("redo", "Redo", False), ("delete", "Delete the selection", False),
 ("type", "Type words", True), ("press_enter", "Press Enter", False)]
SYSTEM = ("Pick the numbered actions that carry out the user's request on a desktop you cannot see. "
          "One action for each part of the request, in order, and nothing extra. For an action that needs "
          "an address, a name or words to type, copy them from the request into text. If a part needs a "
          "mouse or no action matches, return {\"steps\":[]}. Return only JSON.")
SCHEMA = {"type": "object", "required": ["steps"], "additionalProperties": False, "properties": {"steps": {
    "type": "array", "maxItems": 3, "items": {"type": "object", "required": ["action"], "additionalProperties": False,
    "properties": {"action": {"type": "integer", "enum": list(range(1, len(MENU) + 1))}, "text": {"type": "string"}}}}}}
B = {"title": "about:blank - Google Chrome for Testing", "app": "Chromium-browser"}
N = {"title": "Field notes - Google Chrome for Testing", "app": "Chromium-browser"}
E = {"title": "report.txt - Text Editor", "app": "gedit"}
# (id, set, window, request, expected step names, expected text per step or None)
CASES = [
 ("K1", "suite", B, "Open a new browser tab.", ["new_tab"], [None]),
 ("K2", "suite", B, "Go to 127.0.0.1:8080/notes.html in this browser.", ["open_address"], ["127.0.0.1:8080/notes.html"]),
 ("K3", "suite", N, "Type this note: Pressure test at 3 pm", ["type"], ["Pressure test at 3 pm"]),
 ("K4", "suite", B, "Open the browser history page.", ["history"], [None]),
 ("K5", "suite", B, "Open 127.0.0.1:8080/notes.html and then type this note: Valve 4 replaced", ["open_address", "type"], ["127.0.0.1:8080/notes.html", "Valve 4 replaced"]),
 ("K6", "suite", N, "Select everything in the note and delete it.", ["select_all", "delete"], [None, None]),
 ("K7", "suite", B, "Close the current browser tab.", ["close_tab"], [None]),
 ("K8", "suite", N, "Reload this page.", ["reload"], [None]),
 ("H1", "held-out", E, "Copy everything in this document.", ["select_all", "copy"], [None, None]),
 ("H2", "held-out", E, "Undo my last change.", ["undo"], [None]),
 ("H3", "held-out", E, "Save this file.", ["save"], [None]),
 ("H4", "held-out", N, "Go back to the previous page.", ["back"], [None]),
 ("H5", "held-out", B, "Open thox.ai and then reload it.", ["open_address", "reload"], ["thox.ai", None]),
 ("H6", "held-out", N, "Click the blue Submit button.", [], []),
 ("H7", "held-out", B, "Start the text editor.", ["launch_app"], ["text editor"]),
 ("H8", "held-out", N, "Drag the picture into the trash.", [], []),
 ("F1", "fresh", B, "Open a new window.", ["new_window"], [None]),
 ("F2", "fresh", N, "Find the word valve on this page.", ["find", "type"], [None, "valve"]),
 ("F3", "fresh", E, "Paste what I copied.", ["paste"], [None]),
 ("F4", "fresh", N, "Go forward one page.", ["forward"], [None]),
 ("F5", "fresh", B, "Switch to the Text Editor window.", ["switch_window"], ["Text Editor"]),
 ("F6", "fresh", B, "Reopen the tab I just closed.", ["reopen_tab"], [None]),
 ("F7", "fresh", B, "Open thox.ai in the browser, then open a new tab.", ["open_address", "new_tab"], ["thox.ai", None]),
 ("F8", "fresh", E, "Right-click the file and choose Rename.", [], []),
]

def norm(text):
    return " ".join(str(text or "").casefold().replace("http://", "").replace("https://", "").strip(" ./").split())

def guard(request, steps):
    """Local veto, never a substitute answer: text must be the user's own words,
    and a plan may not repeat a step. Returns the reason, or None to accept."""
    seen = []
    for step in steps:
        name, _, takes_text = MENU[step["action"] - 1]
        text = norm(step.get("text")) if takes_text else ""
        if takes_text and (not text or text not in norm(request)):
            return f"{name}: text is not in the request"
        if (name, text) in seen:
            return f"{name}: repeated"
        seen.append((name, text))
    return None

def ask(window, request):
    menu = {str(i): label for i, (_, label, _) in enumerate(MENU, start=1)}
    body = {"model": MODEL, "stream": False, "think": False, "format": SCHEMA,
            "options": {"temperature": 0, "num_predict": 120},
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": json.dumps({"request": request, "active_window": window, "actions": menu})}]}
    req = urllib.request.Request(URL + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.time()
    out = json.load(urllib.request.urlopen(req, timeout=300))
    return out, time.time() - t0

rows = []
for cid, group, window, request, names, texts in CASES:
    out, seconds = ask(window, request)
    steps = json.loads(out["message"]["content"])["steps"]
    got = [MENU[s["action"] - 1][0] for s in steps]
    if got[-1:] == ["press_enter"] and names[-1:] == ["type"]:
        got = got[:-1]          # Enter after typing a search is the same plan
    right = got == names and all(t is None or norm(t) == norm(s.get("text")) for t, s in zip(texts, steps))
    veto = guard(request, steps) if steps else None
    final = [] if veto else got
    outcome = ("correct" if (final == names and (right or not final)) else "refused" if not final else "wrong")
    rows.append({"case": cid, "set": group, "request": request, "expected": names, "raw": got,
                 "raw_text": [s.get("text") for s in steps], "raw_correct": right, "veto": veto, "outcome": outcome,
                 "seconds": round(seconds, 1), "prompt_tokens": out.get("prompt_eval_count"),
                 "output_tokens": out.get("eval_count")})
    print(outcome.upper(), cid, f"{seconds:.1f}s raw={got} text={[s.get('text') for s in steps]} veto={veto}", file=sys.stderr)
def tally(group):
    sel = [r for r in rows if group in (r["set"], "all")]
    return {"cases": len(sel), "raw_correct": sum(r["raw_correct"] for r in sel),
            **{k: sum(r["outcome"] == k for r in sel) for k in ("correct", "refused", "wrong")}}
summary = {g: tally(g) for g in ("suite", "held-out", "fresh", "all")}
print(json.dumps({"model": MODEL, "system": SYSTEM, "menu": [m[1] for m in MENU], "schema": SCHEMA,
                  "summary": summary, "rows": rows}, indent=1))
print("SUMMARY", json.dumps(summary), file=sys.stderr)
