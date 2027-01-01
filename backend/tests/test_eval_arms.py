from datetime import date

import pytest

from quotecheck.domain.models import Fact, PriorQuote
from quotecheck.evals.arms import ARMS, run_arm
from quotecheck.evals.scoring import score_case
from tests.builders import clean_form, finding
from tests.eval_models import Answers
from tests.test_eval_scoring import eval_case

NOTE = "Delivers food at weekends."
BUSINESS = Fact(field="vehicle_use", value="business", quote="Delivers food")


@pytest.mark.parametrize("arm", ARMS)
async def test_each_arm_decides_with_the_same_rules(arm):
    case = eval_case("REFER", ("REF-4", "REF-6"), note=NOTE)
    answers = Answers(facts=[BUSINESS], findings=[finding()])

    output = await run_arm(case, arm, answers.model)

    assert output.state.status == "AWAITING_REVIEW"
    assert score_case(case, output).rules_correct
    assert output.state.model == "scripted"


async def test_the_single_arm_is_one_agent_whose_findings_all_count():
    answers = Answers(findings=[finding()])

    output = await run_arm(eval_case(note=NOTE), "single", answers.model)

    assert answers.calls == 1
    assert [usage.stage for usage in output.state.usage] == ["single"]
    assert [item.verdict.verdict for item in output.state.checked or []] == ["supported"]


async def test_the_workflow_arm_runs_three_agents():
    answers = Answers()

    output = await run_arm(eval_case(note=NOTE), "workflow", answers.model)

    stages = [usage.stage for usage in output.state.usage]
    assert stages == ["intake", "investigator", "critic"]


@pytest.mark.parametrize("arm", ARMS)
async def test_both_arms_see_the_earlier_quotes_newest_first(arm):
    priors = [
        PriorQuote(submitted_on=date(2026, 3, 1), form=clean_form(citations_3y=2)),
        PriorQuote(submitted_on=date(2026, 9, 1), form=clean_form(citations_3y=1)),
    ]
    answers = Answers(tool="get_prior_quotes")

    output = await run_arm(eval_case(prior_quotes=priors), arm, answers.model)

    seen = answers.tool_results[0]
    assert [prior.submitted_on for prior in seen] == [date(2026, 9, 1), date(2026, 3, 1)]
    assert [prior.form.citations_3y for prior in seen] == [1, 2]
    assert "get_prior_quotes" in [tool for u in output.state.usage for tool in u.tool_calls]


@pytest.mark.parametrize("arm", ARMS)
async def test_a_stage_that_takes_too_long_refers_the_case(arm):
    from tests.api import hanging_model

    output = await run_arm(eval_case(note=NOTE), arm, hanging_model(), timeout_s=0.05)

    assert output.state.decision is not None
    assert output.state.decision.outcome == "REFER"
    assert "timed out" in (output.state.failure or "")
