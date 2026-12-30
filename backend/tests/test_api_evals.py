from pathlib import Path

from tests import api as helpers
from tests.api import BROKER


def test_returns_the_committed_report(tmp_path: Path):
    (tmp_path / "heldout.json").write_text('{"status": "COMPLETE"}', encoding="utf-8")

    with helpers.client(tmp_path, helpers.scripted_agents(), evals_results_dir=tmp_path) as api:
        response = api.get("/api/evals/latest", headers=BROKER)
        unsigned = api.get("/api/evals/latest")

    assert response.json() == {"status": "COMPLETE"}
    assert unsigned.status_code == 401


def test_there_is_nothing_to_show_until_a_report_exists(tmp_path: Path):
    with helpers.client(tmp_path, helpers.scripted_agents(), evals_results_dir=tmp_path) as api:
        response = api.get("/api/evals/latest", headers=BROKER)

    assert response.status_code == 404
