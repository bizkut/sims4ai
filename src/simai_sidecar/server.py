"""FastAPI application factory for the SimAI sidecar."""
from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import __version__
from .auth import read_token, verify_token
from .config import load_config
from .errors import AuthError, SimAIError
from .llm.base import Message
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


class Scope(BaseModel):
    player_id: str
    save_id: str
    sim_id: str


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


def _format_sim_context(ctx: dict[str, Any]) -> str:
    if not ctx:
        return ""
    lines = ["", "=== YOUR LIVE STATE ==="]
    for key, value in ctx.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


def build_app() -> FastAPI:
    app = FastAPI(title="SimAI sidecar", version=__version__)
    started_at = time.monotonic()
    cfg = load_config()
    app.state.cfg = cfg
    app.state.llm_chain = build_chain(cfg.llm)

    @app.exception_handler(SimAIError)
    async def _simai_error_handler(_request: Request, exc: SimAIError) -> JSONResponse:
        status = 401 if isinstance(exc, AuthError) else 500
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
    ) -> JSONResponse:
        _require_token(x_simai_token)
        chain = app.state.llm_chain
        # Phase 2: minimal prompt assembly. Real prompts arrive in Phase 5.
        system = "You are a Sim. Reply briefly in-character." + _format_sim_context(body.sim_context)
        messages = []
        if body.player_message:
            messages.append(Message(role="user", content=body.player_message))
        else:
            messages.append(Message(role="user", content="(player just opened the chat — greet them)"))
        reply = await chain.generate(system=system, messages=messages)
        # In Phase 2 we only handle TextReply; tool_calls path lights up in Phase 6.
        text = getattr(reply, "text", "")
        provider = getattr(reply, "provider", "unknown")
        return JSONResponse(
            content=ChatResponse(
                request_id=body.request_id, reply=text, provider=provider
            ).model_dump(),
            headers={"X-SimAI-Provider": provider},
        )

    @app.get("/v1/status")
    async def status(x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token")) -> dict:
        _require_token(x_simai_token)
        chain = app.state.llm_chain
        healths = await chain.health()
        return {
            "chain": [h.model_dump() for h in healths],
            "autonomy": app.state.cfg.agent.autonomy,
            "memory_provider": app.state.cfg.memory.provider,
        }

    @app.post("/v1/reset", status_code=501)
    async def reset(_req: ResetRequest, x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token")) -> dict:
        _require_token(x_simai_token)
        return {"ok": False, "phase": "stub"}

    return app
