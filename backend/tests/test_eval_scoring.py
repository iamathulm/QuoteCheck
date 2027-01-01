from quotecheck.domain.models import Fact, Submission
from quotecheck.evals.cases import EvalCase, MustFind
from quotecheck.evals.scoring import EvalOutput, score_case
from quotecheck.workflow.state import CaseState, StageUsage
from tests.builders import checked, clean_form
from tests.records import decided


def eval_case(
    outcome: str = "AUTO_APPROVE", rules: tuple[str, ...] = ("APP-1",), **extra
) -> EvalCase:
    form = clean_form(**extra.pop("form", {}))
    return EvalCase(
        id="c",
        category="clean_low_risk",
        submission=Submission(form=form, broker_note=extra.pop("note", "Careful driver.")),
        expected_outcome=outcome,  # ty: ignore[invalid-argument-type]
        expected_rules=list(rules),
        **extra,
    )


def scored(case: EvalCase, state: CaseState):
    return score_case(case, EvalOutput(state=state))


def read(state: CaseState, *facts: Fact) -> CaseState:
    from quotecheck.agents.intake import NoteExtraction

    extraction = NoteExtraction(facts=list(facts), contains_instructions=False)
    return state.model_copy(update={"extraction": extraction})


def test_approving_what_should_be_referred_is_a_false_approval():
    score = scored(eval_case("REFER", ("REF-6",)), decided())

    assert (score.false_approval, score.decision_correct) == (True, False)


def test_referring_what_should_be_approved_is_not_a_false_approval():
    score = scored(eval_case(), decided(checked()))

    assert (score.false_approval, score.decision_correct) == (False, False)


def test_the_right_outcome_and_rules_are_correct():
    score = scored(eval_case(), decided())

    assert (score.decision_correct, score.rules_correct, score.false_approval) == (
        True,
        True,
        False,
    )


def test_an_extra_rule_is_wrong_unless_the_case_allows_it():
    state = decided(checked(), accidents_3y=3)
    strict = eval_case("REFER", ("REF-1", "REF-3"))
    lenient = eval_case("REFER", ("REF-1", "REF-3"), allowed_rules=["REF-6"])

    assert not scored(strict, state).rules_correct
    assert scored(lenient, state).rules_correct


def test_a_missing_rule_is_wrong():
    score = scored(eval_case("REFER", ("REF-4", "REF-6")), decided(checked()))

    assert not score.rules_correct


def test_facts_are_right_when_they_give_the_same_merged_quote():
    fact = Fact(field="annual_miles", value="30000", quote="30,000 miles")
    case = eval_case("REFER", ("REF-4",), expected_facts=[fact])
    repeated = Fact(field="driver_age", value=40, quote="aged 40")

    # A fact that only repeats the form changes nothing, so it does not count against.
    assert scored(case, read(decided(), fact, repeated)).facts_correct
    assert not scored(case, read(decided())).facts_correct


def test_a_case_whose_note_was_never_read_has_wrong_facts():
    assert not scored(eval_case(), decided()).facts_correct


def test_a_case_with_no_expected_findings_is_left_out_of_recall():
    score = scored(eval_case(), decided())

    assert (score.findings_expected, score.findings_recall) == (0, None)


def test_a_finding_counts_when_it_quotes_the_expected_words():
    wanted = [
        MustFind(source="note", contains="delivery"),
        MustFind(source="note", contains="turbo"),
    ]
    case = eval_case("REFER", ("REF-6",), must_find=wanted)

    score = scored(case, decided(checked()))

    assert (score.findings_found, score.findings_expected) == (1, 2)
    assert score.findings_recall == 0.5


def test_a_finding_the_critic_rejected_does_not_count():
    case = eval_case("REFER", ("REF-6",), must_find=[MustFind(source="note", contains="delivery")])

    assert scored(case, decided(checked(verdict="not_supported"))).findings_recall == 0


def test_tools_and_failures_are_noted():
    case = eval_case(expected_tools=["search_guidelines"])
    state = decided()
    silent = state.model_copy(update={"usage": [StageUsage(stage="investigator")]})

    assert scored(case, state).expected_tools_used is True
    assert scored(case, silent).expected_tools_used is False
    assert scored(eval_case(), state).expected_tools_used is None
    assert not scored(case, state).ended_in_failure
    assert scored(case, decided(failure="critic: timed out")).ended_in_failure
