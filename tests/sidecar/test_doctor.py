from pathlib import Path

from simai_sidecar.cli import cmd_doctor


def test_doctor_runs_and_returns_zero(tmp_simai_home: Path, capsys, monkeypatch):
    assert tmp_simai_home.exists()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    rc = cmd_doctor([])
    out = capsys.readouterr().out
    assert "Python:" in out
    assert "SIMAI_HOME:" in out
    assert "config:" in out
    # Doctor returns 0 even if some checks fail; it just reports.
    assert rc == 0


def test_doctor_reports_when_token_missing(tmp_simai_home: Path, capsys):
    assert tmp_simai_home.exists()
    cmd_doctor([])
    out = capsys.readouterr().out
    assert "token" in out.lower()
