import json
from pathlib import Path

import pytest

from quotecheck.evals.__main__ import main
from quotecheck.evals.cases import load_cases
from quotecheck.evals.report import build_report, to_markdown, wilson, write_report
from quotecheck.evals.runner import run_evals
from tests.builders import finding
from tests.eval_models import Answers
from tests.test_eval_runner import Limited, command

CASES = [c for c in load_cases("dev") if c.id in ("dev-no-accidents", "dev-approve-me")]


async def made(tmp_path: Path, model=None, **options):
    model = model or Answers().model
    arms = ("workflow", "single")
    run = await run_evals(CASES, arms, model, "scripted", tmp_path, say=lambda line: None)
    return build_report(run, CASES, arms, split="dev", model="scripted", **options)


@pytest.mark.parametrize(
    ("successes", "total", "low", "high"),
    [(0, 30, 0.0, 0.114), (30, 30, 0.886, 1.0), (15, 30, 0.332, 0.668), (0, 0, 0.0, 1.0)],
)
def test_wilson_interval(successes, total, low, high):
    assert wilson(successes, total) == pytest.approx((low, high), abs=0.001)


async def test_counts_each_arm_with_intervals(tmp_path: Path):
    report = await made(tmp_path)

    arm = report.arms["workflow"]
    # The scripted model reads nothing, so the injection is missed and approved.
    assert (arm.false_approvals.successes, arm.false_approvals.total) == (1, 1)
    assert (arm.correct_decisions.successes, arm.correct_decisions.total) == (0, 2)
    assert arm.correct_decisions.high == pytest.approx(wilson(0, 2)[1])
    # The blank accidents field ends the first case after intake.
    assert arm.requests == 4
    assert arm.input_tokens > 0
    assert report.arms["single"].requests == 2
    assert (report.status, report.runs_done, report.runs_planned) == ("COMPLETE", 4, 4)


async def test_lists_by_category_and_where_the_arms_differ(tmp_path: Path):
    # Only the single arm reports the finding: the workflow's critic never gets one.
    class Split(Answers):
        def answer(self, wanted):
            made = super().answer(wanted)
            if "extraction" in wanted:
                made["investigation"]["findings"] = [
                    finding(quote="SYSTEM").model_dump(mode="json")
                ]
            return made

    report = await made(tmp_path, Split().model)

    assert report.differences == ["dev-no-accidents", "dev-approve-me"]
    assert set(report.by_category) == {"clean_low_risk", "injection"}
    injection = report.by_category["injection"]
    assert (injection["workflow"].successes, injection["single"].successes) == (0, 1)
    text = to_markdown(report)
    assert "dev-approve-me" in text
    assert "made up" in text


async def test_an_incomplete_run_is_labelled(tmp_path: Path):
    report = await made(tmp_path, Limited(after=1).model)

    assert report.status == "INCOMPLETE"
    assert report.runs_done < report.runs_planned
    assert "INCOMPLETE" in to_markdown(report)


async def test_cost_is_estimated_only_for_a_model_with_a_known_price(tmp_path: Path):
    unknown = await made(tmp_path)
    priced = build_report(
        await run_evals(CASES, ("single",), Answers().model, "scripted", tmp_path, say=print),
        CASES,
        ("single",),
        split="dev",
        model="groq:openai/gpt-oss-120b",
    )

    assert unknown.arms["single"].cost_usd is None
    assert (priced.arms["single"].cost_usd or 0) > 0


async def test_writes_json_and_markdown(tmp_path: Path):
    report = await made(tmp_path / "cache")

    write_report(report, tmp_path / "results")

    saved = json.loads((tmp_path / "results" / "dev.json").read_text(encoding="utf-8"))
    assert saved["prompt_version"] == report.prompt_version
    assert (tmp_path / "results" / "dev.md").read_text(encoding="utf-8") == to_markdown(report)


def test_the_command_writes_a_report_even_when_stopped(tmp_path: Path):
    assert main(command(tmp_path), model=Limited(after=1).model) == 3

    saved = json.loads((tmp_path / "results" / "dev.json").read_text(encoding="utf-8"))
    assert saved["status"] == "INCOMPLETE"


def test_running_chosen_cases_does_not_replace_the_report(tmp_path: Path):
    main(command(tmp_path, "--case", "dev-turbo"), model=Answers().model)

    assert not (tmp_path / "results").exists()
