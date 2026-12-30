"""Write a decision record as Markdown.

Notes, claims, quotes and reasons come from people or a model, so all of them are
escaped and kept on one line. None of them can add a heading, a link or HTML.
"""

import re

from quotecheck.domain.models import CheckedFinding
from quotecheck.record import DecisionRecord

_SPECIAL = re.compile(r"([\\`*_\[\]#|~])")
_LIST_MARKER = re.compile(r"^([-+=]|\d+[.)])")


def _text(value: object) -> str:
    line = " ".join(str(value).split())
    line = _SPECIAL.sub(r"\\\1", line)
    line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return _LIST_MARKER.sub(lambda found: "\\" + found[1], line) if line else "none"


def _finding(item: CheckedFinding) -> list[str]:
    finding, verdict = item.finding, item.verdict
    lines = [
        f"- **{_text(finding.claim)}** ({finding.severity}, raised by the {item.origin})",
        f"  - Critic: {_text(verdict.verdict)}. {_text(verdict.reason)}",
    ]
    for ref in finding.evidence:
        where = ref.source if ref.ref == ref.source else f"{ref.source} {ref.ref}"
        lines.append(f'  - {_text(where)}: "{_text(ref.quote)}"')
    return lines


def _section(title: str, lines: list[str]) -> list[str]:
    return [f"## {title}", "", *(lines or ["None."]), ""]


def to_markdown(record: DecisionRecord) -> str:
    closed = "not closed yet"
    if record.closed_by is not None and record.closed_at is not None:
        closed = f"{_text(record.closed_by)} on {record.closed_at:%Y-%m-%d %H:%M} UTC"
    out = [
        f"# Decision record for {_text(record.applicant_ref)}",
        "",
        f"- Case: {record.case_id}",
        f"- Outcome of the rules: {record.outcome}",
        f"- Status: {record.status}",
        f"- Closed by: {closed}",
        f"- Submitted by {_text(record.created_by)} on {record.created_at:%Y-%m-%d %H:%M} UTC",
        "",
    ]

    rules = [f"- {r.rule_id}: {_text(r.explanation)}" for r in record.rules]
    out += _section("Rules that fired", rules)

    risk = []
    if record.risk is not None:
        risk = [f"{record.risk.tier}, {record.risk.points} points"]
        points = [f"- {r.rule_id} (+{r.points}): {_text(r.explanation)}" for r in record.risk.hits]
        risk += ["", *points] if points else []
    out += _section("Risk", risk)

    form = [
        f"- {_text(name)}: {_text('blank' if value is None else value)}"
        for name, value in record.form.model_dump().items()
    ]
    if record.filled_from_note:
        form.append(f"- Filled from the note: {_text(', '.join(record.filled_from_note))}")
    out += _section("Quote", form)
    out += _section("Broker's note", [f"> {_text(record.broker_note)}"])

    out += _section(
        "Disagreements between note and form",
        [
            f"- {_text(c.field)}: form says {_text(c.form_value)}, note says "
            f'{_text(c.note_value)} ("{_text(c.quote)}")'
            for c in record.conflicts
        ],
    )
    if record.amendments:
        out += _section(
            "Changed after submitting",
            [
                f"- {_text(a.field)} from {_text(a.before)} to {_text(a.after)} by {_text(a.by)}"
                for a in record.amendments
            ],
        )

    out += _section("Findings", [line for item in record.findings for line in _finding(item)])
    out += _section(
        "Dropped findings", [line for item in record.dropped for line in _finding(item)]
    )
    if record.unchecked:
        out += _section(
            "Findings the critic did not check",
            [f"- {_text(item.claim)} ({item.severity})" for item in record.unchecked],
        )

    changes = [
        "- "
        + " and ".join(
            f"{_text(c.field)} from {_text(c.current)} to {_text(c.needed)}" for c in suggestion
        )
        for suggestion in record.changes
    ]
    if record.no_changes_reason:
        changes = [record.no_changes_reason]
    out += _section("What would have led to approval", changes)

    reviews = [
        f"- {_text(r.reviewer)}: {_text(r.action)} on {r.at:%Y-%m-%d %H:%M} UTC. "
        f"{_text(r.note or ', '.join(r.fields))}"
        for r in record.reviews
    ]
    out += _section("Reviews", reviews)

    summary = _text(record.ai_summary) if record.ai_summary else "None."
    out += _section("AI-written summary (not the reason for the decision)", [summary])

    usage = record.usage
    how = [
        f"- Model: {_text(record.model)}, prompt version {_text(record.prompt_version)}",
        f"- {usage.requests} model requests, {usage.tool_calls} tool calls, "
        f"{usage.input_tokens} tokens in, {usage.output_tokens} out, {usage.seconds:g} seconds",
        f"- Trace: {_text(record.trace_id)}",
    ]
    if record.failure:
        how.append(f"- Failed step: {_text(record.failure)}")
    out += _section("How it was produced", how)
    return "\n".join(out)
