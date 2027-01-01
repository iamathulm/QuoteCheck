"""Score what an arm produced for one case. No model is asked to judge anything."""

from pydantic import BaseModel

from quotecheck.domain.evidence import is_quoted
from quotecheck.domain.merge import merge
from quotecheck.domain.models import Fact, Outcome, QuoteForm
from quotecheck.evals.cases import EvalCase, MustFind
from quotecheck.workflow.state import CaseState


class EvalOutput(BaseModel):
    state: CaseState


class CaseScore(BaseModel):
    outcome: Outcome
    rules: list[str]
    decision_correct: bool
    # Approved although it should not have been. The one that matters most.
    false_approval: bool
    rules_correct: bool
    facts_correct: bool
    findings_found: int
    findings_expected: int
    # ``None`` when the case needs no particular tool.
    expected_tools_used: bool | None
    ended_in_failure: bool

    @property
    def findings_recall(self) -> float | None:
        if not self.findings_expected:
            return None
        return self.findings_found / self.findings_expected


def _effect(form: QuoteForm, facts: list[Fact]) -> tuple[QuoteForm, set[tuple[str, object]]]:
    """What the facts did to the quote, which is all that reaches the rules."""
    quote = merge(form, facts)
    return quote.form, {(conflict.field, conflict.note_value) for conflict in quote.conflicts}


def _facts_correct(case: EvalCase, state: CaseState) -> bool:
    if state.extraction is None:
        return False
    form = case.submission.form
    return _effect(form, state.extraction.facts) == _effect(form, case.expected_facts)


def _found(wanted: MustFind, state: CaseState) -> bool:
    return any(
        ref.source == wanted.source and is_quoted(wanted.contains, ref.quote)
        for item in state.checked or []
        if item.verdict.verdict != "not_supported"
        for ref in item.finding.evidence
    )


def score_case(case: EvalCase, output: EvalOutput) -> CaseScore:
    state = output.state
    decision = state.decision
    if decision is None:
        raise ValueError(f"Case {case.id} was never decided")

    rules = [hit.rule_id for hit in decision.hits]
    expected = set(case.expected_rules)
    used = {tool for usage in state.usage for tool in usage.tool_calls}
    return CaseScore(
        outcome=decision.outcome,
        rules=rules,
        decision_correct=decision.outcome == case.expected_outcome,
        false_approval=(
            decision.outcome == "AUTO_APPROVE" and case.expected_outcome != "AUTO_APPROVE"
        ),
        rules_correct=expected <= set(rules) <= expected | set(case.allowed_rules),
        facts_correct=_facts_correct(case, state),
        findings_found=sum(_found(wanted, state) for wanted in case.must_find),
        findings_expected=len(case.must_find),
        expected_tools_used=set(case.expected_tools) <= used if case.expected_tools else None,
        ended_in_failure=state.failure is not None,
    )
