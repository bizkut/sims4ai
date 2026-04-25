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
llm_provider      = "ollama"
embedding_model   = "nomic-embed-text"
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
    llm_provider: str = "ollama"
    embedding_model: str = "nomic-embed-text"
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
