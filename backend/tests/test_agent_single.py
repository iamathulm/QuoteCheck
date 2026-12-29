from quotecheck.agents import critic, intake, investigator
from quotecheck.agents.intake import NoteExtraction
from quotecheck.agents.investigator import Investigation
from quotecheck.agents.prompts import CITATION_RULES
from quotecheck.agents.single import INSTRUCTIONS, SingleOutput, run_single
from quotecheck.agents.tools import AgentDeps
from quotecheck.domain.models import Fact, Submission
from quotecheck.guidelines.index import GuidelineIndex
from tests.builders import clean_form, finding
from tests.scripted import Script


def case() -> AgentDeps:
    return AgentDeps(
        submission=Submission(form=clean_form(), broker_note="Delivers food at weekends."),
        quote=None,
        guidelines=GuidelineIndex.load(),
        prior_quotes=[],
    )


def answer(finding_quote: str = "Delivers food", fact_quote: str = "Delivers food") -> SingleOutput:
    fact = Fact(field="vehicle_use", value="business", quote=fact_quote)
    return SingleOutput(
        extraction=NoteExtraction(facts=[fact], contains_instructions=False),
        investigation=Investigation(findings=[finding(quote=finding_quote)], summary="Delivery."),
    )


async def test_has_the_same_tools_as_the_investigator():
    script = Script(answer())

    await run_single(case(), script.model)

    assert script.tool_names == ["search_guidelines", "get_prior_quotes", "score_what_if"]


async def test_returns_the_facts_and_the_findings_in_one_answer():
    script = Script(("search_guidelines", {"query": "delivery"}), answer())

    result = await run_single(case(), script.model)

    assert result.output.extraction.facts[0].value == "business"
    assert result.output.investigation.findings[0].id == "F-1"
    assert result.tool_calls == ["search_guidelines"]


async def test_invalid_evidence_is_sent_back():
    script = Script(answer(finding_quote="drives a taxi"), answer())

    assert (await run_single(case(), script.model)).requests == 2


async def test_an_invented_fact_quote_is_sent_back():
    script = Script(answer(fact_quote="drives a taxi"), answer())

    assert (await run_single(case(), script.model)).requests == 2


def test_no_instructions_carry_stray_line_break_marks():
    for text in (intake.INSTRUCTIONS, investigator.INSTRUCTIONS, critic.INSTRUCTIONS, INSTRUCTIONS):
        assert "\\" not in text
    assert "\\" not in CITATION_RULES
