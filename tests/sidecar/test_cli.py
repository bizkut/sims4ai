from pathlib import Path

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
    assert tmp_simai_home.exists()
    cmd_init([])
    first = (tmp_simai_home / "token").read_text()
    cmd_init([])
    second = (tmp_simai_home / "token").read_text()
    assert first == second   # init is idempotent


def test_cmd_init_force_regenerates_token(tmp_simai_home: Path):
    assert tmp_simai_home.exists()
    cmd_init([])
    first = (tmp_simai_home / "token").read_text()
    cmd_init(["--force"])
    second = (tmp_simai_home / "token").read_text()
    assert first != second
