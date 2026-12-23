# Workstation bridge

The bridge runs on a workstation you trust. It receives one approved picture
and question from Ask THOXY, hands them to a vision model that workstation
already runs locally, and returns text. It has no input control and runs no
tools. The workstation sees **everything inside the approved picture**.

## What it needs

A POSIX workstation with Python 3.11 or newer, OpenSSL 3 on the path, and a
vision model already installed in a local Ollama service on loopback (THOX
names ThoxDecide-3B, `thox-ai/thoxdecide-3b`). The
bridge installs no model and downloads nothing. It checks the model's name and
that it reads images before each request. It cannot vouch for what a service on
loopback does with its input: keep hosted inference off in that service and
limit outbound traffic yourself if local-only operation matters.

## Start it

In `thoxmini/host`:

```sh
PAIR_DIR="$(mktemp -d)"
python3 -B guide_host.py --model "<your installed vision model>" --pair "$PAIR_DIR/pair.json"
```

Without `--bind` the bridge listens on loopback, port 8743. That is the only
address this source accepts, because the device link is the device image's to
name (`guide_link.py`). A device build that names its link accepts the
workstation's address on that link with `--bind`, and then refuses any
connection that does not come from the device before TLS starts.

The bridge was not started against a real model for this import. The unit tests
and the walkthrough drive it with a fixture.

## Pair and stop

1. Wait for `Guide ready`. The bridge creates a self-signed certificate valid
   for one day and a random token, and refuses to overwrite a file.
2. Give the pairing file to Ask THOXY through a channel you trust, owned by the
   desktop user with mode `0600`. Anyone who can replace that file can redirect
   pictures. Keep it out of shared folders, source control and support logs.
3. In the app choose **Connect** and select the file. Approve each send in the
   app. Treat replies as suggestions: a model can be wrong, and can be steered
   by what is on the screen.
4. Ctrl+C stops the bridge. Remove every copy of the pairing file. A restarted
   bridge needs a new one.

One request at a time. A question of at most 512 UTF-8 bytes, a picture of at
most 1 MiB in base64, a reply of at most 4,096 bytes. The bridge keeps no
picture and logs no request. The workstation's own logging, swap and crash
reports are separate and yours to review.

## What the readiness check shows

Choosing a pairing file sends one authenticated request with no body. The app
checks the address and the exact certificate before it releases the token; the
bridge checks its model. No picture or question travels. Each approval repeats
the check, then opens a new pinned connection for the one request. If the
connection fails after sending begins, delivery is uncertain: the workstation
may hold the picture. The app never retries by itself.

## MeshStack

A device build can add a MeshStack directory check as `mesh_directory.py`
beside the bridge and the app. This source does not carry it: `--mesh` is
refused, and a pairing file that asks for the check is refused.

## Tests

```sh
python3 -B -W error -m unittest discover -s thoxmini/host
```

10 tests: TLS pairing and a fixture round trip, request limits, bind and model
rules, the device-only filter before the handshake, and refusal of the absent
MeshStack check.
