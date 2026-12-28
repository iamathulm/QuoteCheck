from fastapi.testclient import TestClient

from quotecheck.api.app import create_app
from quotecheck.config import Settings


def test_health_reports_ok():
    client = TestClient(create_app(Settings(_env_file=None)))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
