# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
"""Run the keyboard task set with a real model and score each run from the
browser's own state (tab list and the note field), never from the agent's claim.

Usage: python3 suite.py TAG REPS [TASK ...]      after  bash setup.sh
Writes $LIVE_DIR/results-TAG.json. Needs: pip install websocket-client
"""
import json, os, shutil, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE_DIR = os.environ.get("LIVE_DIR") or os.path.join(os.environ.get("TMPDIR", "/tmp"), "thoxosdive-live")
PAGE_PORT = os.environ.get("PAGE_PORT", "8080")
DEBUG_PORT = os.environ.get("DEBUG_PORT", "9222")
TAP_LOG = os.path.join(LIVE_DIR, "tap.jsonl")
NOTES = f"http://127.0.0.1:{PAGE_PORT}/notes.html"
TASKS = {
    "K1": ("about:blank", "Open a new browser tab."),
    "K2": ("about:blank", f"Go to 127.0.0.1:{PAGE_PORT}/notes.html in this browser."),
    "K3": (NOTES, "Type this note: Pressure test at 3 pm"),
    "K4": ("about:blank", "Open the browser history page."),
    "K5": ("about:blank", f"Open 127.0.0.1:{PAGE_PORT}/notes.html and then type this note: Valve 4 replaced"),
    # Held out: none of these jobs is named in the instructions the model reads.
    "K6": (NOTES + "#seed=Old%20reading%2014.2", "Select everything in the note and delete it."),
    "K7": ("about:blank", "Close the current browser tab."),
    "K8": (NOTES, "Reload this page."),
}
SECOND_TAB = {"K7": NOTES}   # tasks that start with a second tab open

def tabs():
    try:
        return [t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{DEBUG_PORT}/json", timeout=5)) if t.get("type") == "page"]
    except Exception:
        return None

def on_notes(url):
    return "/notes.html" in url

def notes_eval(expression):
    import websocket
    for t in tabs() or []:
        if on_notes(t["url"]):
            ws = websocket.create_connection(t["webSocketDebuggerUrl"], timeout=5)
            ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": expression}}))
            out = json.loads(ws.recv()); ws.close()
            return out["result"]["result"].get("value")
    return None

def note_value():
    return notes_eval("document.getElementById('note').value")

def open_tab(url):
    request = urllib.request.Request(f"http://127.0.0.1:{DEBUG_PORT}/json/new?{url}", method="PUT")
    urllib.request.urlopen(request, timeout=5).read()
    time.sleep(2)

def check(task):
    t = tabs()
    if t is None: return False, "browser gone"
    urls = [x["url"] for x in t]
    if task == "K1": return len(t) == 2, f"{len(t)} tabs"
    if task == "K2": return any(on_notes(u) for u in urls), f"urls {urls}"
    if task == "K3": v = note_value(); return v == "Pressure test at 3 pm", f"note {v!r}"
    if task == "K4": return any(u.startswith("chrome://history") for u in urls), f"urls {urls}"
    if task == "K5": v = note_value(); return v == "Valve 4 replaced", f"note {v!r} urls {urls}"
    if task == "K6": v = note_value(); return v == "", f"note {v!r}"
    if task == "K7": return len(t) == 1, f"{len(t)} tabs"
    if task == "K8": v = notes_eval("sessionStorage.getItem('loads')"); return v == "2", f"loads {v!r}"

def audit(trace, turns):
    """Count provider and control events independently from browser success."""
    events = [item[6:] for line in trace.splitlines() if line.startswith("[dev] ")
              for item in line.split() if item.startswith("event=")]
    last = max((i for i, event in enumerate(events) if event == "tool_result"), default=None)
    return {
        "http_requests": events.count("http_request"),
        "tool_results_received": events.count("tool_result"),
        "requests_after_last_result": None if last is None else events[last + 1:].count("http_request"),
        "finished": "finished" in events,
        "requests_with_images": sum(any(m.get("images") for m in t["request"]["messages"]) for t in turns),
    }

tag, reps = sys.argv[1], int(sys.argv[2])
wanted = sys.argv[3:] or list(TASKS)
results = []
for task in wanted:
    start, prompt = TASKS[task]
    for rep in range(1, reps + 1):
        rid = f"{tag}-{task}-{rep}"
        shutil.rmtree(os.path.join(LIVE_DIR, "runs", rid), ignore_errors=True)
        subprocess.run([os.path.join(HERE, "fresh_browser.sh"), start], check=False)
        if task in SECOND_TAB:
            open_tab(SECOND_TAB[task])
        offset = sum(1 for _ in open(TAP_LOG)) if os.path.exists(TAP_LOG) else 0
        t0 = time.time()
        subprocess.run([os.path.join(HERE, "run_task.sh"), rid, prompt], check=False)
        wall = time.time() - t0
        ok, detail = check(task)
        turns = [json.loads(l) for l in open(TAP_LOG)][offset:]
        calls = []
        for turn in turns:
            for c in turn["reply"]["tool_calls"]:
                a = {k: v for k, v in c["arguments"].items() if k not in ("finish_on_success", "expected_effect")}
                calls.append(c["name"] + json.dumps(a, separators=(",", ":")))
            if not turn["reply"]["tool_calls"]:
                calls.append("SAY:" + turn["reply"]["content"][:70].replace("\n", " "))
        tool_results = [m["content"][:90] for m in (turns[-1]["request"]["messages"] if turns else []) if m["role"] == "tool"]
        row = {"run": rid, "task": task, "prompt": prompt, "pass": ok, "detail": detail, "wall_s": round(wall, 1),
               "turns": len(turns), "model_s": round(sum(t["seconds"] for t in turns), 1),
               "prompt_tokens_first": turns[0]["prompt_tokens"] if turns else None, "calls": calls,
               "tool_results": tool_results, "exit": open(os.path.join(LIVE_DIR, "runs", rid, "exit")).read().strip()}
        with open(os.path.join(LIVE_DIR, "runs", rid, "stderr.txt")) as trace:
            row["audit"] = audit(trace.read(), turns)
        results.append(row)
        json.dump(results, open(os.path.join(LIVE_DIR, f"results-{tag}.json"), "w"), indent=1)
        print(("PASS" if ok else "FAIL"), rid, f"{row['turns']} turns {row['wall_s']}s", detail[:90])
        for c in calls: print("      ", c[:150])
passed = sum(r["pass"] for r in results)
print(f"TOTAL {passed}/{len(results)} passed")
