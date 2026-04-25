# SimAI Sidecar v1 — Phase 0: Project Setup

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** _(start)_ · **Next:** [Phase 1 — Sidecar Shell, Config, Auth, CLI](2026-04-25-simai-sidecar-v1-phase-1-shell.md)

## Phase 0 — Project Setup

**Goal:** Restructure the repo into a publishable `simai-sidecar` package with dev tooling. No runtime code yet.

**Checkpoint:** `uv sync` resolves; `uv run pytest -v` shows zero tests collected without errors; `uv run ruff check .` passes.

### Task 0.1: Replace placeholder `pyproject.toml` with a real sidecar project

**Files:**
- Modify: `/home/ubuntu/simsai/pyproject.toml` (full rewrite)
- Delete: `/home/ubuntu/simsai/main.py` (uv-init cruft, unused)

- [ ] **Step 1: Verify current state**

```bash
cd /home/ubuntu/simsai && cat pyproject.toml && cat main.py
```
Expected: a stub `simsai` project with empty deps and a `print("Hello from simsai!")` main.

- [ ] **Step 2: Rewrite pyproject.toml**

Replace the entire file with:

```toml
[project]
name = "simai-sidecar"
version = "0.1.0"
description = "Host-side agent sidecar for the SimAI Sims 4 mod"
readme = "README.md"
requires-python = ">=3.12"
license = { text = "MIT" }
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.32",
    "pydantic>=2.9",
    "pydantic-settings>=2.6",
    "httpx>=0.27",
    "anthropic>=0.39",
    "langgraph>=0.2.50",
    "tomli-w>=1.0",
    "platformdirs>=4.3",
]

[project.optional-dependencies]
simplemem = ["simplemem>=0.1"]
mem0 = ["mem0ai>=0.1.50"]

[project.scripts]
simai-sidecar = "simai_sidecar.cli:main"

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.24",
    "pytest-httpx>=0.34",
    "ruff>=0.7",
    "mypy>=1.13",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/simai_sidecar"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = "-ra --strict-markers"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "N", "RUF"]
ignore = ["E501"]   # handled by formatter

[tool.mypy]
python_version = "3.12"
strict = true
files = ["src/simai_sidecar"]
```

- [ ] **Step 3: Delete `main.py`**

```bash
rm /home/ubuntu/simsai/main.py
```

- [ ] **Step 4: Add `.gitignore` entries that don't already exist**

Read the current `.gitignore`:
```bash
cat /home/ubuntu/simsai/.gitignore
```

Append (only the lines not already present):
```
.pytest_cache/
.ruff_cache/
.mypy_cache/
.simai/
*.ts4script
```

Write the file with the existing content plus these lines.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml .gitignore && git rm main.py 2>/dev/null || rm main.py
git add pyproject.toml .gitignore
git commit -m "chore: bootstrap simai-sidecar package structure"
```

> Note: `git rm` only works if the file is tracked. Since the repo has no commits yet, `rm` is fine. The next task will make the initial commit anyway.

### Task 0.2: Create the sidecar package skeleton

**Files:**
- Create: `/home/ubuntu/simsai/src/simai_sidecar/__init__.py`
- Create: `/home/ubuntu/simsai/tests/__init__.py`
- Create: `/home/ubuntu/simsai/tests/sidecar/__init__.py`
- Create: `/home/ubuntu/simsai/tests/conftest.py`

- [ ] **Step 1: Create the package init**

`src/simai_sidecar/__init__.py`:
```python
"""SimAI host-side agent sidecar."""

__version__ = "0.1.0"
```

- [ ] **Step 2: Create empty test init files**

`tests/__init__.py` and `tests/sidecar/__init__.py` — both empty files (use `touch` or write empty content).

- [ ] **Step 3: Create `tests/conftest.py`**

```python
"""Shared pytest fixtures for SimAI sidecar tests."""
from __future__ import annotations

import os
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
```

- [ ] **Step 4: Sync deps and verify pytest collects nothing**

```bash
cd /home/ubuntu/simsai && uv sync
uv run pytest -v
```

Expected: `no tests ran in 0.00s` (or similar); exit code 0.

- [ ] **Step 5: Verify ruff passes on the empty package**

```bash
uv run ruff check .
```

Expected: `All checks passed!`

- [ ] **Step 6: Commit**

```bash
git add src/ tests/ pyproject.toml uv.lock
git commit -m "chore: add empty simai_sidecar package and pytest scaffolding"
```

> If `uv.lock` exists, include it. If `uv sync` produced one, that's what we want committed.

### Task 0.3: Add the existing repo files to git

The repo has untracked `README.md`, `docs/`, `sims4_ai_mod/`, `.python-version` from the original prototype. Get them into the initial-state commit so subsequent diffs are meaningful.

**Files:** all currently-untracked files except `main.py` (already deleted) and build artifacts.

- [ ] **Step 1: Inspect untracked files**

```bash
cd /home/ubuntu/simsai && git status --short
```

- [ ] **Step 2: Stage and commit the prototype**

```bash
git add README.md docs/ sims4_ai_mod/ .python-version
git commit -m "chore: snapshot v0.1 prototype and TRD"
```

Expected: commit succeeds; `git log --oneline` shows three commits (pyproject, package skeleton, prototype snapshot).

---


---

> **Next:** [Phase 1 — Sidecar Shell, Config, Auth, CLI](2026-04-25-simai-sidecar-v1-phase-1-shell.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
