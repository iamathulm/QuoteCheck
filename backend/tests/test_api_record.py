from pathlib import Path

from tests import api as helpers
from tests.api import BROKER, quote, settled, submit


def test_a_decided_case_comes_with_its_record(tmp_path: Path):
    with helpers.client(tmp_path, helpers.scripted_agents()) as api:
        case_id = submit(api, quote())
        case = settled(api, case_id)

    record = case["record"]
    assert record["outcome"] == "AUTO_APPROVE"
    assert record["closed_by"] == "rules"
    assert record["trace_id"] == case["trace_id"]


def test_a_running_case_has_no_record(tmp_path: Path):
    with helpers.client(tmp_path, helpers.hanging_model()) as api:
        case_id = submit(api, quote())
        case = api.get(f"/api/cases/{case_id}", headers=BROKER).json()
        markdown = api.get(f"/api/cases/{case_id}/record.md", headers=BROKER)

    assert (case["status"], case["record"]) == ("RUNNING", None)
    assert markdown.status_code == 409


def test_the_record_can_be_read_as_markdown(tmp_path: Path):
    with helpers.client(tmp_path, helpers.scripted_agents()) as api:
        case_id = submit(api, quote())
        settled(api, case_id)
        response = api.get(f"/api/cases/{case_id}/record.md", headers=BROKER)
        missing = api.get("/api/cases/nope/record.md", headers=BROKER)
        unsigned = api.get(f"/api/cases/{case_id}/record.md")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert response.text.startswith("# Decision record for ")
    assert (missing.status_code, unsigned.status_code) == (404, 401)
