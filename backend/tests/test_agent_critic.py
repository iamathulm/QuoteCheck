import pytest

from quotecheck.agents.critic import Critique, combine, critique
from quotecheck.agents.investigator import Investigation
from quotecheck.agents.tools import AgentDeps
from quotecheck.domain.models import EvidenceRef, Submission, Verdict, VerdictValue
from quotecheck.domain.rules import decide
from quotecheck.guidelines.index import GuidelineIndex
from tests.builders import clean_form, finding, merged
from tests.scripted import Script

INVESTIGATION = Investigation(
    findings=[
        finding(
            "F-1",
            evidence=[
                EvidenceRef(source="note", ref="note", quote="Delivers food"),
                EvidenceRef(source="guideline", ref="GL-08", quote="Uber or Lyft"),
            ],
        ),
        finding("F-2"),
    ],
    summary="Delivery work.",
)


def case() -> AgentDeps:
    note = "Delivers food. Licence was suspended last year."
    return AgentDeps(
        submission=Submission(form=clean_form(), broker_note=note),
        quote=merged(),
        guidelines=GuidelineIndex.load(),
        prior_quotes=[],
    )


def opinion(finding_id: str, verdict: VerdictValue = "supported") -> Verdict:
    return Verdict(finding_id=finding_id, verdict=verdict, reason="Checked")


def answer(*ids: str, missed=()) -> Critique:
    return Critique(verdicts=[opinion(i) for i in ids], missed=list(missed))


GOOD = answer("F-1", "F-2")


async def test_returns_one_verdict_per_finding():
    result = await critique(case(), INVESTIGATION, Script(GOOD).model)

    assert [v.finding_id for v in result.output.verdicts] == ["F-1", "F-2"]
    assert result.requests == 1


@pytest.mark.parametrize(
    "ids",
    [("F-1",), ("F-1", "F-2", "F-3"), ("F-1", "F-1", "F-2")],
    ids=["missing", "extra", "repeated"],
)
async def test_wrong_verdicts_are_sent_back(ids: tuple[str, ...]):
    script = Script(answer(*ids), GOOD)

    result = await critique(case(), INVESTIGATION, script.model)

    assert result.requests == 2


async def test_bad_evidence_on_a_missed_finding_is_sent_back():
    missed = finding("M-1", quote="drives a taxi")
    script = Script(answer("F-1", "F-2", missed=[missed]), GOOD)

    assert (await critique(case(), INVESTIGATION, script.model)).requests == 2


async def test_the_critic_sees_the_findings_and_the_cited_guideline():
    script = Script(GOOD)

    await critique(case(), INVESTIGATION, script.model)

    assert "The car is used for deliveries" in script.prompt()
    assert "Made up for this project" in script.prompt()
    assert "Licence was suspended" in script.prompt()
    assert script.tool_names == []


def test_combining_keeps_the_order_and_marks_the_origin():
    missed = finding("M-1", quote="suspended")
    combined = combine(
        INVESTIGATION,
        Critique(verdicts=[opinion("F-2", "unsure"), opinion("F-1")], missed=[missed]),
    )

    assert [(c.finding.id, c.origin, c.verdict.verdict) for c in combined] == [
        ("F-1", "investigator", "supported"),
        ("F-2", "investigator", "unsure"),
        ("C-M-1", "critic", "supported"),
    ]
    assert combined[-1].verdict.finding_id == "C-M-1"


def test_a_missed_finding_never_shares_an_id():
    investigation = Investigation(findings=[finding("C-F-1"), finding("F-1")], summary="")
    reply = answer("C-F-1", "F-1", missed=[finding("F-1"), finding("F-1")])

    ids = [c.finding.id for c in combine(investigation, reply)]

    assert len(ids) == len(set(ids)) == 4


def test_a_missed_finding_sends_the_quote_to_a_person():
    investigation = Investigation(findings=[], summary="")
    reply = Critique(verdicts=[], missed=[finding("M-1")])

    decision = decide(merged(), combine(investigation, reply))

    assert decision.outcome == "REFER"
    assert [hit.rule_id for hit in decision.hits] == ["REF-6"]


async def test_the_critic_is_told_scored_values_are_not_missed_facts():
    script = Script(GOOD)

    await critique(case(), INVESTIGATION, script.model)

    assert "already score" in script.instructions
