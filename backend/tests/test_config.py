from pathlib import Path

import pytest
from pydantic import ValidationError

from quotecheck.config import Settings

TOKEN = "test-token-0123456789"


def load(**values) -> Settings:
    return Settings(_env_file=None, **values)


def test_defaults_load_with_an_empty_environment():
    settings = load()

    assert settings.model == "groq:openai/gpt-oss-120b"
    assert settings.database_url == "sqlite+aiosqlite:///quotecheck.db"
    assert settings.tokens == []
    assert settings.stage_timeout_s == 180


def test_tokens_load_from_the_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv(
        "QUOTECHECK_TOKENS", f'[{{"name": "Asha", "role": "broker", "token": "{TOKEN}"}}]'
    )

    (token,) = load().tokens

    assert (token.name, token.role, token.token.get_secret_value()) == ("Asha", "broker", TOKEN)


def test_an_unknown_role_is_rejected():
    with pytest.raises(ValidationError):
        load(tokens=[{"name": "Asha", "role": "admin", "token": TOKEN}])


@pytest.mark.parametrize("token", ["", "short"])
def test_a_blank_or_short_token_is_rejected(token: str):
    with pytest.raises(ValidationError):
        load(tokens=[{"name": "Asha", "role": "broker", "token": token}])


def test_repr_does_not_show_tokens():
    settings = load(tokens=[{"name": "Asha", "role": "broker", "token": TOKEN}])

    assert TOKEN not in repr(settings)


def test_a_validation_error_does_not_show_tokens():
    with pytest.raises(ValidationError) as error:
        load(tokens=[{"role": "broker", "token": TOKEN}])

    assert TOKEN not in str(error.value)


def test_unrelated_keys_in_the_env_file_are_ignored(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text("GROQ_API_KEY=not-a-real-key\nQUOTECHECK_STAGE_TIMEOUT_S=5\n")

    assert Settings(_env_file=env_file).stage_timeout_s == 5
