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


def test_cmd_logs_prints_runtime_log_when_present(tmp_simai_home: Path, capsys):
    log_path = tmp_simai_home / "sidecar.log"
    log_path.write_text("line1\nline2\nline3\n")
    from simai_sidecar.cli import cmd_logs
    rc = cmd_logs([])
    out = capsys.readouterr().out
    assert "line1" in out
    assert "line3" in out
    assert rc == 0


def test_cmd_logs_tools_prints_audit(tmp_simai_home: Path, capsys):
    audit_path = tmp_simai_home / "audit.jsonl"
    audit_path.write_text('{"tool":"get_needs","ts":1}\n{"tool":"propose_action","ts":2}\n')
    from simai_sidecar.cli import cmd_logs
    rc = cmd_logs(["--tools"])
    out = capsys.readouterr().out
    assert "get_needs" in out
    assert "propose_action" in out
    assert rc == 0


def test_cmd_logs_handles_missing_file(tmp_simai_home: Path, capsys):
    assert tmp_simai_home.exists()
    from simai_sidecar.cli import cmd_logs
    rc = cmd_logs([])
    out = capsys.readouterr().out
    assert "no" in out.lower() and "log" in out.lower()
    assert rc == 0
