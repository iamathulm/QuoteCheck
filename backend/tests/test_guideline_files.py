import re
from pathlib import Path

import quotecheck.guidelines
from quotecheck.domain.rules import RULES

FILES = sorted(Path(quotecheck.guidelines.__path__[0]).glob("*.md"))

# Pipeline safety rules, not underwriting guidance an agent would look up.
NOT_GUIDANCE = {"REF-5", "REF-7", "REF-8", "APP-1"}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_there_are_twelve_guidelines():
    assert [path.stem for path in FILES] == [f"GL-{number:02}" for number in range(1, 13)]


def test_each_guideline_has_a_title_rules_and_a_made_up_notice():
    for path in FILES:
        lines = read(path).splitlines()
        assert lines[0].startswith(f"# {path.stem}: "), path.name
        assert lines[2].startswith("Rules: "), path.name
        assert "Made up for this project. Not real underwriting guidance." in lines, path.name


def test_each_guideline_only_cites_real_rules():
    for path in FILES:
        cited = read(path).splitlines()[2].removeprefix("Rules: ").split(", ")
        assert set(cited) <= set(RULES), path.name


def test_every_underwriting_rule_is_explained_by_a_guideline():
    cited = {rule for path in FILES for rule in re.findall(r"[A-Z]{3}-\d", read(path))}

    assert set(RULES) - NOT_GUIDANCE <= cited


def test_guidelines_are_short_enough_to_fit_the_token_budget():
    for path in FILES:
        assert len(read(path)) <= 800, path.name
