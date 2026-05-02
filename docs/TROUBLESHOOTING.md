# SimAI — Troubleshooting

Specific failure modes and the fixes that work for them, ordered by how often we hit each one. First thing to try is always:

```bash
make doctor
```

If `doctor` doesn't tell you what's wrong, find your symptom below.

---

## Cheat commands do nothing — `ai.help` produces no output

**Symptom:** Cheat console accepts the command (no "command not found" error), but no text appears. Game doesn't crash. No `lastException.txt`.

**Cause:** Sims 4's script-mod loader silently skipped your `.ts4script` file. Most common reasons:

### 1. The mod ships `.py` source instead of `.pyc`

Sims 4 patch 1.108 (June 2024) removed the auto-compile path. The loader now only accepts pre-compiled bytecode. The `.ts4script` zip must contain `.pyc` files compiled against **Python 3.7** specifically (the bytecode magic is locked to that version).

**Fix:**
- Install Python 3.7 from [python.org/downloads/release/python-3717](https://www.python.org/downloads/release/python-3717/) (tick "Add Python 3.7 to PATH").
- `make install-mod` — `build.py` invokes Python 3.7 to produce loadable `.pyc` files.
- Restart The Sims 4 fully.

**Verify:** Unpack your `.ts4script` and check the magic of the first `.pyc`:
```bash
unzip -p YourMod.ts4script some/file.pyc | head -c 4 | xxd
# Expected: 42 0d 0d 0a   (Python 3.7)
```
If you see anything else (e.g. `cb 0d 0d 0a` for 3.8, or `61 0d 0d 0a` for 3.9), the bytecode is the wrong version.

### 2. The Mods folder is OneDrive-redirected

Modern Windows defaults to OneDrive-backing the Documents folder. OneDrive wraps every file under `Documents\` (and the folders themselves) in NTFS reparse-point placeholders, even when "Always keep on this device" is set. Sims 4's script-mod loader rejects reparse points. Junctions and symlinks inside OneDrive don't help — OneDrive's sync engine recreates the placeholder before Sims 4 reads it.

**Symptom hint:** `make doctor` reports the Mods folder under `OneDrive\Documents\...`, or `find /mnt/c/Users/<u>/Documents` resolves to the OneDrive path.

**Fix:** disable OneDrive backup of Documents.
1. Right-click the OneDrive cloud icon in the Windows system tray.
2. **Settings → Sync and backup → Manage backup**.
3. Toggle **Documents** OFF, click **Stop backup**.
4. `C:\Users\<you>\Documents\` is now a real local folder. Existing files stay archived under `OneDrive\Documents\`.

After that, `make doctor` should report a non-OneDrive Mods path. Re-run `make install-mod` to copy into the new location.

### 3. Script Mods Allowed got disabled

Sims 4 sometimes turns off **Script Mods Allowed** after a patch or a fresh game launch with a brand-new user folder. The "Custom Content and Mods" checkbox alone is for `.package` files; `.ts4script` files need both.

**Fix:**
1. Game Options → Other → ✅ **Custom Content and Mods** + ✅ **Script Mods Allowed**.
2. Apply changes.
3. **Fully quit Sims 4** to desktop and relaunch from Steam/EA. The setting takes effect at next launch, not immediately.

### 4. The .ts4script is in a subfolder too deep

Sims 4 only loads `.ts4script` files at depth 0 or 1 from the Mods folder. Acceptable: `Mods/SimAI.ts4script` or `Mods/SimAI/SimAI.ts4script`. Rejected: `Mods/Authors/SimAI/SimAI.ts4script`.

**Verify:** the Mods dialog inside Sims 4 lists your file. If it does, this isn't your problem.

---

## `simai-sidecar` says "address already in use" or wrong port

**Cause:** Either an old sidecar didn't shut down cleanly, or another app grabbed `8765`.

**Fix:**
```bash
make stop      # kill stray sidecars
make doctor    # confirms port is free again
make run
```

If `8765` is permanently occupied by something else, change `[network].port` in `~/.simai/sidecar.toml`. The mod reads `~/.simai/port` (written on every successful sidecar start), so it'll auto-discover.

---

## `ai.status` shows `anthropic: fail - environment variable ANTHROPIC_API_KEY is not set`

**Cause:** The sidecar process didn't see the env var.

**Fix:** ensure `.env` is at the repo root with `ANTHROPIC_API_KEY=sk-ant-...`, and you're starting the sidecar via `make run` (which uses `uv run --env-file .env`). If you started it differently (raw `simai-sidecar run`), `export ANTHROPIC_API_KEY=...` in that shell first.

---

## OpenAI says `You didn't provide an API key`

**Cause:** `[llm.providers.openai].api_key` still resolves to an empty value in the sidecar process. This can happen even when the key exists in another terminal, because `simai-sidecar run` only inherits the environment it was started with.

**Fix:** either put `OPENAI_API_KEY=sk-...` in the repo-root `.env` and start with `make run`, or export it in the same shell before launching:

```bash
export OPENAI_API_KEY=sk-...
simai-sidecar run
```

Your config should reference the variable instead of pasting the key:

```toml
[llm]
chain = ["openai"]

[llm.providers.openai]
api_key = "${OPENAI_API_KEY}"
base_url = "https://api.openai.com/v1"
model = "gpt-4o-mini"
```

If SimpleMem is configured with `llm_provider = "openai"`, it uses this same OpenAI provider config for memory compression.

---

## `ai.status` reports `SIDECAR_UNREACHABLE`

**Cause:** The mod can't reach the sidecar over loopback.

### WSL2 layout

Default WSL2 forwards `127.0.0.1:<port>` from Windows-side processes into WSL automatically. To verify:

```powershell
# Windows PowerShell
Test-NetConnection -ComputerName 127.0.0.1 -Port 8765
```

If `TcpTestSucceeded` is `False`:
- Check `/etc/wsl.conf` doesn't have `[wsl2] localhostForwarding=false`.
- From Windows: `wsl --shutdown` then reopen WSL (the forwarding rules rebuild on next start).
- As a last resort, bind the sidecar to `0.0.0.0` (set `[network].host = "0.0.0.0"` and `allow_remote = true` in `sidecar.toml`) and have the mod hit the WSL eth0 IP. **This opens the port to your LAN.**

### Mismatched `~/.simai` paths

The mod (Windows) reads `%USERPROFILE%\.simai\token`, the sidecar (WSL) writes `/home/<u>/.simai/token` by default. If they diverge, the token check fails and you'll see `AUTH_TOKEN_MISMATCH` instead — but the mod can also fall back to a stale `port` file pointing nowhere, surfacing as `SIDECAR_UNREACHABLE`.

**Fix:** export `SIMAI_HOME=/mnt/c/Users/<u>/.simai` in WSL so the sidecar writes to a Windows-visible path.

---

## `ai.status` reports `AUTH_TOKEN_MISMATCH`

**Cause:** Mod and sidecar are reading different `token` files. Usually after a `simai-sidecar init --force` regenerated the token without the mod side picking it up.

**Fix:**
```bash
# WSL or wherever the sidecar runs
cat ~/.simai/token
# Windows-side (mod reads this)
cat /mnt/c/Users/<u>/.simai/token
```

If they differ, copy the canonical one over, or set `SIMAI_HOME` so both processes use the same directory (see WSL2 setup in [SETUP.md](SETUP.md)).

---

## `Provider chain failed: PROVIDER_CHAIN_EXHAUSTED`

**Cause:** Every provider in `[llm].chain` either failed health checks or returned errors. Common subcases:

- **Anthropic 401 / 403:** API key is invalid, expired, or has a billing block. Verify in the Anthropic console.
- **Anthropic 429:** rate-limited. Wait or switch to a different model.
- **Ollama not running:** `ollama serve` isn't up, or the model isn't pulled. `ollama pull llama3.1:8b`.
- **Circuit breaker open:** 3 failures in a row tripped the breaker; it cools down for 60s then half-opens automatically. `make status` shows current breaker state per provider.

If you have `confirm_paid_fallback = true` and only the local provider errored, you'll see error code `CONFIRM_PAID_FALLBACK` instead. Set the flag to `false` in `sidecar.toml` to allow falling through to Anthropic.

---

## In-game replies are slow

**Anthropic chain takes 1-3 seconds per reply.** That's normal — it's a real LLM round-trip. The cheat console shows `[SimAI] <Sim> is thinking...` while it's in flight.

**Local Ollama on a small model (8B) takes 5-15 seconds.** You're seeing CPU/GPU work. Bigger models or no-GPU configs are slower.

If it ever exceeds 25 seconds, the in-game `urllib` client times out and you'll see a `TIMEOUT` error.

---

## `ai.chat` works but tool calls don't fire

**Symptom:** Sim replies normally but never queues actions, even at `autonomy = full`.

**Cause:** The active provider doesn't advertise tool support.

- **Anthropic:** always supports tools. If you're seeing this on Anthropic, check that `make status` shows `anthropic: ok` (no breaker degradation).
- **Ollama:** capability is probed against `/api/show` on first chain use. Models like `llama2`, `mistral` (older), and most non-instruct variants don't advertise tools. Use `llama3.1:8b`, `qwen2.5`, `mistral-nemo`, or another tool-capable model.
- **Manual override:** if the probe fails (network glitch), the provider stays at `supports_tools = False` for the sidecar's lifetime. Restart sidecar to re-probe.

---

## In-game cheat fires but reply doesn't appear

**Symptom:** No error, but the cheat console doesn't show the Sim's reply.

**Cause:** Either the sidecar log shows the request was completed, in which case the issue is rendering on the in-game side (rare); or the request hung and never returned (more likely).

**Check:**
```bash
make logs --follow
```

Then re-run the cheat. You should see a `POST /v1/chat 200` line. If not, the in-game `http_client` never got a connection — back to `SIDECAR_UNREACHABLE` debugging.

---

## "I edited the mod but my changes aren't taking effect"

Sims 4 only loads `.ts4script` files at game launch. Editing the `.py` source in your repo doesn't change anything in-game until you:

```bash
make install-mod    # recompiles .pyc + copies into Mods folder
```

Then **fully quit and relaunch** Sims 4.

---

## "I edited the sidecar but my changes aren't taking effect"

The sidecar is installed editable (`uv pip install -e`), so source edits are picked up on the next process start. Just `Ctrl+C` whatever's running `make run` and run `make run` again.

---

## Memory doesn't persist across sessions

**Cause:** `[memory].provider = "none"`. Session-only memory is the default unless you explicitly enable `simplemem`.

**Fix:**
```bash
uv pip install -e ".[simplemem]"      # install the extra
```

Then in `sidecar.toml`:
```toml
[memory]
provider = "simplemem"

[memory.providers.simplemem]
storage_dir       = "~/.simai/data/memory"
llm_provider      = "openai"
embedding_model   = "Qwen/Qwen3-Embedding-0.6B"
retention_days    = 90
```

Restart the sidecar.

---

## SimpleMem prints `lance library is required` while adding memories

**Cause:** SimpleMem can store memory, but its full-text/vector index dependency is missing. You may see memories being added and then a warning about Lance index creation being skipped.

**Fix:** install the SimpleMem extra through SimAI first:

```bash
uv pip install -e ".[simplemem]"
```

If the warning remains, install the package SimpleMem is asking for in the same environment, then restart the sidecar.

---

## Want to wipe the slate clean

```bash
make clean-data   # wipe ~/.simai data dir (memory, port, log) keep token + config
make clean-all    # remove EVERYTHING under ~/.simai (token, config, memory, logs)
```

Then `make init` to regenerate.

---

## Audit log

Every tool call goes into `~/.simai/audit.jsonl` (one JSON line per call). Each entry has `ts`, `request_id`, `scope`, `autonomy`, `tool`, `args`, `result`. Useful for understanding what the Sim actually did during a long autonomous session.

```bash
tail -f ~/.simai/audit.jsonl
```

The log rotates at 10 MB × 5 retained.

---

## Diagnosing further

The sidecar log (`~/.simai/sidecar.log`) captures uvicorn access lines and any provider errors. Tail it during a session to see exactly what reaches the sidecar:

```bash
make logs --follow
```

If you find a failure mode that isn't covered here, please open an issue with:
- Output of `make doctor`,
- Last 50 lines of `~/.simai/sidecar.log` around the failure,
- The exact cheat command you typed,
- Game version (Game Options → About).
