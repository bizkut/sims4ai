# SimAI — developer Makefile
#
# Conventions:
#   make <target>            run target with default settings
#   make <target> VAR=value  override a variable
#
# Sidecar Python is run through `uv run` so it picks up the project venv.
# The Sims 4 mod build is separate: build.py locates Python 3.7 internally
# and uses it only to compile Sims-loadable bytecode.

# --- Variables (override on the command line) ------------------------------

PY            ?= uv run
SIMAI_HOME    ?= $(HOME)/.simai
ENV_FILE      ?= .env
MOD_NAME      ?= SimAI
MOD_BUILD_DIR ?= sims4_ai_mod
MOD_FILE      := $(MOD_BUILD_DIR)/$(MOD_NAME).ts4script

# Where The Sims 4 reads mods from. Auto-detect by walking common Windows
# layouts under WSL2; override on the CLI when needed:
#   make install-mod MODS_DIR=/path/to/Mods
#
# Lookup order (first hit wins). Sims 4's script-mod loader does NOT work when
# the Mods folder lives under OneDrive's Files-On-Demand (every file becomes a
# reparse-point placeholder, even when "Always keep on this device" is set).
# So local Documents wins over OneDrive.
#   1. C:\Users\<u>\Documents\...\Mods              — local non-redirected
#                                                     Documents (recommended;
#                                                     disable OneDrive backup
#                                                     of Documents).
#   2. C:\Users\<u>\Sims4Local\Mods                 — Steam -userdatapath
#                                                     (legacy fallback; ignored
#                                                     by Sims 4 1.123+).
#   3. C:\Users\<u>\OneDrive\Documents\...\Mods     — OneDrive-redirected
#                                                     Documents (last resort —
#                                                     mods may not load).
WSL_USER     := $(shell ls -t /mnt/c/Users 2>/dev/null | grep -Ev '^(Default|Default User|Public|All Users|WsiAccount|desktop\.ini)$$' | head -1)
# Path contains spaces ("Electronic Arts", "The Sims 4") so $(wildcard) won't
# work — it splits on whitespace. Use a shell `test -d` cascade instead.
MODS_DIR     ?= $(shell \
  for p in \
    "/mnt/c/Users/$(WSL_USER)/Documents/Electronic Arts/The Sims 4/Mods" \
    "/mnt/c/Users/$(WSL_USER)/Sims4Local/Mods" \
    "/mnt/c/Users/$(WSL_USER)/OneDrive/Documents/Electronic Arts/The Sims 4/Mods"; \
  do [ -d "$$p" ] && echo "$$p" && break; done; \
  true)

# Use --env-file when ENV_FILE exists so ${ANTHROPIC_API_KEY} resolves.
ENV_FLAG     := $(if $(wildcard $(ENV_FILE)),--env-file $(ENV_FILE),)
RUN          := $(PY) $(ENV_FLAG)

# --- Discoverability -------------------------------------------------------

.DEFAULT_GOAL := help

.PHONY: help
help:  ## Show this help (default target)
	@awk 'BEGIN {FS = ":.*?## "} \
	     /^[a-zA-Z0-9_-]+:.*?## / {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2} \
	     /^##@/ {printf "\n\033[1m%s\033[0m\n", substr($$0, 5)}' $(MAKEFILE_LIST)
	@echo ""
	@echo "Variables: SIMAI_HOME=$(SIMAI_HOME)"
	@echo "           ENV_FILE=$(ENV_FILE) (env-file flag: '$(ENV_FLAG)')"
	@echo "           MODS_DIR=$(MODS_DIR)"

##@ Setup

.PHONY: install
install:  ## Create venv (if missing) and install package + dev deps editable
	@if [ ! -d .venv ]; then uv venv .venv; fi
	uv pip install -e ".[simplemem]" --group dev

.PHONY: init
init:  ## Generate sidecar.toml + token under SIMAI_HOME (idempotent)
	SIMAI_HOME=$(SIMAI_HOME) $(RUN) simai-sidecar init

.PHONY: env-check
env-check:  ## Confirm ANTHROPIC_API_KEY is loadable from $(ENV_FILE)
	@if [ -z "$(ENV_FLAG)" ]; then \
	  echo "no $(ENV_FILE) — set ANTHROPIC_API_KEY in environment or create $(ENV_FILE)"; \
	  exit 1; \
	fi
	@grep -q ANTHROPIC_API_KEY $(ENV_FILE) && echo "ANTHROPIC_API_KEY present in $(ENV_FILE)" \
	  || (echo "ANTHROPIC_API_KEY missing from $(ENV_FILE)"; exit 1)

##@ Sidecar runtime

.PHONY: run
run:  ## Start the sidecar (foreground, leave running while you play)
	SIMAI_HOME=$(SIMAI_HOME) $(RUN) simai-sidecar run

.PHONY: doctor
doctor:  ## Health check — Python, config, port, provider chain, mods folder
	SIMAI_HOME=$(SIMAI_HOME) $(RUN) simai-sidecar doctor

.PHONY: status
status:  ## Hit the running sidecar's /v1/status endpoint
	@PORT=$$(cat "$(SIMAI_HOME)/port" 2>/dev/null || echo 8765); \
	TOKEN=$$(cat "$(SIMAI_HOME)/token" 2>/dev/null); \
	curl -fsS -H "X-SimAI-Token: $$TOKEN" "http://127.0.0.1:$$PORT/v1/status" | $(PY) python -m json.tool

.PHONY: logs
logs:  ## Tail the sidecar log
	SIMAI_HOME=$(SIMAI_HOME) $(RUN) simai-sidecar logs --follow

.PHONY: stop
stop:  ## Find and kill any running sidecar(s)
	@pkill -f "simai-sidecar run" && echo "stopped sidecar" || echo "no sidecar running"

##@ Mod build / install (Sims 4)

.PHONY: build-mod
build-mod:  ## Package sims4_ai_mod/ into SimAI.ts4script
	cd $(MOD_BUILD_DIR) && python build.py

.PHONY: install-mod
install-mod: build-mod  ## Build + copy SimAI.ts4script into the Sims 4 Mods folder
	@if [ ! -d "$(MODS_DIR)" ]; then \
	  echo "Mods folder not found: $(MODS_DIR)"; \
	  echo "Override with 'make install-mod MODS_DIR=/path/to/Mods'"; \
	  exit 1; \
	fi
	cp $(MOD_FILE) "$(MODS_DIR)/"
	@echo "Installed to: $(MODS_DIR)/$(MOD_NAME).ts4script"
	@echo "Restart The Sims 4 to load the new mod."

.PHONY: uninstall-mod
uninstall-mod:  ## Remove SimAI.ts4script from the Sims 4 Mods folder
	@if [ -f "$(MODS_DIR)/$(MOD_NAME).ts4script" ]; then \
	  rm -f "$(MODS_DIR)/$(MOD_NAME).ts4script"; \
	  echo "Removed: $(MODS_DIR)/$(MOD_NAME).ts4script"; \
	else \
	  echo "Not present: $(MODS_DIR)/$(MOD_NAME).ts4script"; \
	fi

##@ Tests / quality

.PHONY: test
test:  ## Run the full pytest suite
	$(PY) pytest -q

.PHONY: test-fast
test-fast:  ## Run pytest with -x (stop on first failure)
	$(PY) pytest -q -x

.PHONY: test-sidecar
test-sidecar:  ## Run only the sidecar tests
	$(PY) pytest tests/sidecar -q

.PHONY: test-ts4
test-ts4:  ## Run only the in-game (.ts4script) tests
	$(PY) pytest tests/ts4script -q

.PHONY: test-cov
test-cov:  ## Run tests with coverage report (terminal)
	$(PY) pytest --cov=simai_sidecar --cov-report=term-missing

.PHONY: lint
lint:  ## Ruff check (no fixes)
	$(PY) ruff check src tests sims4_ai_mod

.PHONY: lint-fix
lint-fix:  ## Ruff check + auto-fix
	$(PY) ruff check --fix src tests sims4_ai_mod

.PHONY: format
format:  ## Ruff format (in-place)
	$(PY) ruff format src tests sims4_ai_mod

.PHONY: typecheck
typecheck:  ## Mypy on the sidecar package
	$(PY) mypy src

.PHONY: check
check: lint typecheck test  ## Lint + typecheck + tests (use this in CI / before commits)

##@ Cleanup

.PHONY: clean
clean:  ## Remove build artefacts (mod zip, __pycache__, .pytest_cache, .ruff_cache)
	rm -f $(MOD_FILE)
	find . -type d \( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache -o -name .mypy_cache \) -prune -exec rm -rf {} +

.PHONY: clean-data
clean-data:  ## Wipe SIMAI_HOME data dir (memory, port, log) but KEEP token + sidecar.toml
	rm -rf "$(SIMAI_HOME)/data" "$(SIMAI_HOME)/port" "$(SIMAI_HOME)"/sidecar.log*
	@echo "cleaned $(SIMAI_HOME)/data + port + logs"

.PHONY: clean-all
clean-all: clean  ## Remove EVERYTHING under SIMAI_HOME (config, token, memory, logs)
	@read -p "wipe $(SIMAI_HOME) entirely? [y/N] " yn && [ "$$yn" = "y" ] || exit 1
	rm -rf "$(SIMAI_HOME)"
	@echo "removed $(SIMAI_HOME)"

##@ End-to-end recipes

.PHONY: setup
setup: install init env-check doctor  ## install + init + env check + doctor (one-shot first-time setup)

.PHONY: dev
dev: install-mod run  ## Build the mod, copy it, and start the sidecar (typical dev loop)
