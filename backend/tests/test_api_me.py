from pathlib import Path

from tests import api as helpers
from tests.api import BROKER, UNDERWRITER


def test_me_says_who_the_token_belongs_to(tmp_path: Path):
    with helpers.client(tmp_path, helpers.scripted_agents()) as client:
        broker = client.get("/api/me", headers=BROKER).json()
        underwriter = client.get("/api/me", headers=UNDERWRITER).json()

    assert broker == {"name": "Asha", "role": "broker"}
    assert underwriter == {"name": "Ben", "role": "underwriter"}


def test_me_needs_a_token(tmp_path: Path):
    with helpers.client(tmp_path, helpers.scripted_agents()) as client:
        assert client.get("/api/me").status_code == 401
