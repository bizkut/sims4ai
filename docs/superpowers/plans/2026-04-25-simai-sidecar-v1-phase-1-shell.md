# SimAI Sidecar v1 — Phase 1: Sidecar Shell, Config, Auth, CLI

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 0 — Project Setup](2026-04-25-simai-sidecar-v1-phase-0-setup.md) · **Next:** [Phase 2 — LLM Provider Chain](2026-04-25-simai-sidecar-v1-phase-2-llm.md)

## Phase 1 — Sidecar Shell, Config, Auth, CLI

**Goal (TRD §11.2 step 1):** Stand up the sidecar shell — FastAPI app with `/v1/health`, Pydantic config loaded from `~/.simai/sidecar.toml`, shared-secret auth middleware, and the `simai-sidecar init / run` CLI commands. No agent yet.

**Checkpoint:** `simai-sidecar init` writes config + token; `simai-sidecar run` boots and serves `GET /v1/health` returning `{"ok": true, "version": "0.1.0"}`; missing/wrong `X-SimAI-Token` returns 401 on protected endpoints.

### Task 1.1: Errors module

**Files:**
- Create: `src/simai_sidecar/errors.py`
- Test: `tests/sidecar/test_errors.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_errors.py`:
```python
from simai_sidecar.errors import SimAIError, ConfigError, AuthError


def test_simai_error_has_code_and_hint():
    e = SimAIError("boom", code="BOOM", hint="run doctor")
    assert e.code == "BOOM"
    assert e.hint == "run doctor"
    assert str(e) == "boom"


def test_config_error_default_code():
    e = ConfigError("bad toml")
    assert e.code == "CONFIG_ERROR"


def test_auth_error_default_code():
    e = AuthError("token mismatch")
    assert e.code == "AUTH_TOKEN_MISMATCH"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /home/ubuntu/simsai && uv run pytest tests/sidecar/test_errors.py -v
```
Expected: `ModuleNotFoundError: No module named 'simai_sidecar.errors'`

- [ ] **Step 3: Implement**

`src/simai_sidecar/errors.py`:
```python
"""Typed errors with codes the .ts4script can render in-character."""
from __future__ import annotations


class SimAIError(Exception):
    code: str = "SIMAI_ERROR"

    def __init__(self, message: str, *, code: str | None = None, hint: str | None = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code
        self.hint = hint


class ConfigError(SimAIError):
    code = "CONFIG_ERROR"


class AuthError(SimAIError):
    code = "AUTH_TOKEN_MISMATCH"


class ProviderError(SimAIError):
    code = "PROVIDER_ERROR"


class ChainExhaustedError(SimAIError):
    code = "PROVIDER_CHAIN_EXHAUSTED"


class CapabilityError(SimAIError):
    """Raised by a provider when asked to do something it doesn't support (e.g. tool-use)."""
    code = "CAPABILITY_UNSUPPORTED"
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/sidecar/test_errors.py -v
```
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/errors.py tests/sidecar/test_errors.py
git commit -m "feat(sidecar): typed error hierarchy with codes for client rendering"
```

### Task 1.2: Config loader (Pydantic Settings)

**Files:**
- Create: `src/simai_sidecar/config.py`
- Test: `tests/sidecar/test_config.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_config.py`:
```python
from pathlib import Path

import pytest

from simai_sidecar.config import SidecarConfig, get_simai_home, load_config
from simai_sidecar.errors import ConfigError


def test_get_simai_home_uses_env_var(tmp_path, monkeypatch):
    monkeypatch.setenv("SIMAI_HOME", str(tmp_path))
    assert get_simai_home() == tmp_path


def test_load_config_writes_default_when_missing(tmp_simai_home: Path):
    cfg = load_config()
    assert isinstance(cfg, SidecarConfig)
    assert (tmp_simai_home / "sidecar.toml").exists()
    assert cfg.network.port == 8765
    assert cfg.llm.chain == ["ollama", "anthropic"]
    assert cfg.memory.provider == "simplemem"
    assert cfg.agent.autonomy == "suggest"


def test_load_config_reads_existing(tmp_simai_home: Path):
    (tmp_simai_home / "sidecar.toml").write_text(
        '[network]\nhost = "127.0.0.1"\nport = 9000\n\n'
        '[llm]\nchain = ["anthropic"]\n\n'
        '[memory]\nprovider = "none"\n\n'
        '[agent]\nautonomy = "off"\n'
    )
    cfg = load_config()
    assert cfg.network.port == 9000
    assert cfg.llm.chain == ["anthropic"]
    assert cfg.memory.provider == "none"
    assert cfg.agent.autonomy == "off"


def test_load_config_rejects_bad_toml(tmp_simai_home: Path):
    (tmp_simai_home / "sidecar.toml").write_text("not = valid = toml = at = all")
    with pytest.raises(ConfigError):
        load_config()


def test_load_config_rejects_invalid_autonomy(tmp_simai_home: Path):
    (tmp_simai_home / "sidecar.toml").write_text('[agent]\nautonomy = "godmode"\n')
    with pytest.raises(ConfigError):
        load_config()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_config.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/config.py`:
```python
"""Pydantic-Settings config loaded from ~/.simai/sidecar.toml."""
from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from .errors import ConfigError

DEFAULT_CONFIG_TOML = """\
[llm]
chain                  = ["ollama", "anthropic"]
confirm_paid_fallback  = false

[llm.providers.ollama]
model     = "llama3.1:8b"
base_url  = "http://localhost:11434"
timeout_s = 8

[llm.providers.anthropic]
model     = "claude-sonnet-4-6"
api_key   = "${ANTHROPIC_API_KEY}"
timeout_s = 20

[memory]
provider         = "simplemem"
share_household  = false

[memory.providers.simplemem]
storage_dir       = "~/.simai/data/memory"
llm_provider      = "openai"
embedding_model   = "Qwen/Qwen3-Embedding-0.6B"
modality          = "text"
compression_every = 20
retention_days    = 90

[agent]
autonomy                = "suggest"
persist_runtime_changes = true
blocked_tools           = []

[network]
host         = "127.0.0.1"
port         = 8765
allow_remote = false

[logging]
level       = "INFO"
file        = "~/.simai/sidecar.log"
rotation_mb = 10
keep_files  = 5
audit_tools = true
"""


def get_simai_home() -> Path:
    """Return the directory that stores sidecar.toml, token, port, logs, data/."""
    raw = os.environ.get("SIMAI_HOME")
    if raw:
        return Path(raw).expanduser()
    return Path.home() / ".simai"


class OllamaProviderConfig(BaseModel):
    model: str = "llama3.1:8b"
    base_url: str = "http://localhost:11434"
    timeout_s: float = 8.0


class AnthropicProviderConfig(BaseModel):
    model: str = "claude-sonnet-4-6"
    api_key: str = "${ANTHROPIC_API_KEY}"
    timeout_s: float = 20.0


class LLMProvidersConfig(BaseModel):
    ollama: OllamaProviderConfig = Field(default_factory=OllamaProviderConfig)
    anthropic: AnthropicProviderConfig = Field(default_factory=AnthropicProviderConfig)


class LLMConfig(BaseModel):
    chain: list[str] = Field(default_factory=lambda: ["ollama", "anthropic"])
    confirm_paid_fallback: bool = False
    providers: LLMProvidersConfig = Field(default_factory=LLMProvidersConfig)


class SimpleMemConfig(BaseModel):
    storage_dir: str = "~/.simai/data/memory"
    llm_provider: str = "openai"
    embedding_model: str = "Qwen/Qwen3-Embedding-0.6B"
    modality: Literal["text", "omni"] = "text"
    compression_every: int = 20
    retention_days: int = 90


class MemoryProvidersConfig(BaseModel):
    simplemem: SimpleMemConfig = Field(default_factory=SimpleMemConfig)


class MemoryConfig(BaseModel):
    provider: Literal["simplemem", "mem0", "supermemory", "none"] = "simplemem"
    share_household: bool = False
    providers: MemoryProvidersConfig = Field(default_factory=MemoryProvidersConfig)


AutonomyLevel = Literal["off", "observe", "suggest", "semi", "full"]


class AgentConfig(BaseModel):
    autonomy: AutonomyLevel = "suggest"
    persist_runtime_changes: bool = True
    blocked_tools: list[str] = Field(default_factory=list)


class NetworkConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8765
    allow_remote: bool = False


class LoggingConfig(BaseModel):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    file: str = "~/.simai/sidecar.log"
    rotation_mb: int = 10
    keep_files: int = 5
    audit_tools: bool = True


class SidecarConfig(BaseModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    network: NetworkConfig = Field(default_factory=NetworkConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


def load_config() -> SidecarConfig:
    home = get_simai_home()
    home.mkdir(parents=True, exist_ok=True)
    path = home / "sidecar.toml"
    if not path.exists():
        path.write_text(DEFAULT_CONFIG_TOML)
    try:
        data = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"failed to parse {path}: {e}", hint="run `simai-sidecar init` to regenerate") from e
    try:
        return SidecarConfig.model_validate(data)
    except ValidationError as e:
        raise ConfigError(f"invalid config in {path}:\n{e}", hint="check the spec at docs/init.md §10") from e
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_config.py -v
```
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/config.py tests/sidecar/test_config.py
git commit -m "feat(sidecar): pydantic config loader with TOML defaults"
```

### Task 1.3: Auth token & port file helpers

**Files:**
- Create: `src/simai_sidecar/auth.py`
- Test: `tests/sidecar/test_auth.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_auth.py`:
```python
from pathlib import Path

import pytest

from simai_sidecar.auth import generate_token, read_token, verify_token, write_port, read_port
from simai_sidecar.errors import AuthError


def test_generate_token_writes_file_with_restricted_perms(tmp_simai_home: Path):
    token = generate_token()
    path = tmp_simai_home / "token"
    assert path.exists()
    assert path.read_text().strip() == token
    assert len(token) >= 32
    # POSIX-only permission check; Windows skipped automatically by Path.stat behavior
    import os, stat
    if os.name == "posix":
        mode = stat.S_IMODE(path.stat().st_mode)
        assert mode == 0o600


def test_read_token_round_trip(tmp_simai_home: Path):
    token = generate_token()
    assert read_token() == token


def test_read_token_missing_raises(tmp_simai_home: Path):
    with pytest.raises(AuthError):
        read_token()


def test_verify_token_constant_time_compare():
    assert verify_token("abc", "abc") is True
    assert verify_token("abc", "abd") is False
    assert verify_token("abc", "") is False


def test_port_round_trip(tmp_simai_home: Path):
    write_port(8770)
    assert read_port() == 8770
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_auth.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/auth.py`:
```python
"""Local-only shared-secret authentication for the .ts4script ↔ sidecar link."""
from __future__ import annotations

import hmac
import os
import secrets
from pathlib import Path

from .config import get_simai_home
from .errors import AuthError

TOKEN_FILE = "token"
PORT_FILE = "port"


def _token_path() -> Path:
    return get_simai_home() / TOKEN_FILE


def _port_path() -> Path:
    return get_simai_home() / PORT_FILE


def generate_token() -> str:
    """Generate a 32-byte URL-safe token, write to ~/.simai/token, return the value."""
    home = get_simai_home()
    home.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    path = _token_path()
    path.write_text(token)
    if os.name == "posix":
        path.chmod(0o600)
    return token


def read_token() -> str:
    path = _token_path()
    if not path.exists():
        raise AuthError(
            f"no token at {path}",
            hint="run `simai-sidecar init` to generate one",
        )
    return path.read_text().strip()


def verify_token(provided: str, expected: str) -> bool:
    """Constant-time comparison."""
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def write_port(port: int) -> None:
    _port_path().write_text(str(port))


def read_port() -> int:
    return int(_port_path().read_text().strip())
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_auth.py -v
```
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/auth.py tests/sidecar/test_auth.py
git commit -m "feat(sidecar): local token + port-file helpers"
```

### Task 1.4: Logging setup

**Files:**
- Create: `src/simai_sidecar/observability/__init__.py`
- Create: `src/simai_sidecar/observability/logging.py`
- Test: `tests/sidecar/test_logging.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_logging.py`:
```python
import logging
from pathlib import Path

from simai_sidecar.config import LoggingConfig
from simai_sidecar.observability.logging import configure_logging


def test_configure_logging_writes_to_file(tmp_simai_home: Path):
    log_path = tmp_simai_home / "sidecar.log"
    cfg = LoggingConfig(level="INFO", file=str(log_path), rotation_mb=1, keep_files=2)
    configure_logging(cfg)
    logging.getLogger("simai_sidecar.test").info("hello world")
    for h in logging.getLogger().handlers:
        h.flush()
    assert log_path.exists()
    assert "hello world" in log_path.read_text()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_logging.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/observability/__init__.py`: empty file.

`src/simai_sidecar/observability/logging.py`:
```python
"""Logging configuration: rotating file + stdout."""
from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

from ..config import LoggingConfig


def configure_logging(cfg: LoggingConfig) -> None:
    root = logging.getLogger()
    root.setLevel(cfg.level)
    # Wipe existing handlers so tests can reconfigure cleanly.
    for h in list(root.handlers):
        root.removeHandler(h)

    fmt = logging.Formatter(
        "%(asctime)s %(levelname)-5s %(name)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
    )
    fmt.converter = __import__("time").gmtime

    log_path = Path(cfg.file).expanduser()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        log_path,
        maxBytes=cfg.rotation_mb * 1024 * 1024,
        backupCount=cfg.keep_files,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(fmt)
    root.addHandler(stream_handler)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_logging.py -v
```
Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/observability/ tests/sidecar/test_logging.py
git commit -m "feat(sidecar): rotating-file + stdout logging"
```

### Task 1.5: FastAPI server with `/v1/health` and auth middleware

**Files:**
- Create: `src/simai_sidecar/server.py`
- Test: `tests/sidecar/test_server.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_server.py`:
```python
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.server import build_app


@pytest.fixture
def client(tmp_simai_home: Path):
    token = generate_token()
    app = build_app()
    return TestClient(app), token


def test_health_no_auth_required(client):
    c, _ = client
    r = c.get("/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert "version" in body
    assert "uptime_s" in body


def test_protected_endpoint_requires_token(client):
    c, _ = client
    r = c.post("/v1/reset", json={"sim_id": "1", "save_id": "s", "scope": "session"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "AUTH_TOKEN_MISMATCH"


def test_protected_endpoint_accepts_valid_token(client):
    c, token = client
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={"X-SimAI-Token": token},
    )
    # /v1/reset is stubbed at this phase — accept 200 or 501
    assert r.status_code in (200, 501)


def test_protected_endpoint_rejects_wrong_token(client):
    c, _ = client
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={"X-SimAI-Token": "not-the-real-token"},
    )
    assert r.status_code == 401
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_server.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/server.py`:
```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_server.py -v
```
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/server.py tests/sidecar/test_server.py
git commit -m "feat(sidecar): FastAPI app, /v1/health, token auth, error envelope"
```

### Task 1.6: Port discovery (8765 → 8775 fallback)

**Files:**
- Create: `src/simai_sidecar/net.py`
- Test: `tests/sidecar/test_net.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_net.py`:
```python
import socket

import pytest

from simai_sidecar.net import find_available_port


def test_find_returns_preferred_when_free():
    # Pick a high random port that's almost certainly free
    port = find_available_port(54321, max_tries=1)
    assert port == 54321


def test_find_walks_upward_when_preferred_taken():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    busy = s.getsockname()[1]
    try:
        port = find_available_port(busy, max_tries=10)
        assert port != busy
        assert busy < port <= busy + 10
    finally:
        s.close()


def test_find_raises_when_all_taken():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    busy = s.getsockname()[1]
    try:
        with pytest.raises(OSError):
            find_available_port(busy, max_tries=1)
    finally:
        s.close()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_net.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/net.py`:
```python
"""Network helpers — port discovery."""
from __future__ import annotations

import socket


def find_available_port(preferred: int, max_tries: int = 11, host: str = "127.0.0.1") -> int:
    """Return the lowest free port in [preferred, preferred+max_tries). Raises OSError if none free."""
    for port in range(preferred, preferred + max_tries):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind((host, port))
        except OSError:
            continue
        finally:
            s.close()
        return port
    raise OSError(f"no available port in [{preferred}, {preferred + max_tries})")
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_net.py -v
```
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/net.py tests/sidecar/test_net.py
git commit -m "feat(sidecar): port discovery with auto-fallback"
```

### Task 1.7: CLI — `simai-sidecar init` and `simai-sidecar run`

**Files:**
- Create: `src/simai_sidecar/cli.py`
- Create: `src/simai_sidecar/__main__.py`
- Test: `tests/sidecar/test_cli.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_cli.py`:
```python
from pathlib import Path

import pytest

from simai_sidecar.cli import cmd_init


def test_cmd_init_writes_token_and_config(tmp_simai_home: Path, capsys):
    rc = cmd_init([])
    assert rc == 0
    assert (tmp_simai_home / "token").exists()
    assert (tmp_simai_home / "sidecar.toml").exists()
    out = capsys.readouterr().out
    assert "token" in out
    assert "sidecar.toml" in out


def test_cmd_init_idempotent_does_not_clobber_token(tmp_simai_home: Path):
    cmd_init([])
    first = (tmp_simai_home / "token").read_text()
    cmd_init([])
    second = (tmp_simai_home / "token").read_text()
    assert first == second   # init is idempotent


def test_cmd_init_force_regenerates_token(tmp_simai_home: Path):
    cmd_init([])
    first = (tmp_simai_home / "token").read_text()
    cmd_init(["--force"])
    second = (tmp_simai_home / "token").read_text()
    assert first != second
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_cli.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/cli.py`:
```python
"""Console-script entry points for the simai-sidecar command."""
from __future__ import annotations

import argparse
import logging
import sys

from .auth import generate_token, write_port
from .config import get_simai_home, load_config
from .errors import SimAIError
from .net import find_available_port
from .observability.logging import configure_logging

log = logging.getLogger(__name__)


def cmd_init(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar init")
    parser.add_argument("--force", action="store_true", help="regenerate the token even if one exists")
    args = parser.parse_args(argv)

    home = get_simai_home()
    home.mkdir(parents=True, exist_ok=True)

    cfg = load_config()  # writes default sidecar.toml if missing

    token_path = home / "token"
    if token_path.exists() and not args.force:
        token_action = "kept existing"
    else:
        generate_token()
        token_action = "generated new"

    print(f"SimAI sidecar initialized.")
    print(f"  config:   {home / 'sidecar.toml'}")
    print(f"  token:    {token_path}  ({token_action})")
    print(f"  llm:      chain={cfg.llm.chain}")
    print(f"  memory:   {cfg.memory.provider}")
    print(f"  autonomy: {cfg.agent.autonomy}")
    print()
    print("Next: `simai-sidecar run`")
    return 0


def cmd_run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar run")
    parser.parse_args(argv)

    cfg = load_config()
    configure_logging(cfg.logging)

    # Resolve port (preferred, fall back upward)
    port = find_available_port(cfg.network.port, max_tries=11, host=cfg.network.host)
    write_port(port)

    if cfg.network.host != "127.0.0.1" and not cfg.network.allow_remote:
        log.warning(
            "[network].host=%s requires [network].allow_remote=true; refusing non-loopback bind",
            cfg.network.host,
        )
        return 2

    print("SimAI sidecar")
    print(f"  bound:    http://{cfg.network.host}:{port}")
    print(f"  token:    {get_simai_home() / 'token'}")
    print(f"  llm:      chain={cfg.llm.chain}")
    print(f"  memory:   {cfg.memory.provider}")
    print(f"  autonomy: {cfg.agent.autonomy}")
    print("ready ✓")

    import uvicorn  # local import keeps `init` fast

    from .server import build_app

    uvicorn.run(build_app(), host=cfg.network.host, port=port, log_config=None)
    return 0


def cmd_doctor(argv: list[str]) -> int:
    """Stub — implemented in Phase 8."""
    print("simai-sidecar doctor: not yet implemented (Phase 8)")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        argv = ["--help"]

    parser = argparse.ArgumentParser(prog="simai-sidecar")
    parser.add_argument("subcommand", choices=["init", "run", "doctor"])
    args, rest = parser.parse_known_args(argv)

    try:
        if args.subcommand == "init":
            return cmd_init(rest)
        if args.subcommand == "run":
            return cmd_run(rest)
        if args.subcommand == "doctor":
            return cmd_doctor(rest)
    except SimAIError as e:
        print(f"error: {e}", file=sys.stderr)
        if e.hint:
            print(f"hint:  {e.hint}", file=sys.stderr)
        return 1
    return 0
```

`src/simai_sidecar/__main__.py`:
```python
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_cli.py -v
```
Expected: 3 passed.

- [ ] **Step 5: End-to-end smoke test**

```bash
SIMAI_HOME=/tmp/simai_e2e uv run simai-sidecar init
ls /tmp/simai_e2e
```
Expected: `port` is absent (only `init` ran), but `token` and `sidecar.toml` exist.

```bash
SIMAI_HOME=/tmp/simai_e2e uv run simai-sidecar run &
SIDECAR_PID=$!
sleep 2
curl -s http://127.0.0.1:8765/v1/health
echo
TOKEN=$(cat /tmp/simai_e2e/token)
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8765/v1/reset \
  -H "Content-Type: application/json" \
  -H "X-SimAI-Token: $TOKEN" \
  -d '{"sim_id":"1","save_id":"s","scope":"session"}'
kill $SIDECAR_PID
rm -rf /tmp/simai_e2e
```
Expected: health returns `{"ok":true,...}`; reset returns `501` (stub status). No token → 401.

- [ ] **Step 6: Commit**

```bash
git add src/simai_sidecar/cli.py src/simai_sidecar/__main__.py tests/sidecar/test_cli.py
git commit -m "feat(sidecar): simai-sidecar init/run CLI commands"
```

### Phase 1 Checkpoint

```bash
uv run pytest tests/sidecar -v
git log --oneline -10
```

Expected: all phase-1 tests pass; commit history shows ~7 commits since the prototype snapshot.

**Reviewable artifact:** the sidecar boots, `/v1/health` works without auth, `/v1/reset` is auth-gated and stubbed. Stop here for review.

---


---

> **Next:** [Phase 2 — LLM Provider Chain](2026-04-25-simai-sidecar-v1-phase-2-llm.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
