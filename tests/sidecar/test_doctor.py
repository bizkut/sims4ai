from pathlib import Path

from simai_sidecar.cli import cmd_doctor, find_mods_folder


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


def test_find_mods_folder_env_override_wins(tmp_path, monkeypatch):
    target = tmp_path / "custom_mods"
    target.mkdir()
    monkeypatch.setenv("SIMAI_MODS_DIR", str(target))
    found, _candidates = find_mods_folder()
    assert found == target


def test_find_mods_folder_env_override_nonexistent_returns_none(tmp_path, monkeypatch):
    monkeypatch.setenv("SIMAI_MODS_DIR", str(tmp_path / "does-not-exist"))
    found, candidates = find_mods_folder()
    assert found is None
    # The env-pointed path should appear in candidates so the user can see it
    assert any("does-not-exist" in str(c) for c in candidates)


def test_find_mods_folder_wsl_searches_mnt_c_users(tmp_path, monkeypatch):
    # Simulate a WSL2 layout: /mnt/c/Users/<u>/Documents/.../Mods AND
    # the OneDrive-redirected variant.
    fake_root = tmp_path / "fake_wsl"
    user_a = fake_root / "mnt" / "c" / "Users" / "alice"
    user_b = fake_root / "mnt" / "c" / "Users" / "bob"
    expected = user_b / "OneDrive" / "Documents" / "Electronic Arts" / "The Sims 4" / "Mods"
    expected.mkdir(parents=True)
    (user_a / "Documents").mkdir(parents=True)  # has no Mods
    monkeypatch.delenv("SIMAI_MODS_DIR", raising=False)
    found, _candidates = find_mods_folder(_wsl=True, _wsl_users_root=fake_root / "mnt" / "c" / "Users")
    assert found == expected


def test_find_mods_folder_native_linux_default(tmp_path, monkeypatch):
    fake_home = tmp_path / "home" / "alice"
    mods = fake_home / "Documents" / "Electronic Arts" / "The Sims 4" / "Mods"
    mods.mkdir(parents=True)
    monkeypatch.delenv("SIMAI_MODS_DIR", raising=False)
    monkeypatch.setenv("HOME", str(fake_home))
    found, _candidates = find_mods_folder(_wsl=False)
    assert found == mods
