"""FastAPI application factory for the SimAI sidecar."""
from __future__ import annotations

import time

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import __version__
from .auth import read_token, verify_token
from .errors import AuthError, SimAIError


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


class ResetRequest(BaseModel):
    sim_id: str
    save_id: str
    scope: str = "session"


def build_app() -> FastAPI:
    app = FastAPI(title="SimAI sidecar", version=__version__)
    started_at = time.monotonic()

    @app.exception_handler(SimAIError)
    async def _simai_error_handler(_request: Request, exc: SimAIError) -> JSONResponse:
        status = 401 if isinstance(exc, AuthError) else 500
        return _error_response(exc, status=status)

    @app.exception_handler(HTTPException)
    async def _http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": "HTTP_ERROR",
                    "message": str(exc.detail),
                    "hint": None,
                    "retryable": False,
                },
                "request_id": None,
            },
        )

    @app.get("/v1/health")
    async def health() -> dict:
        return {
            "ok": True,
            "version": __version__,
            "uptime_s": round(time.monotonic() - started_at, 3),
        }

    @app.post("/v1/reset", status_code=501)
    async def reset(_req: ResetRequest, x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token")) -> dict:
        _require_token(x_simai_token)
        # Stub until Phase 4
        return {"ok": False, "phase": "stub"}

    return app
