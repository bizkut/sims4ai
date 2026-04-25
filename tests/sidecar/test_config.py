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
