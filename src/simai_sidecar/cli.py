"""Console-script entry points for the simai-sidecar command."""
from __future__ import annotations

import argparse
import atexit
import logging
import os
import signal
import sys
from pathlib import Path

from .auth import generate_token, write_port
from .config import get_simai_home, load_config
from .errors import SimAIError
from .net import find_available_port
from .observability.logging import configure_logging

log = logging.getLogger(__name__)


_SIMS4_SUBPATH = Path("Documents") / "Electronic Arts" / "The Sims 4" / "Mods"
_ONEDRIVE_SUBPATH = Path("OneDrive") / "Documents" / "Electronic Arts" / "The Sims 4" / "Mods"


def _is_wsl() -> bool:
    """True iff running under WSL (any version)."""
    try:
        rel = Path("/proc/sys/kernel/osrelease").read_text().lower()
    except OSError:
        return False
    return "microsoft" in rel or "wsl" in rel


def find_mods_folder(
    *,
    _wsl: bool | None = None,
    _wsl_users_root: Path | None = None,
) -> tuple[Path | None, list[Path]]:
    """Locate the The Sims 4 Mods directory across native + WSL setups.

    Resolution order:
      1. $SIMAI_MODS_DIR (literal path; must exist to count as "found").
      2. WSL: walk /mnt/c/Users/*/{Documents,OneDrive/Documents}/.../Mods.
      3. Native: ~/Documents/.../Mods and ~/OneDrive/Documents/.../Mods.

    Returns (found_path, candidates_inspected). When found_path is None the
    caller can show the full candidate list to help the user diagnose.
    """
    candidates: list[Path] = []

    env_override = os.environ.get("SIMAI_MODS_DIR")
    if env_override:
        p = Path(env_override).expanduser()
        candidates.append(p)
        # Env override is authoritative — do not fall back to auto-detection.
        return (p if p.is_dir() else None), candidates

    is_wsl = _is_wsl() if _wsl is None else _wsl
    if is_wsl:
        users_root = _wsl_users_root if _wsl_users_root is not None else Path("/mnt/c/Users")
        if users_root.is_dir():
            for user_dir in sorted(users_root.iterdir()):
                if not user_dir.is_dir() or user_dir.name in {"Default", "Default User", "Public", "All Users", "WsiAccount"}:
                    continue
                # OneDrive-redirected first (more common on modern Windows)
                for sub in (_ONEDRIVE_SUBPATH, _SIMS4_SUBPATH):
                    cand = user_dir / sub
                    candidates.append(cand)
                    if cand.is_dir():
                        return cand, candidates

    # Native fallback (also runs after WSL search if nothing matched)
    home = Path.home()
    for sub in (_SIMS4_SUBPATH, _ONEDRIVE_SUBPATH):
        cand = home / sub
        candidates.append(cand)
        if cand.is_dir():
            return cand, candidates

    return None, candidates


def cmd_init(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar init")
    parser.add_argument("--force", action="store_true", help="regenerate the token even if one exists")
    args = parser.parse_args(argv)

    home = get_simai_home()
    home.mkdir(parents=True, exist_ok=True)

    cfg = load_config()  # writes default sidecar.toml if missing

    token_path = home / "token"
    if token_path.exists() and not args.force:
        token_action = "kept existing"
    else:
        generate_token()
        token_action = "generated new"

    print("SimAI sidecar initialized.")
    print(f"  config:   {home / 'sidecar.toml'}")
    print(f"  token:    {token_path}  ({token_action})")
    print(f"  llm:      chain={cfg.llm.chain}")
    print(f"  memory:   {cfg.memory.provider}")
    print(f"  autonomy: {cfg.agent.autonomy}")
    print()
    print("Next: `simai-sidecar run`")
    return 0


def _remove_port_file() -> None:
    """Best-effort cleanup of ~/.simai/port on sidecar shutdown."""
    path = get_simai_home() / "port"
    try:
        if path.exists():
            path.unlink()
    except OSError:
        # Don't fail shutdown over a stale file we can't remove.
        pass


def cmd_run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar run")
    parser.parse_args(argv)

    cfg = load_config()
    configure_logging(cfg.logging)

    # Resolve port (preferred, fall back upward)
    port = find_available_port(cfg.network.port, max_tries=11, host=cfg.network.host)
    write_port(port)

    atexit.register(_remove_port_file)
    # SIGTERM is the polite kill signal (e.g. from systemd, docker stop).
    # SIGINT (Ctrl+C) raises KeyboardInterrupt → uvicorn shuts down cleanly →
    # atexit fires. SIGTERM doesn't, so handle it explicitly.
    from typing import Any
    def _on_sigterm(_signum: Any, _frame: Any) -> None:
        _remove_port_file()
        raise SystemExit(0)
    try:
        signal.signal(signal.SIGTERM, _on_sigterm)
    except (ValueError, AttributeError):
        # Some platforms / threading contexts can't set signal handlers.
        pass

    if cfg.network.host != "127.0.0.1" and not cfg.network.allow_remote:
        log.warning(
            "[network].host=%s requires [network].allow_remote=true; refusing non-loopback bind",
            cfg.network.host,
        )
        return 2

    print("SimAI sidecar")
    print(f"  bound:    http://{cfg.network.host}:{port}")
    print(f"  token:    {get_simai_home() / 'token'}")
    print(f"  llm:      chain={cfg.llm.chain}")
    print(f"  memory:   {cfg.memory.provider}")
    print(f"  autonomy: {cfg.agent.autonomy}")
    print("ready ✓")

    import uvicorn  # local import keeps `init` fast

    from .server import build_app

    uvicorn.run(build_app(), host=cfg.network.host, port=port, log_config=None)
    return 0


def cmd_doctor(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar doctor")
    parser.parse_args(argv)

    import platform
    import socket
    import sys as _sys

    print("SimAI sidecar - doctor")
    print("-" * 40)
    print(f"Python:       {platform.python_version()} ({_sys.executable})")
    home = get_simai_home()
    print(f"SIMAI_HOME:   {home}")

    cfg_path = home / "sidecar.toml"
    print(f"config:       {cfg_path} ({'exists' if cfg_path.exists() else 'MISSING'})")
    token_path = home / "token"
    print(f"token:        {token_path} ({'exists' if token_path.exists() else 'MISSING - run `simai-sidecar init`'})")
    if token_path.exists():
        import os
        import stat
        if os.name == "posix":
            mode = stat.S_IMODE(token_path.stat().st_mode)
            print(f"  perms:      0o{mode:o} {'(ok)' if mode == 0o600 else '(WARNING: not 0600)'}")

    try:
        cfg = load_config()
        print(f"chain:        {cfg.llm.chain}")
        print(f"memory:       {cfg.memory.provider}")
        print(f"autonomy:     {cfg.agent.autonomy}")
    except Exception as e:
        print(f"config load:  FAILED - {e}")
        return 0

    # Port check
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", cfg.network.port))
        port_status = "free"
    except OSError:
        port_status = "in use (will fall back upward)"
    finally:
        s.close()
    print(f"port {cfg.network.port}:    {port_status}")

    # Provider connectivity (best-effort)
    import asyncio

    from .llm.builder import build_chain

    async def _check() -> None:
        try:
            chain = build_chain(cfg.llm)
            for h in await chain.health():
                tag = "ok" if h.healthy else f"fail - {h.last_error}"
                print(f"  {h.name:<10} {tag}")
        except Exception as e:
            print(f"  chain build failed: {e}")
    asyncio.run(_check())

    # Mods folder detection
    found_path, candidates = find_mods_folder()
    if found_path is not None:
        print(f"mods folder:  {found_path} (found)")
    else:
        print(f"mods folder:  not found - tried {len(candidates)} location(s):")
        for c in candidates:
            print(f"               - {c}")
        print("               set SIMAI_MODS_DIR to override, or install The Sims 4")

    print("-" * 40)
    print("done.")
    return 0


def cmd_logs(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar logs")
    parser.add_argument("--tools", action="store_true",
                        help="show the audit log (~/.simai/audit.jsonl) instead of the runtime log")
    parser.add_argument("-n", "--lines", type=int, default=200,
                        help="number of trailing lines to print (default: 200)")
    parser.add_argument("-f", "--follow", action="store_true",
                        help="tail the file (like tail -f); Ctrl+C to stop")
    args = parser.parse_args(argv)

    home = get_simai_home()
    path = (home / "audit.jsonl") if args.tools else (home / "sidecar.log")
    if not path.exists():
        kind = "audit log" if args.tools else "runtime log"
        print(f"no {kind} yet at {path}")
        return 0

    # Print the last N lines
    with path.open("r", encoding="utf-8") as f:
        tail = f.readlines()[-args.lines:]
        for line in tail:
            print(line.rstrip("\n"))

    if not args.follow:
        return 0

    # Follow mode: poll for new content
    import time as _time
    try:
        with path.open("r", encoding="utf-8") as f:
            f.seek(0, 2)  # seek to end
            while True:
                line = f.readline()
                if not line:
                    _time.sleep(0.25)
                    continue
                print(line.rstrip("\n"), flush=True)
    except KeyboardInterrupt:
        return 0


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        argv = ["--help"]

    parser = argparse.ArgumentParser(prog="simai-sidecar")
    parser.add_argument("subcommand", choices=["init", "run", "doctor", "logs"])
    args, rest = parser.parse_known_args(argv)

    try:
        if args.subcommand == "init":
            return cmd_init(rest)
        if args.subcommand == "run":
            return cmd_run(rest)
        if args.subcommand == "doctor":
            return cmd_doctor(rest)
        if args.subcommand == "logs":
            return cmd_logs(rest)
    except SimAIError as e:
        print(f"error: {e}", file=sys.stderr)
        if e.hint:
            print(f"hint:  {e.hint}", file=sys.stderr)
        return 1
    return 0
