# Desktop shortcuts for Ask THOXY

Start the app with `./start`, or install shortcuts for the signed-in desktop
user. Installing copies nothing: the shortcuts point at the folder the app is
in, so keep that folder where it is. Nothing is paired, no credential is read,
nothing starts at login and no system file or service changes.

## Install

In the app's folder, as the ordinary desktop user:

```sh
./start --check
python3 -I integration/desktop.py install
```

This adds a launcher, an application entry and a desktop entry under the
user's home. Existing entries, symlinked target folders and shared writable
folders are refused.

On the stock ThoxOS Desk profile, `--openbox` also adds **Ask THOXY** to the
desktop's right-click menu:

```sh
python3 -I integration/desktop.py install --openbox
openbox --reconfigure
```

It first checks that the user's Openbox profile and the system menu are the
stock ones it was written for, keeps the original profile beside the new one,
and leaves the system menu untouched. On a customized profile, leave
`--openbox` out.

## Undo or move

```sh
python3 -I integration/desktop.py remove
```

Removal checks every file before changing any. A missing, edited or replaced
file stops it, so you can compare with the receipt first. There is no force
option. To move the app, remove the shortcuts, move the whole folder and
install again.

| What | Where |
|---|---|
| Launcher | `~/.local/bin/ask-thoxy` |
| Application entry | `~/.local/share/applications/ai.thox.AskThoxy.desktop` |
| Desktop entry | `ai.thox.AskThoxy.desktop` in the user's desktop folder |
| Owner-only receipt | `~/.local/share/ai.thox.AskThoxy.receipt.json` |
| Menu and the kept original, with `--openbox` | `~/.config/openbox/` |

## Tests

```sh
python3 -B -W error -m unittest discover -s thoxmini/integration
```

7 tests in temporary folders with a harmless launch marker. Not checked: the
shortcuts on a real desktop session, and the menu on a device.
