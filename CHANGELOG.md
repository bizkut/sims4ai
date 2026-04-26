# Changelog

All notable changes to SimAI. Format: keep-a-changelog. Newest first.

## v1.5 — 2026-04-26

This release closes out the four "known v1 limitations" flagged in the v1 plan and discovers/documents two non-obvious requirements that any installer hits.

### Added

- **Ollama tool-use capability negotiation.** `OllamaProvider` now probes
  `/api/show` on first chain use and unlocks tool calls when the configured
  model advertises `tools` (e.g. `llama3.1:8b`, `qwen2.5`, `mistral-nemo`).
  Probe failures default to today's text-only behaviour. Replaces the
  hardcoded `supports_tools = False`.
- **Opaque persistent `player_id`.** Replaces `getpass.getuser()`-derived IDs
  with a UUIDv4 persisted to `~/.simai/player_id` (mode 0600). Honors
  `SIMAI_PLAYER_ID` env var as override for cohabiting players sharing one OS
  account. Removes username-based PII from memory rows and audit logs.
- **WSL2-aware `simai-sidecar doctor`.** Detects The Sims 4 Mods folder under
  `/mnt/c/Users/*/Documents/...` and `/mnt/c/Users/*/OneDrive/Documents/...`
  layouts. Honors `SIMAI_MODS_DIR` env var as authoritative override.
- **Auto-fire `ai.iacted`.** Player interactions now engage the priority-lock
  window automatically via a `Sim.push_super_affordance` hook. The manual
  `ai.iacted` cheat remains as a fallback.
- **SQLite-backed pending registry.** Tool-call park state survives sidecar
  restarts. Replaces the in-process registry called out as a v1 limitation.
- **Comprehensive Makefile.** Setup (install/init/env-check/doctor), runtime
  (run/status/logs/stop), mod build (build-mod/install-mod/uninstall-mod),
  quality (test/lint/format/typecheck/check), cleanup (clean/clean-data/
  clean-all), and one-shot recipes (setup/dev). Auto-detects The Sims 4
  Mods folder across local, OneDrive-redirected, and Sims 4 launch-option
  layouts.
- **Cross-platform setup guide.** [`docs/SETUP.md`](docs/SETUP.md) — Linux,
  macOS, native Windows, and WSL2 + Sims 4 on Windows.
- **Troubleshooting catalog.** [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) —
  every failure mode we hit during initial deployment, with symptoms, causes,
  and remedies.

### Changed

- **`build.py` compiles to Python 3.7 `.pyc`.** Sims 4 1.108+ removed the
  auto-compile-on-startup path; the script-mod loader now only accepts
  pre-compiled bytecode against Python 3.7's exact magic number. `build.py`
  locates a Python 3.7 interpreter (env override, PATH, or Windows install
  paths visible from WSL), compiles each `.py` to a legacy-layout `.pyc`
  using `py_compile`, and packages those into `SimAI.ts4script`. Shipping
  raw `.py` source results in a silent load skip — no `lastException.txt`,
  no error.
- **README rewritten** to point at `SETUP.md` and `TROUBLESHOOTING.md`,
  with the two non-obvious requirements (Python 3.7 and OneDrive caveat)
  surfaced up front.
- **v1 plan limitations** struck through in
  [`docs/superpowers/plans/2026-04-25-simai-sidecar-v1.md`](docs/superpowers/plans/2026-04-25-simai-sidecar-v1.md)
  with back-pointer to the cleanup plan.

### Documented (not previously known)

These two are in the new troubleshooting guide because they cost a debugging
session each:

- **Sims 4 1.108+ requires `.pyc`.** The mod-loader path that auto-compiled
  `.py` source at startup was removed. Modern Sims 4 silently skips raw
  source files; the in-game Mods dialog still lists them but commands never
  register. Build pipeline must produce Python-3.7 bytecode.
- **OneDrive-redirected Documents breaks script mods.** OneDrive wraps every
  file under `Documents\` in NTFS reparse-point placeholders, even with
  "Always keep on this device" enabled. Sims 4's script-mod loader bails on
  reparse points (both files and the directory itself). NTFS junctions and
  symlinks don't help — OneDrive's sync engine recreates the placeholder
  before Sims 4 reads it. Only fix is to disable OneDrive's Documents
  backup entirely.

---

## v1.0 — 2026-04-25

Initial public release. Eight phases, each independently shippable. See
[`docs/superpowers/plans/2026-04-25-simai-sidecar-v1.md`](docs/superpowers/plans/2026-04-25-simai-sidecar-v1.md)
for the full plan, and [`docs/init.md`](docs/init.md) for the TRD.
