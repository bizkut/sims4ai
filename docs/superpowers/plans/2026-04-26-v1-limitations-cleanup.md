# SimAI v1.5 — v1 Limitations Cleanup — Plan

**Spec:** [docs/superpowers/specs/2026-04-26-v1-limitations-cleanup-design.md](../specs/2026-04-26-v1-limitations-cleanup-design.md)
**Branch:** stay on `master` (small, additive changes; one commit per task).
**Cadence:** TDD per task — failing test first, then implementation, then verify, then commit.

---

## Task A: Ollama capability probe

### A1. Add `probe_capabilities` to the LLMProvider protocol

- [ ] Edit [src/simai_sidecar/llm/base.py](../../../src/simai_sidecar/llm/base.py): add to the `LLMProvider` Protocol:
  ```python
  async def probe_capabilities(self) -> None: ...
  ```
- No default implementation in the Protocol (Protocols don't support defaults). Each adapter must implement it; `AnthropicProvider` does so as a no-op.
- Verify: `uv run pytest tests/sidecar/test_llm_base.py -v` still passes.

### A2. Add a no-op `probe_capabilities` to AnthropicProvider

- [ ] Edit [src/simai_sidecar/llm/anthropic.py](../../../src/simai_sidecar/llm/anthropic.py): add
  ```python
  async def probe_capabilities(self) -> None:
      return None
  ```
- Verify: `uv run pytest tests/sidecar/test_llm_anthropic.py -v` still passes.

### A3. Failing tests for Ollama capability probe

- [ ] Edit [tests/sidecar/test_llm_ollama.py](../../../tests/sidecar/test_llm_ollama.py). Add five tests:
  - `test_ollama_probe_capabilities_tools` — `httpx_mock` returns `{"capabilities": ["completion","tools"]}` for `POST /api/show`; instantiate provider; await `probe_capabilities()`; assert `provider.supports_tools is True`.
  - `test_ollama_probe_capabilities_no_tools` — same but `["completion"]`; assert `supports_tools is False`.
  - `test_ollama_probe_missing_capabilities_field` — response `{"modelfile": "..."}` (no `capabilities` key); assert `supports_tools is False` and no exception.
  - `test_ollama_probe_connection_error` — `httpx_mock.add_exception(httpx.ConnectError("nope"))` for `/api/show`; assert `supports_tools is False`, no raise.
  - `test_ollama_probe_caches` — first call mocked to return tools; second call would 500 if hit (use a counter pattern with `assert_all_requests_are_expected=True` and only one expected response); assert `supports_tools is True` after second call and `/api/show` invoked once. Implementation guard: a `self._probed: bool` instance flag.
- Run: `uv run pytest tests/sidecar/test_llm_ollama.py -v` — expect five failures.

### A4. Implement the probe on OllamaProvider

- [ ] Edit [src/simai_sidecar/llm/ollama.py](../../../src/simai_sidecar/llm/ollama.py):
  - Change `supports_tools = False` (class attr) into instance state set in `__init__`: `self.supports_tools: bool = False`.
  - Add `self._probed: bool = False` in `__init__`.
  - Add:
    ```python
    _TOOL_CAPABILITY_NAMES = {"tools", "tool_use", "completion-tools"}

    async def probe_capabilities(self) -> None:
        if self._probed:
            return
        self._probed = True
        try:
            async with httpx.AsyncClient(timeout=min(self.timeout_s, 3.0)) as client:
                r = await client.post(f"{self.base_url}/api/show", json={"model": self.model})
        except (httpx.RequestError, httpx.TimeoutException) as e:
            log.warning("ollama capability probe failed (network): %s", e)
            return
        if r.status_code != 200:
            log.info("ollama capability probe got HTTP %d", r.status_code)
            return
        try:
            caps = r.json().get("capabilities") or []
        except ValueError:
            log.info("ollama capability probe: non-JSON response")
            return
        cap_set = {str(c).lower() for c in caps}
        if cap_set & _TOOL_CAPABILITY_NAMES:
            self.supports_tools = True
            log.info("ollama model %s advertises tool support", self.model)
    ```
  - Add `import logging; log = logging.getLogger(__name__)` if not already present.
- Verify: `uv run pytest tests/sidecar/test_llm_ollama.py -v` — all five new tests + existing pass.

### A5. Failing test: chain primes Ollama capabilities before checking `supports_tools`

- [ ] Edit [tests/sidecar/test_llm_chain.py](../../../tests/sidecar/test_llm_chain.py). The existing `_FakeProvider` has no `probe_capabilities`. Update it:
  - Add `self._probe_count = 0` and `self._probe_sets_tools_to: bool | None = None` in `__init__` plus an `async def probe_capabilities(self): self._probe_count += 1; if self._probe_sets_tools_to is not None: self.supports_tools = self._probe_sets_tools_to`.
- Add tests:
  - `test_chain_calls_probe_capabilities_once_per_provider` — chain with two fakes, run two `generate` calls, assert each provider's `_probe_count == 1`.
  - `test_chain_picks_provider_after_probe_unlocks_tools` — Ollama-fake starts with `supports_tools=False`, probe sets it `True`. Anthropic-fake `supports_tools=True`. Run a tool-bearing `generate`; assert Ollama-fake serves the request (not Anthropic-fake).
- Run: `uv run pytest tests/sidecar/test_llm_chain.py -v` — expect both new tests fail.

### A6. Wire `probe_capabilities` into `ProviderChain`

- [ ] Edit [src/simai_sidecar/llm/chain.py](../../../src/simai_sidecar/llm/chain.py):
  - Add `self._primed: set[str] = set()` to `__init__`.
  - Just before the `if tools and not provider.supports_tools` gate in *both* `generate` (line ~96) and `stream_generate` (line ~163), insert:
    ```python
    if provider.name not in self._primed:
        self._primed.add(provider.name)
        try:
            await provider.probe_capabilities()
        except Exception as e:
            log.warning("probe_capabilities failed for %s: %s", provider.name, e)
    ```
- Verify: `uv run pytest tests/sidecar/test_llm_chain.py tests/sidecar/test_llm_ollama.py -v`.

### A7. Commit Task A

- [ ] `git add src/simai_sidecar/llm/{base,ollama,anthropic,chain}.py tests/sidecar/test_llm_ollama.py tests/sidecar/test_llm_chain.py`
- [ ] Commit:
  ```
  feat(sidecar/llm): probe Ollama /api/show for tool capabilities

  Replaces hardcoded `supports_tools = False` with a one-shot probe of
  Ollama's /api/show capabilities array. ProviderChain primes each
  provider once before applying the tool-capability gate; this unlocks
  Ollama-served tool calls when the configured model advertises tools
  and falls back gracefully otherwise.
  ```

---

## Task B: Opaque persistent `player_id`

### B1. Failing tests for the new `player_id` module

- [ ] Create `tests/ts4script/test_player_id.py`. Use the existing pattern from other `tests/ts4script/test_*.py` files (sys.path manipulation in conftest).
- Tests:
  - `test_generates_and_persists(tmp_path, monkeypatch)` — `monkeypatch.setenv("HOME", str(tmp_path)); monkeypatch.delenv("SIMAI_PLAYER_ID", raising=False)`. Call `player_id.get_player_id()`; assert it matches `^player-[0-9a-f]{32}$`. Assert the file `tmp_path/.simai/player_id` exists with that value. Reset the module-level cache (helper `player_id._reset_for_tests()`), call again, assert same value returned.
  - `test_reads_existing_file(tmp_path, monkeypatch)` — pre-write `tmp_path/.simai/player_id` with `player-deadbeef`. Call, assert exact match.
  - `test_env_override_wins(tmp_path, monkeypatch)` — pre-write a file value, set `SIMAI_PLAYER_ID=player-override`, assert `player-override` returned.
  - `test_empty_env_var_falls_through(tmp_path, monkeypatch)` — set `SIMAI_PLAYER_ID=""`, no file, assert UUID generated.
  - `test_corrupted_empty_file_regenerates(tmp_path, monkeypatch)` — pre-write empty file, assert new UUID generated and persisted.
  - `test_caches_in_process(tmp_path, monkeypatch)` — call once, then delete the file, call again, assert same value (cache hit).
- Run: `uv run pytest tests/ts4script/test_player_id.py -v` — expect all to fail (module doesn't exist).

### B2. Create `player_id` module

- [ ] Create `sims4_ai_mod/ai_sim_mod/player_id.py`:
  ```python
  # Python 3.7. Resolves a stable, opaque player_id for SimAI.
  # Lookup order: $SIMAI_PLAYER_ID env var, ~/.simai/player_id file, generate UUID.
  import os
  import uuid
  from pathlib import Path

  _PREFIX = "player-"
  _cached = None  # type: ignore[var-annotated]


  def _path():
      return Path.home() / ".simai" / "player_id"


  def get_player_id():
      global _cached
      if _cached is not None:
          return _cached
      env = os.environ.get("SIMAI_PLAYER_ID")
      if env:
          _cached = env
          return _cached
      p = _path()
      if p.exists():
          try:
              val = p.read_text().strip()
              if val:
                  _cached = val
                  return _cached
          except OSError:
              pass
      new_id = _PREFIX + uuid.uuid4().hex
      try:
          p.parent.mkdir(parents=True, exist_ok=True)
          p.write_text(new_id)
          try:
              os.chmod(str(p), 0o600)
          except OSError:
              pass
      except OSError:
          # Read-only fs etc — don't crash the mod, just use in-memory id.
          pass
      _cached = new_id
      return _cached


  def _reset_for_tests():
      """Test helper — drop the module-level cache so each test starts clean."""
      global _cached
      _cached = None
  ```
- Verify: `uv run pytest tests/ts4script/test_player_id.py -v` — expect all six pass.

### B3. Wire `main.py` to use the new module

- [ ] Edit [sims4_ai_mod/ai_sim_mod/main.py](../../../sims4_ai_mod/ai_sim_mod/main.py):
  - Add import: `from . import player_id` (alongside existing imports).
  - Replace the body of `_derive_player_id` with:
    ```python
    def _derive_player_id():
        return player_id.get_player_id()
    ```
  - Drop the `import getpass` inside the old function.
- [ ] Edit `tests/ts4script/test_main.py` if it exercises `_derive_player_id` — update assertions to expect `player-<32hex>` rather than `player-<getuser>`.
- Verify: `uv run pytest tests/ts4script -v`.

### B4. Commit Task B

- [ ] `git add sims4_ai_mod/ai_sim_mod/player_id.py sims4_ai_mod/ai_sim_mod/main.py tests/ts4script/test_player_id.py tests/ts4script/test_main.py`
- [ ] Commit:
  ```
  feat(ts4script): persistent opaque player_id (drops getuser PII)

  Replaces getpass.getuser()-derived player_id with a UUIDv4 persisted
  to ~/.simai/player_id (mode 0600). Honors SIMAI_PLAYER_ID env var for
  cohabiting players sharing one OS account. Existing memory rows keyed
  to the old "player-<username>" id become orphaned on first upgrade —
  one-time loss flagged in the v1.5 upgrade notes.
  ```

---

## Final verification

- [ ] `uv run pytest -q` — full suite green.
- [ ] `git log --oneline -3` — two new commits, clean tree.
- [ ] Update [docs/superpowers/plans/2026-04-25-simai-sidecar-v1.md:138-141](2026-04-25-simai-sidecar-v1.md) "Known v1 limitations" — strike through the two now-resolved bullets, leave a back-pointer to this plan.

---

## Self-review checklist

- [x] Two TDD cycles, each independently shippable.
- [x] No new dependencies (`uuid`, `pathlib`, `os` are stdlib; `httpx` already used).
- [x] No Python-3.7 violations on the in-game side (no `match`, no PEP 604 unions, no walrus inside `player_id.py`).
- [x] All edits stay within the boundaries the v1 plan defined for each phase's owner files.
- [x] Failure modes for both probes default to today's behaviour (don't make things worse if the new code path errors).
