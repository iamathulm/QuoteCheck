from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from quotecheck.api.auth import User, current_user, require_role
from quotecheck.config import ApiToken, Settings

BROKER = "broker-token-0123456789"
UNDERWRITER = "underwriter-token-0123456789"


def client_with(tokens: list[ApiToken]) -> TestClient:
    app = FastAPI()
    app.state.settings = Settings(_env_file=None, tokens=tokens)

    @app.get("/me")
    def me(user: Annotated[User, Depends(current_user)]) -> User:
        return user

    @app.get("/review")
    def review(user: Annotated[User, Depends(require_role("underwriter"))]) -> User:
        return user

    return TestClient(app)


@pytest.fixture
def client() -> TestClient:
    return client_with(
        [
            ApiToken(name="Asha", role="broker", token=BROKER),
            ApiToken(name="Ben", role="underwriter", token=UNDERWRITER),
        ]
    )


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_a_token_names_the_user(client: TestClient):
    assert client.get("/me", headers=bearer(BROKER)).json() == {"name": "Asha", "role": "broker"}


@pytest.mark.parametrize(
    "headers",
    [{}, bearer("wrong-token-0123456789"), bearer(""), {"Authorization": f"Basic {BROKER}"}],
)
def test_a_missing_or_wrong_token_is_refused(client: TestClient, headers: dict[str, str]):
    response = client.get("/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_a_token_with_unusual_characters_is_refused_not_an_error(client: TestClient):
    headers = [(b"Authorization", b"Bearer caf\xe9-token-0123456789")]

    response = client.get("/me", headers=headers)

    assert response.status_code == 401


def test_a_role_is_required_where_asked(client: TestClient):
    assert client.get("/review", headers=bearer(BROKER)).status_code == 403
    assert client.get("/review", headers=bearer(UNDERWRITER)).json()["name"] == "Ben"


def test_with_no_tokens_configured_nobody_gets_in():
    assert client_with([]).get("/me", headers=bearer(BROKER)).status_code == 401
