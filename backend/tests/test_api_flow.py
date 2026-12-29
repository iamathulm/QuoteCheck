"""A case paused for the broker, then for an underwriter, using only the API."""

from pathlib import Path

from fastapi.testclient import TestClient

from tests import api as helpers
from tests.api import BROKER, UNDERWRITER, quote, settled, submit

SUBMISSION = quote("Delivers food at weekends.", annual_miles=None)


def pause_for_miles(api: TestClient) -> str:
    case_id = submit(api, SUBMISSION)
    case = settled(api, case_id)
    assert (case["status"], case["info_needed"]) == ("AWAITING_INFO", ["annual_miles"])
    assert case["investigation"] is None
    return case_id


def answer_and_approve(api: TestClient, case_id: str) -> None:
    url = f"/api/cases/{case_id}"
    info = {"fields": {"annual_miles": 9000}}
    assert api.post(f"{url}/info", json=info, headers=BROKER).status_code == 202
    held = settled(api, case_id)
    assert held["status"] == "AWAITING_REVIEW"
    assert [hit["rule_id"] for hit in held["decision"]["hits"]] == ["REF-6"]

    action = {"action": "approve", "note": "Business use noted.", "version": held["version"]}
    final = api.post(f"{url}/review", json=action, headers=UNDERWRITER).json()

    assert final["status"] == "APPROVED"
    assert [(r["reviewer"], r["action"]) for r in final["reviews"]] == [("Ben", "approve")]
    assert [u["stage"] for u in final["usage"]] == ["intake", "investigator", "critic"]
    assert final["submission"]["form"]["annual_miles"] == 9000
    (amendment,) = final["amendments"]
    assert (amendment["before"], amendment["after"], amendment["by"]) == (None, 9000, "Asha")
    assert [c["finding"]["claim"] for c in final["checked"]] == ["The car is used for deliveries"]


def agents():
    return helpers.scripted_agents(find="Delivers food")


def test_pause_supply_refer_and_approve(tmp_path: Path):
    with helpers.client(tmp_path, agents()) as api:
        answer_and_approve(api, pause_for_miles(api))


def test_a_paused_case_survives_a_restart(tmp_path: Path):
    with helpers.client(tmp_path, agents()) as api:
        case_id = pause_for_miles(api)

    with helpers.client(tmp_path, agents()) as api:
        answer_and_approve(api, case_id)


def test_a_case_cut_off_mid_run_is_finished_after_a_restart(tmp_path: Path):
    with helpers.client(tmp_path, helpers.hanging_model()) as api:
        case_id = submit(api)

    with helpers.client(tmp_path, helpers.scripted_agents()) as api:
        assert settled(api, case_id)["status"] == "APPROVED"
