import pytest

from app.core.settings import get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_dev_allows_default_jwt_secret(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "dev")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    assert get_settings().jwt_secret == "dev-insecure-change-me"


@pytest.mark.parametrize("env", ["prod", "production", "staging", "PROD"])
def test_non_dev_rejects_default_jwt_secret(monkeypatch, env):
    monkeypatch.setenv("ENVIRONMENT", env)
    monkeypatch.setenv("JWT_SECRET", "dev-insecure-change-me")
    with pytest.raises(ValueError, match="JWT_SECRET"):
        get_settings()


def test_non_dev_accepts_real_secret(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "prod")
    monkeypatch.setenv("JWT_SECRET", "a-real-secret-value")
    assert get_settings().jwt_secret == "a-real-secret-value"
