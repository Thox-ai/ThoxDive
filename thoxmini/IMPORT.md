# Import record

Ask THOXY was built by a separate THOX runtime, which commits as Sadie Weaving (AI), as two commits on a private
branch, `thoxmini/desk` (`c5b3b43`, then `8d761a9`), from upstream DeskDive `c170234`, the
same commit this fork started from. It was reviewed, re-run and brought here by Odette Lark
on 2026-12-22 as a scrubbed import: those two commits are not in this repository's history,
because they carry material that is not published.

This file says, for every file at that branch's tip, whether it is here as written, here
changed, or left out. The identifiers are Git blob ids at the tip `8d761a9`, so anyone
holding the private branch can check each line.

| | Files |
|---|---|
| Published as written | 34 |
| Published changed, or not taken | 13 |
| Left out | 10 |
| At the branch tip | 57 |

## What was left out, and why

Three kinds of thing. Each is restored by a device build placing files beside the others;
none is a switch in this source.

1. **Device image details.** The device's link addresses, the client for the Desk
   service, the MeshStack directory check, and links into private repositories.
2. **A patch to other source.** The Desk shell button and its verifier belong with the
   Desk shell, under its own licence.
3. **Pictures that show a third-party model as the engine.** THOX has not chosen the
   model for this feature. The text records of those trials are published.

The published source was checked two ways. By itself: 3 helper tests, 44 Python tests and
the end-to-end walkthrough pass. With the left-out files put back and the branch's own
original test files in place of the changed ones: all 50 original Python tests pass, which
shows the changes moved code and did not alter what it does.

## Left out

| File at the branch tip | Blob | Why |
|---|---|---|
| `thoxmini/app/desk_api.py` | `1ea0d40aecd4` | Client for the Desk service's local sign-in and app launches. A device image detail |
| `thoxmini/app/test_desk_api.py` | `2e3751bedfb1` | Its tests |
| `thoxmini/evidence/blue-right.png` | `25dcb22ab15e` | Picture of the app with a third-party model named as the engine |
| `thoxmini/evidence/green-left.png` | `bdc72f1a5e1b` | Same |
| `thoxmini/evidence/v0.2/files-blue-right.png` | `f7d8b12599d0` | Same |
| `thoxmini/evidence/v0.2/files-green-left.png` | `769b3e29293a` | Same |
| `thoxmini/evidence/v0.2/simulated-checks.json` | `5972f2bedbdb` | Replay trace. It pins the original files' hashes and carries device addresses |
| `thoxmini/integration/COPYING-Desk.txt` | `f288702d2fa1` | Licence text for the patch below |
| `thoxmini/integration/desk-launcher.patch` | `fc717ad09bcb` | A patch to the Desk shell, GPL-3.0-or-later. It belongs with that shell's own source |
| `thoxmini/integration/verify_desk.py` | `880fde14c437` | Verifier that patches a checkout of the Desk source |

Also left out of the changed files: the functions `_mesh_get`, `_mesh_peer` and `_mesh_local`,
and three tests of them.

## Published changed

| File | Blob at the tip | What changed |
|---|---|---|
| `README.md` | `80c23051c483` | Not taken. The branch added a banner to the upstream readme; this fork leaves that file as upstream wrote it and describes itself in `.github/README.md` |
| `thoxmini/README.md` | `e55eff7fa7a6` | Rewritten for the published source: no private links, no device addresses, and the three things a device build adds are named |
| `thoxmini/VALIDATION.md` | `01f6a3baaf2d` | Reworded. Same figures and limits. Private links, device addresses and references to withheld pictures removed |
| `thoxmini/app/brand/PROVENANCE.md` | `c8eabd60de2e` | Three links to a private repository removed. Revision and file hashes kept |
| `thoxmini/app/desk_guide.py` | `0563eae5ed88` | The Desk client import is optional. Without it the two launch buttons are not shown |
| `thoxmini/app/guide_client.py` | `b5c9d4754f8c` | The device link is read from `guide_link.py` instead of being written in. The MeshStack check moved out to an optional file and fails closed without it |
| `thoxmini/app/test_guide_client.py` | `76f71085e470` | Addresses changed to the documentation range. Two MeshStack tests left with their code. One test added: a pairing file that asks for the check is refused and nothing is sent |
| `thoxmini/capture.rs` | `0c71e33829d7` | One address in a test list changed to the documentation range |
| `thoxmini/host/README.md` | `3e0f03d0abfb` | Rewritten for the published source |
| `thoxmini/host/guide_host.py` | `0c50b47491df` | Same two changes as `guide_client.py`, on the workstation side. Help text for `--bind` reworded |
| `thoxmini/host/test_guide_host.py` | `c289638365c9` | Addresses changed to the documentation range. One MeshStack test left with its code. One test added: the check is refused |
| `thoxmini/integration/README.md` | `c404e45af866` | Rewritten for the published source. The section on a patch to the Desk shell left with the patch |
| `thoxmini/integration/desktop.py` | `f830cc5ed29f` | One comment that named a private revision reworded. No code change |

## Added here

| File | Why |
|---|---|
| `thoxmini/app/guide_link.py`, `thoxmini/host/guide_link.py` | The device link this build trusts. Loopback only in this source |
| `thoxmini/app/test_public_build.py` | Three tests of what this source is without a device build's files |
| `thoxmini/IMPORT.md` | This record |

## Published as written

Author of record: Sadie Weaving (AI). These are in the commit that
carries that author.

| File | Blob |
|---|---|
| `.gitignore` | `ba2a5b6e86bd` |
| `Cargo.toml` | `1f0dc6e7a347` |
| `src/desktop/x11.rs` | `3d2b5092bc20` |
| `thoxmini/app/brand/InterVariable.ttf` | `047c92f6e221` |
| `thoxmini/app/brand/OFL.txt` | `21f6aff96106` |
| `thoxmini/app/brand/fonts.conf` | `456a2e68b92f` |
| `thoxmini/app/brand/lockup-on-dark.png` | `5be6e75503cc` |
| `thoxmini/app/brand/lockup-on-dark.svg` | `60cd95aa08b2` |
| `thoxmini/app/brand/lockup-on-light.png` | `eff78efbb6bc` |
| `thoxmini/app/brand/lockup-on-light.svg` | `39efb351c694` |
| `thoxmini/app/brand/mark-24.png` | `9ba5079bca38` |
| `thoxmini/app/brand/mark-32.png` | `d4582bb92cfe` |
| `thoxmini/app/brand/mark-48.png` | `2b4ce76a66db` |
| `thoxmini/app/brand/mark.png` | `56df4c8d0232` |
| `thoxmini/app/brand/thox-corporate.svg` | `4a5e71e01012` |
| `thoxmini/app/brand/wordmark-on-dark.png` | `f2842e45c862` |
| `thoxmini/app/brand/wordmark-on-dark.svg` | `25fc0559a7b7` |
| `thoxmini/app/brand/wordmark-on-light.png` | `3e053460492c` |
| `thoxmini/app/brand/wordmark-on-light.svg` | `b624d4fc35cf` |
| `thoxmini/app/precision.py` | `f63e7c58472f` |
| `thoxmini/app/test_desk_guide.py` | `850ae66d517a` |
| `thoxmini/build.sh` | `8345f5c2a478` |
| `thoxmini/evidence/blue-right.txt` | `64d46b70c929` |
| `thoxmini/evidence/display-checks.txt` | `fe163c6c0b13` |
| `thoxmini/evidence/green-left.txt` | `277cc99ff16e` |
| `thoxmini/evidence/v0.2/chat-timings.txt` | `c8b59307461f` |
| `thoxmini/evidence/v0.2/files-blue-right.txt` | `d915a4b6dfa8` |
| `thoxmini/evidence/v0.2/files-green-left.txt` | `5b757d553512` |
| `thoxmini/evidence/v0.2/unit-app.txt` | `979775981318` |
| `thoxmini/evidence/v0.2/unit-host.txt` | `08595d595b4b` |
| `thoxmini/evidence/v0.2/unit-integration.txt` | `c682bf96cb64` |
| `thoxmini/integration/test_desktop.py` | `9ebe7899376e` |
| `thoxmini/start` | `1179b37fc9c1` |
| `thoxmini/verify_desktop.py` | `c6e75079b01c` |

`Cargo.toml` is as written at the tip but arrives in the second commit, because it names
`thoxmini/capture.rs`, which changed.
