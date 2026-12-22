# NOTICE

ThoxOS DeskDive is the THOX.ai fork of [DeskDive](https://github.com/lymvista/DeskDive)
for ThoxMini Desk Edition.

## Thox.ai LLC

Copyright (c) 2026 Thox.ai LLC.

What Thox.ai LLC added to this repository is licensed under the same terms as
the project it builds on, **MIT OR Apache-2.0**, at your option. That covers the
`thox/` directory, every file that carries a Thox.ai LLC copyright header, and
the THOX changes to upstream files listed below.

THOX, THOX.ai, ThoxOS, ThoxMini, MeshStack and the THOX marks and logos are
trademarks of Thox.ai LLC. All rights in them are reserved. The licenses above
give no right to use them. The pictures in `docs/previews/` show ThoxOS and are
included to document this software; they are not licensed for other use.

## Upstream

DeskDive is the work of the DeskDive contributors and is licensed MIT OR
Apache-2.0. See [LICENSE-MIT](LICENSE-MIT) and [LICENSE-APACHE](LICENSE-APACHE).
"DeskDive" is the upstream project's name. This fork is not affiliated with,
sponsored by or endorsed by the upstream project.

Upstream's own credits and dependency notices are kept unchanged in
[NOTICE](NOTICE) (the file without an extension) and
[THIRD_PARTY_LICENSES/](THIRD_PARTY_LICENSES). They travel with every binary
built from this repository: `thox/thoxmini-desk/install.sh` installs them next
to it.

## Changes from upstream

Stated here as Apache-2.0 section 4(b) asks. The fork point is upstream `main`
at `c1702349ab7a44d4620791fa909a64d99befdc9c` (four commits after the `v0.4.2`
tag).

| File | Change |
|---|---|
| `src/control/mod.rs` | New `RemoteViewerInput` setting value |
| `src/config/mod.rs` | New `[control] x11_remote_viewer` setting |
| `src/desktop/x11/events.rs` | Remote desktop viewer devices can be counted as external input |
| `src/main.rs` | Applies the setting before any X11 device query |
| `src/doctor.rs` | One diagnostic row, shown only on displays that have viewer devices |
| `docs/configuration.md`, `deskdive.example.toml` | Document the setting |
| `.github/workflows/*.yml` | Moved, unchanged, to `.github/upstream-workflows/` so they do not run on this fork |
| `src/desktop/x11.rs` | An opt-in single-display constructor with a pixel budget, checked before capture allocates. The general constructor is unchanged |
| `Cargo.toml` | The `thoxmini` feature and the `thoxmini-capture` binary; `default-run` names upstream's binary |
| `.gitignore` | The built Ask THOXY helper and pairing files stay out of the tree |

New files, all by Thox.ai LLC: `thox/`, `thoxmini/`, `tests/thox_remote_viewer_suite.rs`,
`.github/README.md`, `NOTICE.md`, `.agents/HANDOFF.md`, and under `docs/`:
`USER_GUIDE.md`, `QUICKSTART.md`, `DEVELOPMENT.md`, `previews/`.

## Ask THOXY (`thoxmini/`)

The files under `thoxmini/` carry `SPDX-License-Identifier: MIT` where they
state a licence, and are offered under MIT OR Apache-2.0 like the rest of what
Thox.ai LLC added. `thoxmini/IMPORT.md` records where each file came from.

`thoxmini/app/brand/` holds THOX.ai marks. They are trademarks of Thox.ai LLC
and are not licensed by this repository's licences; see
`thoxmini/app/brand/PROVENANCE.md`. The same folder holds the Inter typeface,
Copyright 2020 The Inter Project Authors, under the SIL Open Font License 1.1
(`thoxmini/app/brand/OFL.txt`).

Every other file is upstream's, unmodified.
