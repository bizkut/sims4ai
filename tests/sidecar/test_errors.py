from simai_sidecar.errors import AuthError, ConfigError, SimAIError


def test_simai_error_has_code_and_hint():
    e = SimAIError("boom", code="BOOM", hint="run doctor")
    assert e.code == "BOOM"
    assert e.hint == "run doctor"
    assert str(e) == "boom"


def test_config_error_default_code():
    e = ConfigError("bad toml")
    assert e.code == "CONFIG_ERROR"


def test_auth_error_default_code():
    e = AuthError("token mismatch")
    assert e.code == "AUTH_TOKEN_MISMATCH"


def test_subclass_code_can_be_overridden():
    assert ConfigError("x", code="CUSTOM").code == "CUSTOM"


def test_hint_defaults_to_none():
    e = SimAIError("x")
    assert e.hint is None
