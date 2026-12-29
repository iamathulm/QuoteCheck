import os
from pathlib import Path

import pytest
from pydantic_ai import models

# Tests must never call a real model. Scripted models still work.
models.ALLOW_MODEL_REQUESTS = False

PROVIDER_KEYS = ("GROQ_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY")


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.startswith("QUOTECHECK_") or name in PROVIDER_KEYS:
            monkeypatch.delenv(name)


@pytest.fixture
async def store(tmp_path: Path):
    from quotecheck.workflow.store import CaseStore

    case_store = CaseStore(f"sqlite+aiosqlite:///{(tmp_path / 'cases.db').as_posix()}")
    await case_store.init()
    yield case_store
    await case_store.close()
