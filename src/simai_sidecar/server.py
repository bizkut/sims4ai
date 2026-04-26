"""FastAPI application factory for the SimAI sidecar."""
from __future__ import annotations

import logging
import re
import time
from typing import Any

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import __version__
from .auth import read_token, verify_token
from .config import AutonomyLevel, load_config
from .errors import AuthError, SimAIError
from .llm.builder import build_chain

log = logging.getLogger(__name__)


def _error_response(err: SimAIError, status: int = 500, request_id: str | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": err.code,
                "message": str(err),
                "hint": err.hint,
                "retryable": status in (429, 503),
            },
            "request_id": request_id,
        },
    )


def _require_token(x_simai_token: str | None) -> None:
    expected = read_token()
    if not x_simai_token or not verify_token(x_simai_token, expected):
        raise AuthError("missing or invalid X-SimAI-Token", hint="run `simai-sidecar init` to regenerate")


_CLIENT_RE = re.compile(r"^(?P<name>[A-Za-z0-9_]+)/(?P<major>\d+)(?:\.(?P<minor>\d+))?")

# Minimum supported client versions, keyed by client name.
# Bump these only when we make a breaking wire-protocol change.
_MIN_CLIENT_VERSIONS = {
    "ts4script": (1, 0),
}


def _check_client_version(x_simai_client: str | None) -> None:
    """Raise SimAIError(code=CLIENT_TOO_OLD) on a known-old client; pass-through unknown clients."""
    if not x_simai_client:
        return
    m = _CLIENT_RE.match(x_simai_client.strip())
    if not m:
        return  # malformed - let it through; auth still gates
    name = m.group("name")
    minimum = _MIN_CLIENT_VERSIONS.get(name)
    if minimum is None:
        return  # unknown client; allow
    major = int(m.group("major"))
    minor = int(m.group("minor") or "0")
    if (major, minor) < minimum:
        raise SimAIError(
            f"client {x_simai_client} is older than minimum {name}/{minimum[0]}.{minimum[1]}",
            code="CLIENT_TOO_OLD",
            hint="rebuild SimAI.ts4script from the current sims4_ai_mod/ source",
        )


class Scope(BaseModel):
    player_id: str
    save_id: str
    sim_id: str


class PlayerActionEvent(BaseModel):
    scope: Scope


class ChatRequest(BaseModel):
    request_id: str
    scope: Scope
    player_message: str | None = None
    sim_context: dict[str, Any] = {}


class ChatResponse(BaseModel):
    request_id: str
    reply: str
    provider: str
    tool_calls: list[dict[str, Any]] = []


class ResetRequest(BaseModel):
    sim_id: str
    save_id: str
    scope: str = "session"


class ToolsResultRequest(BaseModel):
    request_id: str
    results: dict[str, Any]


class AutonomyRequest(BaseModel):
    level: AutonomyLevel


_AUTONOMY_RE = re.compile(r'^(\s*)autonomy\s*=\s*.*$', re.MULTILINE)


def _chain_state_header(chain: Any) -> str:
    """Render the X-SimAI-Chain header value, tolerating fake/mock chains."""
    import inspect
    snap_fn = getattr(chain, "state_snapshot", None)
    if not callable(snap_fn):
        return "unknown"
    try:
        snap = snap_fn()
    except Exception:
        return "unknown"
    if inspect.iscoroutine(snap):
        # AsyncMock auto-generated attribute; close the coroutine and bail
        snap.close()
        return "unknown"
    try:
        return ",".join(f"{e['name']}:{e['state']}" for e in snap)
    except (TypeError, KeyError):
        return "unknown"


def _replace_autonomy_in_toml(toml_text: str, level: str) -> str:
    if _AUTONOMY_RE.search(toml_text):
        return _AUTONOMY_RE.sub(rf'\1autonomy = "{level}"', toml_text, count=1)
    if "[agent]" in toml_text:
        return toml_text.replace("[agent]\n", f'[agent]\nautonomy = "{level}"\n', 1)
    return toml_text + f'\n[agent]\nautonomy = "{level}"\n'


def _format_sim_context(ctx: dict[str, Any]) -> str:
    if not ctx:
        return ""
    lines = ["", "=== YOUR LIVE STATE ==="]
    for key, value in ctx.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


def _rate_cap_for_level(level: str) -> int:
    return {"off": 0, "observe": 0, "suggest": 0, "semi": 6, "full": 12}.get(level, 0)


def build_app() -> FastAPI:
    app = FastAPI(title="SimAI sidecar", version=__version__)
    started_at = time.monotonic()
    cfg = load_config()
    app.state.cfg = cfg
    app.state.llm_chain = build_chain(cfg.llm)
    from .memory.builder import build_memory_provider
    app.state.memory = build_memory_provider(cfg.memory)
    from .agent.pending import SqlitePendingRegistry
    from .config import get_simai_home as _get_home
    app.state.pending = SqlitePendingRegistry(_get_home() / "pending.sqlite3")

    from .config import get_simai_home
    from .observability.audit import AuditLogger
    from .tools.player_lock import PlayerActionLock
    from .tools.rate_limit import RateLimiter

    app.state.rate_limiter = RateLimiter(rate_per_min=12)  # default for full; semi=6 enforced below
    app.state.player_lock = PlayerActionLock(window_s=10.0)
    app.state.audit = AuditLogger(
        path=get_simai_home() / "audit.jsonl",
        enabled=cfg.logging.audit_tools,
    )

    @app.exception_handler(SimAIError)
    async def _simai_error_handler(_request: Request, exc: SimAIError) -> JSONResponse:
        status = 401 if isinstance(exc, AuthError) else 500
        if exc.code == "CLIENT_TOO_OLD":
            status = 426
        return _error_response(exc, status=status)

    @app.get("/v1/health")
    async def health() -> dict:
        return {
            "ok": True,
            "version": __version__,
            "uptime_s": round(time.monotonic() - started_at, 3),
        }

    @app.post("/v1/chat")
    async def chat(
        body: ChatRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
        x_simai_client: str | None = Header(default=None, alias="X-SimAI-Client"),
    ) -> JSONResponse:
        _check_client_version(x_simai_client)
        _require_token(x_simai_token)
        from .agent.graph import run_until_pause
        from .agent.state import AgentState
        from .agent.state import Scope as AgentScope

        state = AgentState(
            request_id=body.request_id,
            scope=AgentScope(
                player_id=body.scope.player_id,
                save_id=body.scope.save_id,
                sim_id=body.scope.sim_id,
            ),
            autonomy=app.state.cfg.agent.autonomy,
            sim_context=body.sim_context,
            player_message=body.player_message,
        )
        result = await run_until_pause(
            state,
            chain=app.state.llm_chain,
            memory=app.state.memory,
            pending=app.state.pending,
            cfg=app.state.cfg,
        )

        provider = result.provider_used or "unknown"
        chain_state = _chain_state_header(app.state.llm_chain)
        return JSONResponse(
            content=ChatResponse(
                request_id=body.request_id,
                reply=result.final_reply or "",
                provider=provider,
                tool_calls=[tc.model_dump() for tc in result.pending_tool_calls],
            ).model_dump(),
            headers={"X-SimAI-Provider": provider, "X-SimAI-Chain": chain_state},
        )

    @app.post("/v1/events/player_action")
    async def player_action(
        body: PlayerActionEvent,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
        x_simai_client: str | None = Header(default=None, alias="X-SimAI-Client"),
    ) -> dict:
        _check_client_version(x_simai_client)
        _require_token(x_simai_token)
        app.state.player_lock.record_player_action(
            (body.scope.player_id, body.scope.save_id, body.scope.sim_id)
        )
        return {"ok": True}

    @app.post("/v1/tools/result")
    async def tools_result(
        body: ToolsResultRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
        x_simai_client: str | None = Header(default=None, alias="X-SimAI-Client"),
    ) -> JSONResponse:
        _check_client_version(x_simai_client)
        _require_token(x_simai_token)
        from .agent.graph import resume_graph
        from .tools.registry import is_tool_allowed

        pending = app.state.pending
        if not pending.is_pending(body.request_id):
            return _error_response(
                SimAIError("no pending state for request_id", code="UNKNOWN_REQUEST_ID"),
                status=404,
                request_id=body.request_id,
            )

        # Peek at the parked state without removing it (for gating decisions)
        parked = pending.peek(body.request_id)
        scope_key = parked.scope.as_key()
        cfg = app.state.cfg

        # --- Gate every tool result ---
        for tc in parked.pending_tool_calls:
            tool_name = tc.name

            # Defense in depth: blocked / never tools
            if not is_tool_allowed(tool_name, cfg.agent.autonomy, cfg.agent.blocked_tools):
                return _error_response(
                    SimAIError(f"tool '{tool_name}' is blocked at autonomy={cfg.agent.autonomy}",
                               code="TOOL_BLOCKED"),
                    status=403,
                    request_id=body.request_id,
                )

            # Player-priority lock: refuse cancel_current and queue_interaction during lock window
            if tool_name in ("cancel_current", "queue_interaction") and app.state.player_lock.is_locked(scope_key):
                return _error_response(
                    SimAIError(f"tool '{tool_name}' rejected - player just acted",
                               code="PLAYER_PRIORITY_LOCK"),
                    status=423,
                    request_id=body.request_id,
                )

            # Rate limit
            cap = _rate_cap_for_level(cfg.agent.autonomy)
            if cap and tool_name in ("queue_interaction", "move_to", "say_to", "cancel_current"):
                rl = app.state.rate_limiter
                rl.rate_per_min = cap
                if not rl.allow(scope_key):
                    return _error_response(
                        SimAIError(f"tool rate limit exceeded ({cap}/min)", code="RATE_LIMITED"),
                        status=429,
                        request_id=body.request_id,
                    )

            # Audit
            app.state.audit.log(
                request_id=body.request_id,
                scope=scope_key,
                autonomy=cfg.agent.autonomy,
                tool=tool_name,
                args=tc.args,
                result=body.results.get(tc.id),
            )

        # All gates passed - resume the graph
        result = await resume_graph(
            body.request_id,
            body.results,
            chain=app.state.llm_chain,
            memory=app.state.memory,
            pending=pending,
            cfg=cfg,
        )
        provider = result.provider_used or "unknown"
        chain_state = _chain_state_header(app.state.llm_chain)
        return JSONResponse(
            content=ChatResponse(
                request_id=body.request_id,
                reply=result.final_reply or "",
                provider=provider,
                tool_calls=[tc.model_dump() for tc in result.pending_tool_calls],
            ).model_dump(),
            headers={"X-SimAI-Provider": provider, "X-SimAI-Chain": chain_state},
        )

    @app.get("/v1/status")
    async def status(
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
        x_simai_client: str | None = Header(default=None, alias="X-SimAI-Client"),
    ) -> dict:
        _check_client_version(x_simai_client)
        _require_token(x_simai_token)
        chain = app.state.llm_chain
        healths = await chain.health()
        return {
            "chain": [h.model_dump() for h in healths],
            "autonomy": app.state.cfg.agent.autonomy,
            "memory_provider": app.state.cfg.memory.provider,
        }

    @app.post("/v1/reset")
    async def reset(
        body: ResetRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
        x_simai_client: str | None = Header(default=None, alias="X-SimAI-Client"),
    ) -> dict:
        _check_client_version(x_simai_client)
        _require_token(x_simai_token)
        # In v1 the player_id is sourced from .ts4script; treat it as opaque here.
        # The reset request only carries (sim_id, save_id, scope).
        # Use a "*" wildcard player_id; providers honor it across all player ids.
        memory = app.state.memory
        wildcard_scope = ("*", body.save_id, body.sim_id)
        await memory.reset(wildcard_scope, scope=body.scope)
        return {"ok": True}

    @app.post("/v1/config/autonomy")
    async def set_autonomy(
        body: AutonomyRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
        x_simai_client: str | None = Header(default=None, alias="X-SimAI-Client"),
    ) -> dict:
        _check_client_version(x_simai_client)
        _require_token(x_simai_token)
        cfg = app.state.cfg
        cfg.agent.autonomy = body.level
        if cfg.agent.persist_runtime_changes:
            from .config import get_simai_home
            path = get_simai_home() / "sidecar.toml"
            existing = path.read_text() if path.exists() else ""
            new = _replace_autonomy_in_toml(existing, body.level)
            path.write_text(new)
        return {"ok": True, "level": body.level}

    return app
