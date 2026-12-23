"""Drive `thoxdive mcp`: focus the comment box, then one typed entry. usage: drive.py LABEL OUT.json [WAIT]"""
import json, os, subprocess, sys, time, threading, queue
DD = os.environ["DD"]; LABEL = sys.argv[1]; OUT = sys.argv[2]; WAIT = float(sys.argv[3]) if len(sys.argv) > 3 else 40
proc = subprocess.Popen([DD, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(f"mcp-{LABEL}.err", "w"), text=True, bufsize=1)
out = queue.Queue()
threading.Thread(target=lambda: [out.put(l) for l in proc.stdout], daemon=True).start()
nid = 0
def call(method, params=None, wait=60):
    global nid
    nid += 1; mine = nid
    msg = {"jsonrpc": "2.0", "id": mine, "method": method}
    if params is not None: msg["params"] = params
    proc.stdin.write(json.dumps(msg) + "\n"); proc.stdin.flush()
    t0 = time.time()
    while True:
        try: line = out.get(timeout=max(0.1, wait - (time.time() - t0)))
        except queue.Empty: return {"timeout": True, "after_s": round(time.time() - t0, 1)}
        v = json.loads(line)
        if v.get("id") == mine:
            v["_seconds"] = round(time.time() - t0, 2); return v
def tool(name, args=None, wait=60): return call("tools/call", {"name": name, "arguments": args or {}}, wait)
def text_of(r):
    try: return " ".join(c.get("text", "") for c in r["result"]["content"] if c.get("type") == "text")
    except Exception: return json.dumps(r)[:600]
def status(): return json.loads(text_of(tool("session_status")))
def settle(limit=40):
    t0 = time.time()
    while time.time() - t0 < limit:
        st = status()
        if st.get("state") == "ready": return st
        time.sleep(1)
    return status()
def act(action, label, wait):
    settle()
    env = json.loads(text_of(tool("desktop_observe", {"max_size": [640, 400]})))["envelope"]
    env["seq"] = status()["next_seq"]; env["command_id"] = f"dq27-{label}"
    t0 = time.time()
    r = tool("desktop_act", {"action": action, "envelope": env}, wait)
    return {"label": label, "wall_secs": round(time.time() - t0, 2), "reply": json.loads(text_of(r)) if "result" in r else r}
res = {"label": LABEL, "init": "result" in call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "dq27", "version": "0"}})}
proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"); proc.stdin.flush()
res["status_start"] = status()
res["click"] = act({"click": {"target": {"point": {"x": 0.5, "y": 0.53}}, "button": "left", "count": 1}}, "click", 60)
res["typed"] = act({"text": "Looks good, thanks"}, "typed", WAIT)
time.sleep(1)
res["status_end"] = json.loads(text_of(call("tools/call", {"name": "session_status", "arguments": {}}, 10)))
subprocess.run(["import", "-display", os.environ["DISPLAY"], "-window", "root", f"shot-{LABEL}.png"], check=False)
res["stop"] = text_of(tool("session_stop", wait=15))[:200]
json.dump(res, open(OUT, "w"), indent=1)
proc.stdin.close(); time.sleep(1); proc.terminate()
print(json.dumps({k: res[k] for k in ("click", "typed", "status_end")})[:1500])
