"""Console-script entry points for the simai-sidecar command."""
from __future__ import annotations

import argparse
import logging
import sys

from .auth import generate_token, write_port
from .config import get_simai_home, load_config
from .errors import SimAIError
from .net import find_available_port
from .observability.logging import configure_logging

log = logging.getLogger(__name__)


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


def cmd_run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar run")
    parser.parse_args(argv)

    cfg = load_config()
    configure_logging(cfg.logging)

    # Resolve port (preferred, fall back upward)
    port = find_available_port(cfg.network.port, max_tries=11, host=cfg.network.host)
    write_port(port)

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
    """Stub — implemented in Phase 8."""
    print("simai-sidecar doctor: not yet implemented (Phase 8)")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        argv = ["--help"]

    parser = argparse.ArgumentParser(prog="simai-sidecar")
    parser.add_argument("subcommand", choices=["init", "run", "doctor"])
    args, rest = parser.parse_known_args(argv)

    try:
        if args.subcommand == "init":
            return cmd_init(rest)
        if args.subcommand == "run":
            return cmd_run(rest)
        if args.subcommand == "doctor":
            return cmd_doctor(rest)
    except SimAIError as e:
        print(f"error: {e}", file=sys.stderr)
        if e.hint:
            print(f"hint:  {e.hint}", file=sys.stderr)
        return 1
    return 0
