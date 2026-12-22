# Decision log

Decisions made while building this fork, with the reason and what would change
them. Newest last. An entry marked **assumption** was made without the owner's
word and is the owner's to overrule.

| # | Date | Decision | Why | Status |
|---|---|---|---|---|
| 1 | 2026-12-22 | Public fork of `lymvista/DeskDive` at `Thox-ai/ThoxOSDeskDive` | Owner's choice ("Public"), repository created by the owner | Owner decision |
| 2 | 2026-12-22 | Keep the upstream tree intact and add the THOX layer beside it (`thox/`, `.github/README.md`, new docs) instead of renaming or deleting upstream files | A fork that deletes or rewrites upstream files conflicts on every sync. Seven upstream files are touched, 170 lines added. | **Assumption** |
| 3 | 2026-12-22 | THOX additions are licensed MIT OR Apache-2.0, the same as upstream | One license for the whole tree, and the viewer rule can be offered upstream. Code already published under these terms stays under them. | **Assumption** |
| 4 | 2026-12-22 | Copyright lines read "Thox.ai LLC" | The legal entity name is used in copyright lines; brand copy uses THOX.ai | Follows the 2026-12-03 ruling |
| 5 | 2026-12-22 | On ThoxMini Desk Edition a stream viewer is external input: it can pause the agent, it cannot approve | Every person reaches this desktop through the stream, and software on the device can reach the stream connection too. The device cannot tell them apart, so neither may approve. | **Assumption** |
| 6 | 2026-12-22 | The profile binds no model | The agent connects over MCP and brings its own reasoning. Which model serves on the board is not settled in the records, and a brain on the device needs a model that reads images. | **Assumption** |
| 7 | 2026-12-22 | No service, no listener, no autostart | The device image's rule is one front door. An agent that is not on the device must come through that door, which is device image work. | Follows the device image's contract |
| 8 | 2026-12-22 | Build the device binary against glibc 2.35 with cargo-zigbuild | The device image is Ubuntu 22.04. Upstream's prebuilt ARM64 archive needs 2.39 and cannot start there. | Measured |
| 9 | 2026-12-22 | No release until the first run on a ThoxMini | A release is for a shipped version. Nothing has run on a board. | Follows the repository standard |
| 10 | 2026-12-22 | The overlay keeps upstream's look for now | Its accent colour also marks Stop and attention. Swapping it for THOX green would paint a stop control green. A proper skin is design work. | **Assumption** |
| 11 | 2026-12-22 | Hosted CI stays off; `thox/check.sh` is the gate | THOX repositories do not use hosted CI | Follows the standing rule |
| 12 | 2026-12-22 | Park upstream's workflow files in `.github/upstream-workflows`. Amends decision 2 for these five files only. | Hosted CI is off by rule. The fork had five upstream workflows registered and none had run. Enabling Actions by accident would have built a public Pages site, cut releases and closed issues under the THOX name. A moved file cannot run. `thox/check.sh` fails if `.github/workflows` holds a file. | Follows the standing rule |
| 13 | 2026-12-22 | Agent control is offered only for a desktop streamed through TigerVNC. A session shared by x11vnc is out of scope. | Measured: on a shared session a person at the stream cannot pause or stop the agent (acceptance checks C06 and C13 fail). See `thox/VALIDATION.md`. | Measured |
| 14 | 2026-12-22 | The wrapper tells the device an agent session is live by touching a file, and only when `THOX_DESKDIVE_HOLD` names one | No new daemon, socket or listener. The device decides what a fresh file means and for how long; without the setting nothing changes. | Design choice |
| 15 | 2026-12-22 | Publish Ask THOXY in this repository as a second layer, `thoxmini/` | Owner's decision of 2026-12-22, after a review that re-ran its checks. One repository for both uses of upstream's code | Owner decision |
| 16 | 2026-12-22 | Import it scrubbed, not merged: its two original commits are not in this history | Those commits carry links into private repositories, device image details and a patch to other source. A later commit cannot take them back out of a public history. `thoxmini/IMPORT.md` accounts for every file by blob id | Follows the standing rule on public artifacts |
| 17 | 2026-12-22 | Device image details become files a device build adds: the link (`guide_link.py`), the Desk client (`desk_api.py`), the MeshStack check (`mesh_directory.py`) | The source builds, tests and runs without them and fails closed. No flag switches a safeguard off. With the files put back, the branch's 50 original tests pass unchanged | Measured |
| 18 | 2026-12-22 | No picture is published that shows a third-party model as Ask THOXY's engine. The text records of those trials are | The model for this feature is not chosen. Owner's go-ahead on the recommendation of 2026-12-22 | Owner decision |
| 19 | 2026-12-22 | Each layer is for the device it was built for: agent control for a desktop streamed through TigerVNC, Ask THOXY for ThoxOS Desk on ThoxMini v100 | On the second, a person at the stream cannot stop an agent (decision 13), and the device is small. Owner's go-ahead on the recommendation of 2026-12-22 | Owner decision |
