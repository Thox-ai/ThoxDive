"""ThoxMini Desk Guide client. Check the route before sharing one approved frame."""

import base64
import http.client
import importlib.util
import json
import os
import re
import ssl
import stat
from dataclasses import dataclass, field
from pathlib import Path


def _beside(name):
    """An optional module that sits beside this file, loaded by path. None when absent.

    A device build adds its own files here: the device link, and the MeshStack directory
    check. Loading by path keeps that independent of the caller's import path."""
    path = Path(__file__).resolve().with_name(name + ".py")
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("ask_thoxy_" + name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_PORT = 8743
_LOCAL = "127.0.0.1"
# The device link belongs to the device image (guide_link.py beside this file). This source
# names no address, so it pairs on loopback only.
_LINK = _beside("guide_link")
_USB = getattr(_LINK, "DEVICE", None)
_HOSTS = {_LOCAL} | set(getattr(_LINK, "WORKSTATIONS", ()))
_PAIR_LIMIT = 8192
_IMAGE_LIMIT = 1 << 20  # Base64 characters, matching the host.
_REPLY_LIMIT = 9216  # At most 4096 UTF-8 bytes plus JSON quoting.
_TAG = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:/[A-Za-z0-9][A-Za-z0-9_.-]*)?(?::[A-Za-z0-9][A-Za-z0-9_.-]*)?"
)
_UNSAFE = re.compile(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
_PAIR_ERROR = "Check the Guide pairing file. Use a private file owned by you with permissions 0600."
_CERT_ERROR = (
    "Could not verify the paired host. Check the clock, USB address and current pairing file."
)
_REPLY_ERROR = "The paired host did not return valid plain-text guidance."


class GuideError(Exception):
    """Feedback safe to show without exposing credentials, prompts or response bodies."""


class NotSent(GuideError):
    """The client did not attempt to POST a question or image."""


@dataclass(frozen=True)
class Pair:
    host: str
    model: str
    certificate: str = field(repr=False)
    token: str = field(repr=False)
    mesh_device_id: str | None = None


def _unique(items):
    data = dict(items)
    if len(data) != len(items):
        raise ValueError
    return data


_MESH_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,126}-[A-Za-z0-9]{1,16}")
_MESH_ERROR = (
    "MeshStack check failed. Check both local directories, the USB address and the model alias."
)
_MESH_ABSENT = "This build has no MeshStack check. Use a pairing file made without it."


def _mesh_get(path):
    raise GuideError(_MESH_ABSENT)


def _mesh_peer(pair):
    raise GuideError(_MESH_ABSENT)


# The MeshStack directory check ships with device builds as mesh_directory.py beside this
# file. This source does not carry it: a pairing file that asks for the check is refused.
_MESH = _beside("mesh_directory")
if _MESH is not None:
    _MESH.install(globals())


def _trust(pair):
    if (
        type(pair) is not Pair
        or not all(type(v) is str for v in (pair.host, pair.model, pair.certificate, pair.token))
        or pair.host not in _HOSTS
        or (
            pair.mesh_device_id is not None
            and (
                pair.host == _LOCAL
                or type(pair.mesh_device_id) is not str
                or not _MESH_ID.fullmatch(pair.mesh_device_id)
                or pair.mesh_device_id.endswith("-DEV00000")
            )
        )
        or len(pair.model) > 128
        or not _TAG.fullmatch(pair.model)
        or "cloud" in pair.model.lower()
        or "remote" in pair.model.lower()
        or not re.fullmatch(r"[0-9a-f]{64}", pair.token)
        or len(pair.certificate) > _PAIR_LIMIT
        or not re.fullmatch(
            r"-----BEGIN CERTIFICATE-----\r?\n[A-Za-z0-9+/=\r\n]+"
            r"-----END CERTIFICATE-----\r?\n?",
            pair.certificate,
        )
    ):
        raise GuideError(_PAIR_ERROR)
    try:
        # No system roots or SSL_CERT_FILE. Require the paired IP in the SAN
        # and compare the leaf itself before sending the bearer credential.
        der = ssl.PEM_cert_to_DER_cert(pair.certificate)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_verify_locations(cadata=der)
        return context, der
    except (OSError, ValueError):
        raise GuideError(_PAIR_ERROR) from None


def read_pair(path) -> Pair:
    """Validate one file descriptor, including against symlinks, FIFOs and hard links."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) not in (0o400, 0o600)
                or info.st_nlink != 1
                or not 0 < info.st_size <= _PAIR_LIMIT
            ):
                raise GuideError(_PAIR_ERROR)
            raw = os.read(fd, _PAIR_LIMIT + 1)
            if len(raw) != info.st_size:
                raise GuideError(_PAIR_ERROR)
        finally:
            os.close(fd)
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        fields = {"host", "model", "certificate", "token"}
        if (
            not isinstance(obj, dict)
            or set(obj) not in (fields, fields | {"mesh_device_id"})
            or ("mesh_device_id" in obj and obj["mesh_device_id"] is None)
        ):
            raise GuideError(_PAIR_ERROR)
        pair = Pair(**obj)
        _trust(pair)
        return pair
    except (OSError, AttributeError, TypeError, ValueError, RecursionError):
        raise GuideError(_PAIR_ERROR) from None


def valid_question(question):
    try:
        return bool(
            type(question) is str
            and question.strip()
            and len(question) <= 512
            and len(question.encode("utf-8")) <= 512
            and not _UNSAFE.search(question)
        )
    except ValueError:
        return False


def _request_body(model, question, image):
    if not valid_question(question):
        raise GuideError("Enter a plain-text question of up to 512 UTF-8 bytes.")
    try:
        if type(image) is not str or len(image) > _IMAGE_LIMIT:
            raise ValueError
        jpeg = base64.b64decode(image, validate=True)
        if (
            not jpeg.startswith(b"\xff\xd8\xff")
            or not jpeg.endswith(b"\xff\xd9")
            or base64.b64encode(jpeg).decode("ascii") != image
        ):
            raise ValueError
    except ValueError:
        raise GuideError("Capture one smaller JPEG frame and try again.") from None
    return json.dumps(
        {"model": model, "question": question, "image": image}, ensure_ascii=False
    ).encode("utf-8")


def _payload(response, error=_REPLY_ERROR):
    if response.status == 401:
        raise GuideError("Guide pairing was rejected. Use the current pairing file.")
    if response.status == 502:
        raise GuideError("Check the workstation vision model and any required MeshStack entry.")
    headers = response.headers
    lengths = headers.get_all("Content-Length", [])
    if (
        response.status != 200
        or headers.get_all("Content-Type") != ["application/json"]
        or "Transfer-Encoding" in headers
        or "Content-Encoding" in headers
        or len(lengths) != 1
        or not re.fullmatch(r"[1-9][0-9]{0,3}", lengths[0])
        or int(lengths[0]) > _REPLY_LIMIT
    ):
        raise GuideError(error)
    raw = response.read(int(lengths[0]))
    try:
        if len(raw) != int(lengths[0]):
            raise ValueError
        reply = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        if not isinstance(reply, dict):
            raise GuideError(error)
        return reply
    except (ValueError, RecursionError):
        raise GuideError(error) from None


def _advice(response):
    reply = _payload(response)
    try:
        if set(reply) != {"advice"}:
            raise ValueError
        text = reply["advice"]
        if (
            not isinstance(text, str)
            or not text.strip()
            or len(text.encode("utf-8")) > 4096
            or text.lstrip().startswith(("{", "["))
            or _UNSAFE.search(text)
            or re.search(r"\x60\x60\x60|\(\s*\d+\s*,\s*\d+\s*\)", text)
        ):
            raise ValueError
        return text.strip()
    except (ValueError, RecursionError):
        raise GuideError(_REPLY_ERROR) from None


def _exchange(pair, trust, body=None):
    """A fresh pinned connection for every request. No proxies, redirects or retries."""
    context, leaf = trust
    source = _LOCAL if pair.host == _LOCAL else _USB
    conn = http.client.HTTPSConnection(
        pair.host, _PORT, context=context, source_address=(source, 0), timeout=8
    )
    conn.auto_open = False
    try:
        conn.connect()
        if conn.sock.getpeercert(binary_form=True) != leaf:
            raise GuideError(_CERT_ERROR)
        headers = {
            "Authorization": "Bearer " + pair.token,
            "Accept": "application/json",
            "Connection": "close",
        }
        if body is None:
            conn.sock.settimeout(18)
            conn.request("GET", "/v1/ready", headers=headers)
            with conn.getresponse() as response:
                return _payload(response, "The workstation did not confirm readiness.")
        conn.sock.settimeout(110)
        headers["Content-Type"] = "application/json"
        conn.request("POST", "/v1/guide", body, headers)
        with conn.getresponse() as response:
            return _advice(response)
    except ssl.SSLError:
        raise GuideError(_CERT_ERROR) from None
    except (OSError, http.client.HTTPException, ValueError):
        raise GuideError("Guide connection failed. Check the connection and paired host.") from None
    finally:
        conn.close()


def verify(pair: Pair) -> str:
    """Verify the current workstation, bearer and model without sending any user content."""
    trust = _trust(pair)
    if pair.mesh_device_id is not None:
        _mesh_peer(pair)
    reply = _exchange(pair, trust)
    expected = {"ready": True, "model": pair.model}
    if pair.mesh_device_id is not None:
        expected["mesh_device_id"] = pair.mesh_device_id
    if reply != expected or reply.get("ready") is not True:
        raise GuideError("The workstation or model changed. Check the pairing file.")
    return pair.model


def ask(pair: Pair, question: str, image: str) -> str:
    """Validate locally, recheck the exact route, then submit one approved frame."""
    try:
        trust = _trust(pair)
        body = _request_body(pair.model, question, image)
        verify(pair)
    except GuideError as exc:
        raise NotSent(str(exc)) from None
    return _exchange(pair, trust, body)
