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


def test_remove_port_file_helper(tmp_simai_home: Path):
    from simai_sidecar.cli import _remove_port_file
    p = tmp_simai_home / "port"
    p.write_text("8765")
    assert p.exists()
    _remove_port_file()
    assert not p.exists()


def test_remove_port_file_helper_tolerates_missing(tmp_simai_home: Path):
    assert tmp_simai_home.exists()
    from simai_sidecar.cli import _remove_port_file
    # Should not raise even when the file doesn't exist
    _remove_port_file()
