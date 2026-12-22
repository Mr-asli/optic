import pytest

from optic_core.config import Settings
from optic_core.errors import ConfigurationError


def test_defaults_are_safe_and_do_not_require_secrets():
    settings = Settings.from_env({})
    assert settings.environment == "development"
    assert settings.model_api_key is None
    assert settings.max_wake_items == 64


def test_invalid_configuration_is_rejected():
    with pytest.raises(ConfigurationError):
        Settings.from_env({"OPTIC_LOG_LEVEL": "TRACE"})
    with pytest.raises(ConfigurationError):
        Settings.from_env({"OPTIC_MAX_WAKE_ITEMS": "0"})


def test_api_key_is_not_exposed_in_settings_repr():
    settings = Settings.from_env({"OPTIC_MODEL_API_KEY": "top-secret-token"})
    assert settings.model_api_key == "top-secret-token"
    assert "top-secret-token" not in repr(settings)
