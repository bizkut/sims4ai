"""Conftest for ts4script tests.

The `ai_sim_mod` package's __init__ eagerly imports `main`, which transitively
imports Sims 4 host modules (`sims4`, `sims4.resources`, `services`,
`sims.sim_info`, `statistics.commodity`). Those don't exist in host Python.

We register a dummy meta_path finder that fabricates modules for the well-known
Sims 4 host names so test collection can import `ai_sim_mod.config` and
`ai_sim_mod.http_client` cleanly. This file does not need to be 3.7-portable.
"""
from __future__ import annotations

import importlib.abc
import importlib.machinery
import sys
import types

_HOST_PREFIXES = (
    "sims4",
    "services",
    "sims",
    "statistics",
    "ui",
)


class _SimsHostStubFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, fullname, path, target=None):
        root = fullname.split(".", 1)[0]
        if root in _HOST_PREFIXES:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        return None

    def create_module(self, spec):
        return None  # use default

    def exec_module(self, module):
        # Make module act like a package; populate a few well-known attributes
        # used at import time by ai_sim_mod.
        module.__path__ = []  # type: ignore[attr-defined]
        if module.__name__ == "sims4.commands":
            module.Command = _command_decorator
            module.CommandType = _CommandType
        if module.__name__ == "sims.sim_info":
            module.SimInfo = type("SimInfo", (), {})
        if module.__name__ == "statistics.commodity":
            module.Commodity = type("Commodity", (), {})
        if module.__name__ == "sims4.localization":
            module.LocalizationHelperTuning = type("LocalizationHelperTuning", (), {})
        if module.__name__ == "ui.ui_dialog_notification":
            module.UiDialogNotification = type("UiDialogNotification", (), {})


def _command_decorator(*_args, **_kwargs):
    def decorator(fn):
        return fn

    return decorator


class _CommandType:
    Live = "Live"


# Register the finder once. Idempotent across reloads.
_finder = _SimsHostStubFinder()
if not any(isinstance(f, _SimsHostStubFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _finder)

# Pre-create some submodule attributes that get accessed via attribute (not
# import) syntax at import time — e.g., `sims4.commands` after `import sims4.commands`
for _name in ("sims4", "sims4.commands", "sims4.localization", "sims4.resources",
              "services", "sims", "sims.sim_info",
              "statistics", "statistics.commodity",
              "ui", "ui.ui_dialog_notification"):
    if _name not in sys.modules:
        mod = types.ModuleType(_name)
        mod.__path__ = []  # type: ignore[attr-defined]
        sys.modules[_name] = mod

# Populate attributes after creation
sys.modules["sims4.commands"].Command = _command_decorator
sys.modules["sims4.commands"].CommandType = _CommandType
sys.modules["sims4"].commands = sys.modules["sims4.commands"]
sys.modules["sims.sim_info"].SimInfo = type("SimInfo", (), {})
sys.modules["sims"].sim_info = sys.modules["sims.sim_info"]
sys.modules["statistics.commodity"].Commodity = type("Commodity", (), {})
sys.modules["statistics"].commodity = sys.modules["statistics.commodity"]
sys.modules["sims4.localization"].LocalizationHelperTuning = type("LocalizationHelperTuning", (), {})
sys.modules["sims4"].localization = sys.modules["sims4.localization"]
sys.modules["sims4"].resources = sys.modules["sims4.resources"]
sys.modules["ui.ui_dialog_notification"].UiDialogNotification = type("UiDialogNotification", (), {})
sys.modules["ui"].ui_dialog_notification = sys.modules["ui.ui_dialog_notification"]
