"""Shared pytest fixtures for SimAI sidecar tests."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest


@pytest.fixture
def tmp_simai_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Redirect ~/.simai to a temp dir for the duration of one test."""
    home = tmp_path / ".simai"
    home.mkdir()
    monkeypatch.setenv("SIMAI_HOME", str(home))
    yield home
