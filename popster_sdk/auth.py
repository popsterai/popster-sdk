# Generated from the shared SDK runtime. Do not edit this copy.
"""Sign the command line in through the browser and keep its credentials.

`login` uses the OAuth server of the product: the user approves the access in
the browser, so no token goes through a chat or a shell history.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import secrets
import socket
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

from .product import PRODUCT

if TYPE_CHECKING:
    from collections.abc import Generator

# Renew before a long request can outlive the token.
_RENEW_BEFORE_S = 300
_LOCK_STALE_S = 60
_UNAUTHORIZED = 401
_SIGN_IN = f"Run `{PRODUCT.command} login`."
_PAGE = (
    f"<!doctype html><meta charset=utf-8><title>{PRODUCT.name}</title>"
    "<body style='font:18px system-ui;margin:20vh auto;max-width:28em'>"
    "<h1>{}</h1><p>You can close this tab and go back to your agent.</p>"
)


class LoginError(ValueError):
    """The stored sign-in is absent or ended."""


def api_origin() -> str:
    """Return the origin of the API: the environment variable, or the public app."""
    value = os.environ.get(PRODUCT.variable("API_URL"), "").strip()
    return (value or PRODUCT.app_url).rstrip("/")


def config_dir() -> Path:
    """Return the folder of the credentials and the update state."""
    if value := os.environ.get(PRODUCT.variable("CONFIG_DIR")):
        return Path(value)
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / PRODUCT.command


def write_private(path: Path, data: object) -> None:
    """Replace a JSON file that only the user can read."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(f"{path.name}.{secrets.token_hex(4)}")
    handle = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
    temporary.replace(path)


def read_json(path: Path) -> dict[str, Any]:
    """Return a JSON object, or an empty one when the file is absent or cut."""
    try:
        data = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    return cast("dict[str, Any]", data) if isinstance(data, dict) else {}


@contextlib.contextmanager
def locked(name: str, *, wait_s: float = 30.0) -> Generator[None]:
    """Let one process at a time change a file of the user."""
    path = config_dir() / f"{name}.lock"
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    deadline = time.monotonic() + wait_s
    while True:
        try:
            os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
            break
        except FileExistsError:
            with contextlib.suppress(FileNotFoundError):
                if time.time() - path.stat().st_mtime > _LOCK_STALE_S:
                    path.unlink(missing_ok=True)
                    continue
            if time.monotonic() > deadline:
                msg = f"Another {PRODUCT.command} command holds {path}."
                raise LoginError(msg) from None
            time.sleep(0.1)
    try:
        yield
    finally:
        path.unlink(missing_ok=True)


def _logins() -> Path:
    return config_dir() / "login.json"


def _pending() -> Path:
    return config_dir() / "login-pending.json"


def _save(origin: str, record: dict[str, Any] | None) -> None:
    logins = read_json(_logins())
    if record is None:
        logins.pop(origin, None)
    else:
        logins[origin] = record
    write_private(_logins(), logins)


def _oauth(origin: str, path: str, **request: Any) -> dict[str, Any]:
    """Send one OAuth request. The answer of a refusal has no secret."""
    try:
        response = httpx.post(f"{origin}/oauth/{path}", timeout=30.0, **request)
    except httpx.TransportError as exc:
        msg = f"Could not reach {origin}: {type(exc).__name__}."
        raise ConnectionError(msg) from exc
    if response.status_code in {400, 401}:
        msg = f"The sign-in is not valid or ended. {_SIGN_IN}"
        raise LoginError(msg)
    if not response.is_success:
        msg = f"{origin} refused the sign-in ({response.status_code}). Try again later."
        raise ConnectionError(msg)
    data: object = response.json() if response.content else {}
    return cast("dict[str, Any]", data) if isinstance(data, dict) else {}


def _record(client_id: str, tokens: dict[str, Any]) -> dict[str, Any]:
    return {
        "client_id": client_id,
        "access_token": tokens["access_token"],
        "refresh_token": tokens["refresh_token"],
        "expires_at": time.time() + float(tokens["expires_in"]),
    }


class StoredLogin(httpx.Auth):
    """Send the access token of the sign-in and renew it when necessary."""

    def __init__(self, origin: str) -> None:
        """Use the sign-in of one origin."""
        self.origin = origin
        self._cached: tuple[tuple[Path, int, int, int] | None, str, float] | None = None

    @staticmethod
    def _file_stamp(path: Path) -> tuple[Path, int, int, int] | None:
        try:
            stat = path.stat()
        except OSError:
            return None
        return (path, stat.st_ino, stat.st_mtime_ns, stat.st_size)

    def token(self, *, refused: str | None = None) -> str:
        """Return a current token. A refused token is renewed."""
        path = _logins()
        stamp = self._file_stamp(path)
        if (
            refused is None
            and stamp is not None
            and self._cached is not None
            and self._cached[0] == stamp
            and self._cached[2] - time.time() > _RENEW_BEFORE_S
        ):
            return self._cached[1]
        if refused is not None:
            self._cached = None
        record = read_json(path).get(self.origin)
        if record and self._current(record, refused):
            token = str(record["access_token"])
            self._cached = (stamp, token, float(record["expires_at"]))
            return token
        with locked("login"):
            # Another process can have renewed the token in the meantime.
            record = read_json(path).get(self.origin)
            if not record:
                self._cached = None
                raise LoginError(_SIGN_IN)
            if not self._current(record, refused):
                tokens = _oauth(
                    self.origin,
                    "token",
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": record["refresh_token"],
                        "client_id": record["client_id"],
                    },
                )
                record = _record(record["client_id"], tokens)
                _save(self.origin, record)
            token = str(record["access_token"])
            self._cached = (
                self._file_stamp(path),
                token,
                float(record["expires_at"]),
            )
        return token

    @staticmethod
    def _current(record: dict[str, Any], refused: str | None) -> bool:
        fresh = float(record["expires_at"]) - time.time() > _RENEW_BEFORE_S
        return bool(fresh and record["access_token"] != refused)

    def auth_flow(
        self, request: httpx.Request
    ) -> Generator[httpx.Request, httpx.Response]:
        """Send a request again when another process replaced the token."""
        token = self.token()
        request.headers["Authorization"] = f"Bearer {token}"
        response = yield request
        # A seekable SDK part can replay its exact range. Other streams
        # may already be exhausted, so never resend them implicitly.
        if response.status_code == _UNAUTHORIZED and (
            isinstance(request.stream, httpx.ByteStream)
            or request.extensions.get("opendle.replayable")
        ):
            token = self.token(refused=token)
            request.headers["Authorization"] = f"Bearer {token}"
            yield request


def stored_login(origin: str) -> StoredLogin | None:
    """Return the sign-in of an origin, or None."""
    return StoredLogin(origin) if origin in read_json(_logins()) else None


def _needs_other_browser() -> bool:
    """Tell whether a browser on this computer would not reach the user."""
    if os.environ.get("SSH_CONNECTION"):
        return True
    return sys.platform.startswith("linux") and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    )


def _start(origin: str, port: int) -> str:
    """Register the command line and return the link of the approval."""
    redirect = f"http://127.0.0.1:{port}/callback"
    client = _oauth(
        origin,
        "register",
        json={
            "client_name": f"{PRODUCT.command} command on {socket.gethostname()}"[:100],
            "redirect_uris": [redirect],
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "none",
        },
    )
    verifier = secrets.token_urlsafe(48)
    challenge = hashlib.sha256(verifier.encode()).digest()
    pending = {
        "origin": origin,
        "client_id": client["client_id"],
        "redirect_uri": redirect,
        "verifier": verifier,
        "state": secrets.token_urlsafe(24),
    }
    write_private(_pending(), pending)
    return f"{origin}/oauth/authorize?" + urlencode(
        {
            "response_type": "code",
            "client_id": pending["client_id"],
            "redirect_uri": redirect,
            "code_challenge": base64.urlsafe_b64encode(challenge).decode().rstrip("="),
            "code_challenge_method": "S256",
            "state": pending["state"],
            "resource": origin,
        }
    )


def finish(address: str) -> str:
    """Use the address that the browser shows after the approval, once."""
    pending = read_json(_pending())
    if not pending:
        msg = f"No sign-in waits. {_SIGN_IN}"
        raise LoginError(msg)
    answer = {k: v[0] for k, v in parse_qs(urlsplit(address.strip()).query).items()}
    if not secrets.compare_digest(answer.get("state", ""), pending["state"]):
        msg = (
            f"This address is not from the last `{PRODUCT.command} login`. Start again."
        )
        raise LoginError(msg)
    if "code" not in answer:
        _pending().unlink(missing_ok=True)
        msg = "The access was denied in the browser."
        raise LoginError(msg)
    tokens = _oauth(
        pending["origin"],
        "token",
        data={
            "grant_type": "authorization_code",
            "code": answer["code"],
            "redirect_uri": pending["redirect_uri"],
            "client_id": pending["client_id"],
            "code_verifier": pending["verifier"],
        },
    )
    with locked("login"):
        _save(pending["origin"], _record(pending["client_id"], tokens))
    _pending().unlink(missing_ok=True)
    return str(pending["origin"])


def _listener() -> tuple[HTTPServer, list[str]]:
    """Return a local server that takes one answer of the browser."""
    received: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            found = urlsplit(self.path).path == "/callback"
            title = f"{PRODUCT.name} answered" if found else "Not found"
            if found:
                received.append(self.path)
            body = _PAGE.format(title).encode()
            self.send_response(200 if found else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            """Keep the code out of the output."""

    return HTTPServer(("127.0.0.1", 0), Handler), received


def login(origin: str, *, remote: bool = False, timeout_s: float = 300.0) -> str | None:
    """Sign in with the browser of this computer.

    Return None after the sign-in. Return the link when the browser is on
    another computer: `finish` then takes the address that it shows.
    """
    server, received = _listener()
    with server:
        link = _start(origin, server.server_port)
        if remote or _needs_other_browser() or not webbrowser.open(link):
            return link
        print(
            f"Approve the access in your browser: {link}", file=sys.stderr, flush=True
        )
        server.timeout = 1.0
        deadline = time.monotonic() + timeout_s
        while not received:
            if time.monotonic() > deadline:
                msg = f"Nobody approved the access in time. {_SIGN_IN}"
                raise LoginError(msg)
            server.handle_request()
    finish(received[0])
    return None


def logout(origin: str) -> bool:
    """End the sign-in on this computer and on the server."""
    with locked("login"):
        record = read_json(_logins()).get(origin)
        if not record:
            return False
        with contextlib.suppress(LoginError):
            _oauth(
                origin,
                "revoke",
                data={
                    "token": record["refresh_token"],
                    "client_id": record["client_id"],
                },
            )
        _save(origin, None)
    return True
