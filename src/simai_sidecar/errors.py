"""Typed errors with codes the .ts4script can render in-character."""
from __future__ import annotations


class SimAIError(Exception):
    code: str = "SIMAI_ERROR"

    def __init__(self, message: str, *, code: str | None = None, hint: str | None = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code
        self.hint = hint


class ConfigError(SimAIError):
    code = "CONFIG_ERROR"


class AuthError(SimAIError):
    code = "AUTH_TOKEN_MISMATCH"


class ProviderError(SimAIError):
    code = "PROVIDER_ERROR"


class ChainExhaustedError(SimAIError):
    code = "PROVIDER_CHAIN_EXHAUSTED"


class CapabilityError(SimAIError):
    """Raised by a provider when asked to do something it doesn't support (e.g. tool-use)."""
    code = "CAPABILITY_UNSUPPORTED"
