import os
from functools import lru_cache
from typing import Any

from langfuse import Langfuse

from app.core.settings import get_settings


def configure_tracing() -> bool:
    """Turn Langfuse tracing off unless both API keys are configured.

    ``@observe`` builds its own client from ``os.environ``. When the keys are
    present but empty (docker compose ``env_file`` with values copied from
    .env.example), that client still exports spans to Langfuse Cloud and is
    rejected with 401. Returns whether tracing is enabled.
    """
    settings = get_settings()
    enabled = bool(settings.langfuse_public_key and settings.langfuse_secret_key)
    if not enabled:
        os.environ["LANGFUSE_TRACING_ENABLED"] = "false"
    return enabled


# Runs on first import. Every module that uses @observe imports this module.
configure_tracing()


@lru_cache
def get_langfuse_client() -> Langfuse | None:
    settings = get_settings()
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        return None
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_host,
        environment=settings.environment,
    )


def update_current_span(**kwargs: Any) -> None:
    client = get_langfuse_client()
    if client is not None:
        client.update_current_span(**kwargs)


def set_current_trace_io(*, input: Any = None, output: Any = None) -> None:
    client = get_langfuse_client()
    if client is not None:
        client.set_current_trace_io(input=input, output=output)


def flush_langfuse() -> None:
    client = get_langfuse_client()
    if client is not None:
        client.flush()
