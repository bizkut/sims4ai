"""
build.py — Package the mod into a .ts4script file for The Sims 4.

Sims 4 ships its own Python 3.7 interpreter and its script-mod loader expects
.pyc files produced by Python 3.7. Modern Sims 4 (1.108+) no longer
auto-compiles .py source at startup — shipping raw source results in a silent
load skip. So this script:

  1. Locates a Python 3.7 interpreter (Windows-side install, WSL-side, etc.).
  2. Compiles each .py module under sims4_ai_mod/ai_sim_mod/ to a Python-3.7
     .pyc using py_compile.
  3. Packages those .pyc files into SimAI.ts4script with the legacy layout
     (module.pyc next to where module.py would have been, NOT in __pycache__).

Run from WSL or Windows:
    python build.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

MOD_NAME = "SimAI"
SOURCE_DIR = Path(__file__).parent / "ai_sim_mod"
OUTPUT_FILE = Path(__file__).parent / f"{MOD_NAME}.ts4script"

# Standard Windows Python 3.7 install locations (visible from WSL via /mnt/c).
PY37_CANDIDATES_WIN = [
    "/mnt/c/Python37/python.exe",
    "/mnt/c/Program Files/Python37/python.exe",
    "/mnt/c/Program Files (x86)/Python37/python.exe",
]
# Per-user Windows install (LOCALAPPDATA pattern).
PY37_CANDIDATES_WIN_USER = [
    "/mnt/c/Users/{user}/AppData/Local/Programs/Python/Python37/python.exe",
    "/mnt/c/Users/{user}/AppData/Local/Programs/Python/Python37-32/python.exe",
]


def is_python37(python_path: str) -> bool:
    """Return True only when the candidate can run and reports Python 3.7."""
    try:
        out = subprocess.run([python_path, "--version"], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    version = (out.stdout or out.stderr).strip()
    return "Python 3.7" in version


def find_python37() -> str:
    """Return path to a Python 3.7 interpreter, or raise."""
    # 1. Explicit override via env var
    env = os.environ.get("PYTHON37")
    if env and Path(env).exists() and is_python37(env):
        return env

    # 2. pyenv installs. Prefer real interpreter paths over shims, because
    # `python3.7` shims can fail when the repo-local version is pinned to 3.12.
    pyenv_root = Path(os.environ.get("PYENV_ROOT", Path.home() / ".pyenv")).expanduser()
    for cand in sorted(pyenv_root.glob("versions/3.7*/bin/python3.7")):
        if is_python37(str(cand)):
            return str(cand)

    # 3. Native Linux/macOS python3.7 on PATH
    for cand in ("python3.7", "python37"):
        path = shutil.which(cand)
        if path and is_python37(path):
            return path

    # 4. Windows install paths visible from WSL
    candidates = list(PY37_CANDIDATES_WIN)
    if Path("/mnt/c/Users").is_dir():
        for user_dir in Path("/mnt/c/Users").iterdir():
            if user_dir.name in {"Default", "Default User", "Public", "All Users", "WsiAccount"}:
                continue
            for tmpl in PY37_CANDIDATES_WIN_USER:
                candidates.append(tmpl.format(user=user_dir.name))
    for cand in candidates:
        if Path(cand).exists() and is_python37(cand):
            return cand

    raise RuntimeError(
        "Python 3.7 not found. Sims 4 uses Python 3.7 bytecode and the build script\n"
        "needs that exact version to produce loadable .pyc files.\n"
        "Install from https://www.python.org/downloads/release/python-3717/\n"
        "(check 'Add Python 3.7 to PATH'), or set PYTHON37=<absolute-path-to-python.exe>."
    )


def verify_py37(python_path: str) -> None:
    out = subprocess.run([python_path, "--version"], capture_output=True, text=True, check=True)
    version = (out.stdout or out.stderr).strip()
    if "3.7" not in version:
        raise RuntimeError(f"{python_path} reports {version!r}; expected Python 3.7")
    print(f"  using: {python_path}  ({version})")


def compile_to_pyc(python_path: str, source_dir: Path, work_dir: Path) -> list[tuple[Path, str]]:
    """Compile every .py under source_dir to a legacy-layout .pyc in work_dir.

    Returns a list of (compiled_pyc_path, archive_path) pairs.

    archive_path is the path INSIDE the .ts4script zip — it mirrors the .py's
    relative path under source_dir's *parent*, with the .py extension changed
    to .pyc. This keeps the package structure (`ai_sim_mod/main.pyc`).
    """
    pairs: list[tuple[Path, str]] = []
    src_root = source_dir.parent  # so 'ai_sim_mod/main.py' → 'ai_sim_mod/main.pyc'
    for py in sorted(source_dir.rglob("*.py")):
        rel = py.relative_to(src_root)
        out_pyc = work_dir / rel.with_suffix(".pyc")
        out_pyc.parent.mkdir(parents=True, exist_ok=True)
        # py_compile.compile(file, cfile, doraise=True)  -- legacy layout (no __pycache__)
        cmd = [
            python_path,
            "-c",
            (
                "import py_compile, sys; "
                "py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)"
            ),
            str(_winpath(py)),
            str(_winpath(out_pyc)),
        ]
        subprocess.run(cmd, check=True)
        pairs.append((out_pyc, rel.with_suffix(".pyc").as_posix()))
        print(f"  compiled: {rel.as_posix()}")
    return pairs


def _winpath(p: Path) -> Path:
    """If running on WSL but invoking a Windows-side Python, rewrite /mnt/<drive>/...
    to <DRIVE>:\\... so the Windows binary can find the file."""
    s = str(p)
    if s.startswith("/mnt/") and len(s) > 6 and s[6] == "/":
        drive = s[5].upper()
        return Path(f"{drive}:\\" + s[7:].replace("/", "\\"))
    return p


def package(pyc_pairs: list[tuple[Path, str]]) -> None:
    if OUTPUT_FILE.exists():
        OUTPUT_FILE.unlink()
        print(f"  removed old {OUTPUT_FILE.name}")
    with zipfile.ZipFile(OUTPUT_FILE, "w", zipfile.ZIP_DEFLATED) as zf:
        for fs_path, arc_path in pyc_pairs:
            zf.write(fs_path, arc_path)
    print(f"\n[ok] Built {OUTPUT_FILE.name} ({len(pyc_pairs)} compiled files)")


def main() -> int:
    print("Locating Python 3.7...")
    py37 = find_python37()
    verify_py37(py37)

    print(f"\nCompiling {SOURCE_DIR.name}/ to .pyc...")
    with tempfile.TemporaryDirectory(prefix="simai-build-") as tmp:
        pairs = compile_to_pyc(py37, SOURCE_DIR, Path(tmp))
        if not pairs:
            print("[err] no .py files found under", SOURCE_DIR)
            return 1
        package(pairs)

    print("\nNext steps:")
    print(f"  1. Copy {OUTPUT_FILE.name} to your Sims 4 Mods folder")
    print("     (or run `make install-mod` from the repo root).")
    print("  2. Restart The Sims 4 fully (script mods only attach at launch).")
    print("  3. In-game: Ctrl+Shift+C → type: ai.help")
    return 0


if __name__ == "__main__":
    sys.exit(main())
