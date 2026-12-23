# Ecosystem map

Where ThoxOS DeskDive sits among THOX products, what it depends on, and what
depends on it.

```mermaid
flowchart TB
  subgraph upstream["Upstream"]
    U["DeskDive<br/>lymvista/DeskDive"]
  end
  subgraph this["This repository"]
    F["ThoxOS DeskDive<br/>viewer rule + ThoxMini Desk Edition layer"]
  end
  subgraph device["ThoxMini Desk Edition (device image)"]
    P["Device portal<br/>Desktop page, pairing"]
    DS["Desktop stream<br/>virtual display"]
    DM["ThoxOS Desktop Mini<br/>desktop session"]
    E["Model endpoint<br/>OpenAI-compatible, on the device"]
  end
  subgraph agents["Agents"]
    L["Agent on the device<br/>(MCP over stdio)"]
    R["Agent elsewhere<br/>THOX digital humans, MeshStack peers"]
  end
  H["Person in a browser"]

  U -->|"merge upstream/main"| F
  F -->|"binary + profile + thox-deskdive"| DM
  H --> P --> DS --> DM
  L -->|"thox-deskdive mcp"| F
  R -.->|"planned: through the portal"| P
  F -.->|"optional, untested: brain on the device"| E

  subgraph desk["ThoxOS Desk on ThoxMini v100"]
    AT["Ask THOXY<br/>thoxmini/: app + capture program"]
  end
  subgraph ws["A paired workstation"]
    BR["Workstation bridge<br/>thoxmini/host"]
    VM["Local model in Ollama<br/>THOX names ThoxDecide-3B"]
  end
  U -->|"X11 capture code"| AT
  AT -.->|"one approved picture and question<br/>(device link: a device build names it)"| BR --> VM
```

Solid lines exist today. Dotted lines are planned or untested.

## Frame

| | |
|---|---|
| **Parent product** | ThoxMini Desk Edition: a ThoxMini running ThoxOS Desktop Mini, with its desktop shown in a browser |
| **Upstream dependencies** | DeskDive (source), the device image's desktop stream (a TigerVNC virtual display), the desktop session |
| **Downstream consumers** | Agents that speak MCP; later, THOX digital humans and MeshStack peers through the device portal |
| **Data boundary** | Screen pictures go to the connected agent and nowhere else. This software opens no port and starts no service. Where the pictures go next is the agent's doing. |

Ask THOXY is the second product in this repository. Its frame:

| | |
|---|---|
| **Parent product** | ThoxOS Desk on ThoxMini v100 |
| **Upstream dependencies** | DeskDive's X11 capture code; the device's desktop session; a workstation the person pairs with |
| **Downstream consumers** | The person at the desktop. Nothing consumes its output automatically |
| **Data boundary** | One picture and one question, each approved, to the one workstation in the pairing file, over a connection pinned to that file's certificate. No history is kept. This source reaches loopback only |

## Three layers

| Layer | In this repository | Outside it |
|---|---|---|
| AI | Nothing bound. The four non-brain roles use upstream's built-in, model-free defaults. An example for a brain on the device is included, untested. | The agent's own model. THOX models on the device endpoint. |
| Backend | The binary, the viewer rule, the profile, `thox-deskdive`, the installer | The device portal, the desktop stream, the model endpoint |
| Frontend | Upstream's overlay (pill, review card), unchanged | The Desktop page in the device portal |

## What changes where

| If you change | Also check |
|---|---|
| The device's display server or its version | `thox-deskdive doctor` on the device: the viewer row must be `[ok]` |
| The desktop stream's idle stop | Agent sessions that run with nobody watching, and the hold file the wrapper keeps (`THOX_DESKDIVE_HOLD`) |
| How the desktop is shared with a browser | `thox/VALIDATION.md`: a session shared by x11vnc is out of scope |
| The Desk service, the device's USB link or the MeshStack node | The device build's three files for Ask THOXY (`desk_api.py`, `guide_link.py`, `mesh_directory.py`); none is in this repository |
| `src/desktop/x11.rs` when taking upstream updates | `thoxmini/capture.rs` builds (`--features thoxmini`) and its 3 tests pass |
| The device's C library | `thox/build/build-aarch64.sh` with a matching `THOX_GLIBC` |
| Upstream's input classification | `tests/thox_remote_viewer_suite.rs` and acceptance checks C08 to C11 |
