import pytest

from quotecheck.agents.critic import Critique
from quotecheck.agents.intake import NoteExtraction
from quotecheck.agents.investigator import Investigation
from quotecheck.agents.smoke import main
from quotecheck.domain.models import Fact, Verdict
from tests.builders import finding
from tests.scripted import Script

FACT = Fact(field="annual_miles", value=18000, quote="about 18,000 miles a year")
EXTRACTION = NoteExtraction(facts=[FACT], contains_instructions=False)
INVESTIGATION = Investigation(findings=[finding(quote="Delivers food")], summary="Delivery work.")
CRITIQUE = Critique(
    verdicts=[Verdict(finding_id="F-1", verdict="supported", reason="The note says so")],
    missed=[],
)


def test_prints_the_results_and_the_request_count(capsys: pytest.CaptureFixture[str]):
    code = main(Script(EXTRACTION, INVESTIGATION, CRITIQUE).model)

    printed = capsys.readouterr().out
    assert code == 0
    assert "The car is used for deliveries" in printed
    assert "REFER" in printed
    assert "Model requests: 3" in printed


def test_a_failed_stage_is_reported(capsys: pytest.CaptureFixture[str]):
    bad = NoteExtraction(
        facts=[Fact(field="driver_age", value=1, quote="invented")], contains_instructions=False
    )

    code = main(Script(bad).model)

    assert code == 1
    assert "Failed" in capsys.readouterr().out
