import os
import subprocess
import sys
from pathlib import Path

import pytest

from app.core import langfuse as lf
from app.core.settings import get_settings


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.delenv("LANGFUSE_TRACING_ENABLED", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.parametrize(
    "public, secret",
    [("", ""), ("pk-lf-test", ""), ("", "sk-lf-test")],
)
def test_tracing_disabled_without_both_keys(monkeypatch, public, secret):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", public)
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", secret)
    assert lf.configure_tracing() is False
    assert lf.os.environ["LANGFUSE_TRACING_ENABLED"] == "false"


def test_tracing_left_alone_with_both_keys(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-test")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")
    assert lf.configure_tracing() is True
    assert "LANGFUSE_TRACING_ENABLED" not in lf.os.environ


SCRIPT = """
from langfuse import get_client
from app.agents.router import router_node
router_node({"file_map": {"a.py": ""}})
get_client().flush()
"""


def test_observed_call_exports_nothing_with_empty_keys():
    """Regression: with empty keys (docker compose env_file), @observe exported spans and got a 401."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("LANGFUSE_")}
    env.update(LANGFUSE_PUBLIC_KEY="", LANGFUSE_SECRET_KEY="", DATABASE_URL="sqlite://")
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert "Failed to export" not in result.stderr + result.stdout
