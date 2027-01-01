"""Summarise a run: the same measures for each arm, with how uncertain they are."""

import statistics
from collections.abc import Sequence
from datetime import UTC, datetime
from math import sqrt
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from quotecheck.agents.model import PROMPT_VERSION
from quotecheck.domain.models import Outcome
from quotecheck.evals.arms import Arm
from quotecheck.evals.cases import Category, EvalCase, Split
from quotecheck.evals.runner import RunResult, RunSet
from quotecheck.evals.scoring import CaseScore, EvalOutput, score_case

# US dollars per million tokens (input, output) on Groq's paid plan.
# From https://console.groq.com/docs/models, read on 2026-12-30.
PRICES = {"groq:openai/gpt-oss-120b": (0.33, 0.71)}

LIMITATIONS = [
    "Every case is made up, and the same person wrote the cases and the rules. The results "
    "show how the two arms behave on this data, not how they would on real quotes.",
    "The samples are small, so read each rate with its 95% interval.",
    "Findings are matched by the words they quote, so whether a claim is well argued is "
    "not measured.",
    "Time is time spent in model requests. Waiting for rate limits is left out.",
    "The single agent has no critic, so all its findings count.",
    "A run that fails refers the case, which can count as a correct decision. Read the "
    "decisions together with the failures and the rules.",
]


class Rate(BaseModel):
    successes: int
    total: int
    rate: float | None
    low: float
    high: float


class ArmReport(BaseModel):
    false_approvals: Rate
    correct_decisions: Rate
    correct_rules: Rate
    correct_facts: Rate
    findings_found: Rate
    expected_tools: Rate
    failures: Rate
    requests: int
    input_tokens: int
    output_tokens: int
    # At the paid plan's prices. ``None`` for a model with no price listed here.
    cost_usd: float | None
    seconds_median: float | None


class ArmRow(BaseModel):
    score: CaseScore
    findings: list[str]
    failure: str | None


class Row(BaseModel):
    case_id: str
    category: Category
    repeat: int
    expected_outcome: Outcome
    expected_rules: list[str]
    arms: dict[str, ArmRow]


class Report(BaseModel):
    status: Literal["COMPLETE", "INCOMPLETE"]
    split: Split
    model: str
    prompt_version: str
    created_at: datetime
    repeat: int
    runs_done: int
    runs_planned: int
    arms: dict[str, ArmReport]
    by_category: dict[str, dict[str, Rate]]
    # Cases where the arms reached different outcomes or fired different rules.
    differences: list[str]
    cases: list[Row]
    limitations: list[str]


def wilson(successes: int, total: int) -> tuple[float, float]:
    """The 95% Wilson score interval, which behaves well for small samples."""
    if total == 0:
        return 0.0, 1.0
    z = 1.959964
    share = successes / total
    scale = 1 + z * z / total
    centre = (share + z * z / (2 * total)) / scale
    half = z * sqrt(share * (1 - share) / total + z * z / (4 * total * total)) / scale
    return max(0.0, centre - half), min(1.0, centre + half)


def _rate(successes: int, total: int) -> Rate:
    low, high = wilson(successes, total)
    share = successes / total if total else None
    return Rate(successes=successes, total=total, rate=share, low=low, high=high)


def _count(flags: Sequence[bool]) -> Rate:
    return _rate(sum(flags), len(flags))


def _arm(pairs: list[tuple[EvalCase, RunResult, CaseScore]], model: str) -> ArmReport:
    scores = [score for _, _, score in pairs]
    input_tokens = sum(result.input_tokens for _, result, _ in pairs)
    output_tokens = sum(result.output_tokens for _, result, _ in pairs)
    cost = None
    if model in PRICES:
        price_in, price_out = PRICES[model]
        cost = round((input_tokens * price_in + output_tokens * price_out) / 1_000_000, 4)
    return ArmReport(
        false_approvals=_count(
            [s.false_approval for c, _, s in pairs if c.expected_outcome != "AUTO_APPROVE"]
        ),
        correct_decisions=_count([s.decision_correct for s in scores]),
        correct_rules=_count([s.rules_correct for s in scores]),
        correct_facts=_count([s.facts_correct for s in scores]),
        findings_found=_rate(
            sum(s.findings_found for s in scores), sum(s.findings_expected for s in scores)
        ),
        expected_tools=_count(
            [s.expected_tools_used for s in scores if s.expected_tools_used is not None]
        ),
        failures=_count([s.ended_in_failure for s in scores]),
        requests=sum(result.requests for _, result, _ in pairs),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        seconds_median=(
            round(statistics.median(r.seconds for _, r, _ in pairs), 3) if pairs else None
        ),
    )


def _row(case: EvalCase, result: RunResult, score: CaseScore) -> ArmRow:
    findings = [
        f"{item.verdict.verdict}, {item.finding.severity}: {item.finding.claim}"
        for item in result.state.checked or []
    ]
    return ArmRow(score=score, findings=findings, failure=result.state.failure)


def build_report(
    run: RunSet,
    cases: Sequence[EvalCase],
    arms: Sequence[Arm],
    *,
    split: Split,
    model: str,
    repeat: int = 1,
    prompt_version: str = PROMPT_VERSION,
) -> Report:
    by_id = {case.id: case for case in cases}
    scored = [
        (by_id[r.case_id], r, score_case(by_id[r.case_id], EvalOutput(state=r.state)))
        for r in run.results
        if r.case_id in by_id and r.arm in arms
    ]

    rows: list[Row] = []
    for n in range(repeat):
        for case in cases:
            found = {r.arm: _row(c, r, s) for c, r, s in scored if (c.id, r.repeat) == (case.id, n)}
            if found:
                rows.append(
                    Row(
                        case_id=case.id,
                        category=case.category,
                        repeat=n,
                        expected_outcome=case.expected_outcome,
                        expected_rules=case.expected_rules,
                        arms=dict(found),
                    )
                )

    differences = [
        row.case_id
        for row in rows
        if len({(a.score.outcome, tuple(sorted(a.score.rules))) for a in row.arms.values()}) > 1
    ]
    by_category: dict[str, dict[str, Rate]] = {
        category: {
            str(arm): _count(
                [
                    s.decision_correct
                    for c, r, s in scored
                    if c.category == category and r.arm == arm
                ]
            )
            for arm in arms
        }
        for category in dict.fromkeys(case.category for case in cases)
    }
    planned = len(cases) * len(arms) * repeat
    limitations = list(LIMITATIONS)
    if repeat > 1:
        limitations.append(
            "Repeats of a case are not independent, so the intervals are too narrow."
        )
    return Report(
        status="COMPLETE" if len(scored) == planned else "INCOMPLETE",
        split=split,
        model=model,
        prompt_version=prompt_version,
        created_at=datetime.now(UTC),
        repeat=repeat,
        runs_done=len(scored),
        runs_planned=planned,
        arms={arm: _arm([p for p in scored if p[1].arm == arm], model) for arm in arms},
        by_category=by_category,
        differences=list(dict.fromkeys(differences)),
        cases=rows,
        limitations=limitations,
    )


def _share(rate: Rate) -> str:
    if rate.rate is None:
        return "none to measure"
    return f"{rate.successes} of {rate.total} ({rate.rate:.0%}, {rate.low:.0%} to {rate.high:.0%})"


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    lines = [head, ["---"] * len(head), *rows]
    return [f"| {' | '.join(line)} |" for line in lines]


_MEASURES = [
    ("False approvals", "false_approvals"),
    ("Correct decisions", "correct_decisions"),
    ("Correct rules", "correct_rules"),
    ("Correct facts from the note", "correct_facts"),
    ("Expected findings found", "findings_found"),
    ("Expected tools used", "expected_tools"),
    ("Ended in a failure", "failures"),
]


def to_markdown(report: Report) -> str:
    arms = list(report.arms)
    out = [f"# Eval results: {report.split} cases", ""]
    if report.status == "INCOMPLETE":
        out += [
            f"**INCOMPLETE: {report.runs_done} of {report.runs_planned} runs. "
            "These numbers are not a result.**",
            "",
        ]
    out += [
        f"- Model: `{report.model}`, prompt version {report.prompt_version}",
        f"- Date: {report.created_at:%Y-%m-%d}",
        f"- Runs: {report.runs_done} of {report.runs_planned}, repeats: {report.repeat}",
        "",
        "Each rate is shown with its 95% interval.",
        "",
    ]
    rows = [
        [label, *(_share(getattr(report.arms[arm], name)) for arm in arms)]
        for label, name in _MEASURES
    ]
    totals = list(report.arms.values())
    rows += [
        ["Model requests", *(str(a.requests) for a in totals)],
        ["Tokens in / out", *(f"{a.input_tokens:,} / {a.output_tokens:,}" for a in totals)],
        [
            "Estimated cost, paid plan",
            *("unknown" if a.cost_usd is None else f"${a.cost_usd:.4f}" for a in totals),
        ],
        [
            "Median model time per case",
            *("none" if a.seconds_median is None else f"{a.seconds_median:g}s" for a in totals),
        ],
    ]
    out += _table(["Measure", *arms], rows)

    out += ["", "## Correct decisions by category", ""]
    out += _table(
        ["Category", *arms],
        [
            [category, *(f"{r[a].successes} of {r[a].total}" for a in arms)]
            for category, r in report.by_category.items()
        ],
    )

    out += ["", "## Where the arms differ", ""]
    differing = [row for row in report.cases if row.case_id in report.differences]
    if differing:
        out += _table(
            ["Case", "Expected", *arms],
            [
                [
                    row.case_id,
                    f"{row.expected_outcome} ({', '.join(row.expected_rules)})",
                    *(
                        f"{row.arms[a].score.outcome} ({', '.join(row.arms[a].score.rules)})"
                        if a in row.arms
                        else "not run"
                        for a in arms
                    ),
                ]
                for row in differing
            ],
        )
    else:
        out.append("Nowhere, on the cases run.")

    out += ["", "## Limits of these results", "", *(f"- {text}" for text in report.limitations), ""]
    return "\n".join(out)


def write_report(report: Report, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{report.split}.json").write_text(
        report.model_dump_json(indent=2), encoding="utf-8", newline="\n"
    )
    (folder / f"{report.split}.md").write_text(to_markdown(report), encoding="utf-8", newline="\n")
