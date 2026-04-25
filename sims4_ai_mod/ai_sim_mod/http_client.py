# Python 3.7 compatible — stdlib only.
# Talks to the host-side sidecar over HTTP. No requests, no httpx.

import json

try:
    # Python 3.8+
    from urllib.error import HTTPError, URLError
    from urllib.request import Request, urlopen
except ImportError:  # pragma: no cover — defensive for very old runtimes
    raise

from . import config


class SimAIClientError(Exception):
    code = "SIMAI_CLIENT_ERROR"

    def __init__(self, message, code=None, hint=None):
        Exception.__init__(self, message)
        if code is not None:
            self.code = code
        self.hint = hint


class SidecarUnreachable(SimAIClientError):
    code = "SIDECAR_UNREACHABLE"


class AuthMismatch(SimAIClientError):
    code = "AUTH_TOKEN_MISMATCH"


class SidecarError(SimAIClientError):
    code = "SIDECAR_ERROR"


def _read_token():
    home = config.simai_home()
    p = home / "token"
    if not p.exists():
        raise AuthMismatch(
            "no SimAI token at %s" % p,
            hint="run `simai-sidecar init` on your host",
        )
    return p.read_text().strip()


def _read_port():
    home = config.simai_home()
    p = home / "port"
    if p.exists():
        try:
            return int(p.read_text().strip())
        except ValueError:
            pass
    return 8765


def _base_url():
    return "http://127.0.0.1:%d" % _read_port()


def _request(method, path, body=None, timeout=None):
    url = _base_url() + path
    headers = {
        "User-Agent": config.USER_AGENT,
        "X-SimAI-Client": "ts4script/1.0",
    }
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if path != "/v1/health":
        headers["X-SimAI-Token"] = _read_token()
    req = Request(url, data=data, headers=headers, method=method)
    try:
        resp = urlopen(req, timeout=timeout if timeout is not None else config.TIMEOUT_S)
    except HTTPError as e:
        # Sidecar replied with an error envelope
        try:
            payload = json.loads(e.read().decode("utf-8"))
            err = payload.get("error", {}) or {}
            code = err.get("code", "SIDECAR_ERROR")
            msg = err.get("message", "sidecar error")
            hint = err.get("hint")
        except Exception:
            code, msg, hint = "SIDECAR_ERROR", "HTTP %d" % e.code, None
        if code == "AUTH_TOKEN_MISMATCH" or e.code == 401:
            raise AuthMismatch(msg, hint=hint) from None
        raise SidecarError(msg, code=code, hint=hint) from None
    except URLError as e:
        raise SidecarUnreachable(
            "cannot reach SimAI sidecar at %s: %s" % (url, e),
            hint="run `simai-sidecar run` on your host",
        ) from None
    raw = resp.read().decode("utf-8") if resp.length != 0 else ""
    return json.loads(raw) if raw else {}


def get_health():
    return _request("GET", "/v1/health")


def get_status():
    return _request("GET", "/v1/status")


def post_chat(body):
    return _request("POST", "/v1/chat", body=body)


def post_hey(body):
    return _request("POST", "/v1/hey", body=body)


def post_reset(body):
    return _request("POST", "/v1/reset", body=body)


def post_tools_result(body):
    return _request("POST", "/v1/tools/result", body=body)


def post_autonomy(body):
    return _request("POST", "/v1/config/autonomy", body=body)


def post_player_action(body):
    return _request("POST", "/v1/events/player_action", body=body)
