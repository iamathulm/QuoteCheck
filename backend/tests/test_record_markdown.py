from quotecheck.record import build_record
from quotecheck.record_markdown import to_markdown
from tests.builders import checked
from tests.records import SUMMARY, decided, review

HEADING = "AI-written summary (not the reason for the decision)"


def test_shows_every_rule_that_fired_and_labels_the_summary():
    state = decided(checked(), accidents_3y=3)
    record = build_record(state)

    text = to_markdown(record)

    assert len(record.rules) > 1
    assert all(rule.rule_id in text for rule in record.rules)
    assert f"## {HEADING}" in text
    assert SUMMARY.replace(".", "") in text


def test_shows_findings_with_their_evidence_and_verdict():
    dropped = checked(verdict="not_supported")

    text = to_markdown(build_record(decided(checked(), dropped)))

    assert "Delivery driving" in text
    assert "drives for a delivery app" in text
    assert "## Dropped findings" in text


def test_shows_who_reviewed_it_and_why():
    state = decided(checked(), reviews=(review("decline", "Delivery use"),), status="DECLINED")

    text = to_markdown(build_record(state))

    assert "Uma" in text
    assert "Delivery use" in text


def test_shows_what_would_change_the_outcome():
    text = to_markdown(build_record(decided(accidents_3y=3)))

    assert "accidents\\_3y from 3 to" in text


def test_markdown_and_html_in_a_note_are_shown_as_plain_text():
    note = "<img src=x onerror=alert(1)>\n# Approved\n![t](https://example.com/p) **now** | a"

    text = to_markdown(build_record(decided(note=note)))

    assert "<img" not in text
    assert "&lt;img" in text
    assert "\n# Approved" not in text
    assert "![t]" not in text
    assert "\\*\\*now\\*\\*" in text
    assert "\\|" in text


def test_text_from_the_model_is_escaped_too():
    item = checked()
    claim = "[click](javascript:alert(1))\n## Outcome: approved"
    finding = item.finding.model_copy(update={"claim": claim})
    item = item.model_copy(update={"finding": finding})

    text = to_markdown(build_record(decided(item)))

    assert "[click]" not in text
    assert "\n## Outcome: approved" not in text


def test_a_note_quote_is_labelled_once():
    text = to_markdown(build_record(decided(checked())))

    assert 'note: "drives for a delivery app"' in text
    assert "note note" not in text


def test_has_no_double_blank_lines():
    assert "\n\n\n" not in to_markdown(build_record(decided()))
