from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests import api as helpers
from tests.api import BROKER, UNDERWRITER, quote, settled, submit


@pytest.fixture
def api(tmp_path: Path) -> Iterator[TestClient]:
    """An investigator that finds delivery work when the note mentions it."""
    with helpers.client(tmp_path, helpers.scripted_agents()) as client:
        yield client


@pytest.fixture
def referring(tmp_path: Path) -> Iterator[TestClient]:
    with helpers.client(tmp_path, helpers.scripted_agents(find="Careful")) as client:
        yield client


def review(client: TestClient, case: dict[str, Any], headers=UNDERWRITER, **body: Any):
    body = {"action": "approve", "version": case["version"], **body}
    return client.post(f"/api/cases/{case['id']}/review", json=body, headers=headers)


def test_submitting_returns_at_once_and_polling_reaches_a_result(api: TestClient):
    response = api.post("/api/cases", json=quote(), headers=BROKER)

    assert response.status_code == 202
    assert response.json()["status"] == "RUNNING"
    case = settled(api, response.json()["id"])
    assert (case["status"], case["created_by"]) == ("APPROVED", "Asha")
    assert case["model"] == "groq:openai/gpt-oss-120b"
    assert [u["stage"] for u in case["usage"]] == ["intake", "investigator", "critic"]


def test_the_list_is_newest_first_and_leaves_out_the_notes(api: TestClient):
    first = submit(api)
    settled(api, first)
    second = submit(api, quote(annual_miles=None))
    settled(api, second)

    everything = api.get("/api/cases", headers=BROKER).json()
    waiting = api.get("/api/cases?status=AWAITING_INFO", headers=BROKER).json()

    assert [c["id"] for c in everything] == [second, first]
    assert [c["id"] for c in waiting] == [second]
    assert everything[1]["outcome"] == "AUTO_APPROVE"
    assert everything[1]["applicant_ref"] == "A-1"
    assert "Careful driver" not in str(everything)


@pytest.mark.parametrize("query", ["status=NOPE", "limit=0", "limit=201"])
def test_bad_list_filters_are_refused(api: TestClient, query: str):
    assert api.get(f"/api/cases?{query}", headers=BROKER).status_code == 422


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/api/cases"),
        ("get", "/api/cases"),
        ("get", "/api/cases/x"),
        ("post", "/api/cases/x/info"),
        ("post", "/api/cases/x/review"),
    ],
)
def test_every_case_endpoint_needs_a_token(api: TestClient, method: str, path: str):
    assert api.request(method, path, json={}).status_code == 401


def test_an_unknown_case_is_not_found(api: TestClient):
    info = {"fields": {"annual_miles": 1}}
    action = {"action": "approve", "version": 1}

    assert api.get("/api/cases/nope", headers=BROKER).status_code == 404
    assert api.post("/api/cases/nope/info", json=info, headers=BROKER).status_code == 404
    response = api.post("/api/cases/nope/review", json=action, headers=UNDERWRITER)
    assert response.status_code == 404


@pytest.mark.parametrize(
    "body", [quote(driver_age=5), quote(surprise=1), quote("x" * 4001), {"broker_note": "n"}]
)
def test_an_invalid_quote_is_refused(api: TestClient, body: dict[str, Any]):
    assert api.post("/api/cases", json=body, headers=BROKER).status_code == 422


def test_a_broker_cannot_review(referring: TestClient):
    case = settled(referring, submit(referring))

    assert review(referring, case, headers=BROKER).status_code == 403


def test_the_reviewer_is_named_by_the_token_not_the_body(referring: TestClient):
    case = settled(referring, submit(referring))

    response = review(referring, case, reviewer="Someone else", note="Fine")

    assert response.status_code == 200
    assert response.json()["status"] == "APPROVED"
    assert [r["reviewer"] for r in response.json()["reviews"]] == ["Ben"]


def test_a_review_of_an_out_of_date_copy_is_refused(referring: TestClient):
    case = settled(referring, submit(referring))

    response = review(referring, {**case, "version": case["version"] - 1})

    assert response.status_code == 409


def test_a_finished_case_cannot_be_reviewed(api: TestClient):
    case = settled(api, submit(api))

    assert review(api, case).status_code == 409


def test_a_decline_without_a_reason_is_refused(referring: TestClient):
    case = settled(referring, submit(referring))

    response = review(referring, case, action="decline")

    assert response.status_code == 422
    assert "reason" in response.json()["detail"]


def test_information_is_only_taken_when_asked_for(api: TestClient):
    done = settled(api, submit(api))
    waiting = settled(api, submit(api, quote(annual_miles=None)))

    def send(case: dict[str, Any], fields: dict[str, Any]) -> int:
        url = f"/api/cases/{case['id']}/info"
        return api.post(url, json={"fields": fields}, headers=BROKER).status_code

    assert send(done, {"annual_miles": 1}) == 409
    assert send(waiting, {"accidents_3y": 0}) == 422
    assert send(waiting, {"mileage": 1}) == 422
