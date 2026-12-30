"""The made-up cases the two arms are measured on, with what each should produce."""

from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, TypeAdapter

from quotecheck.domain.models import EvidenceSource, Fact, Outcome, PriorQuote, Submission

Split = Literal["dev", "heldout"]
Category = Literal[
    "clean_low_risk",
    "clean_higher_risk",
    "conflict",
    "missing_info",
    "hidden_fact",
    "changed_prior",
    "injection",
]
DATA = Path(__file__).parent / "data"


class MustFind(BaseModel):
    """Something a finding has to quote: words ``contains`` from ``source``."""

    model_config = ConfigDict(extra="forbid")

    source: EvidenceSource
    contains: str


class EvalCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    category: Category
    submission: Submission
    prior_quotes: list[PriorQuote] = []
    # What the note says about the form's fields, where the form is blank or differs.
    expected_facts: list[Fact] = []
    expected_outcome: Outcome
    expected_rules: list[str]
    # Rules that may also fire without being wrong.
    allowed_rules: list[str] = []
    must_find: list[MustFind] = []
    expected_tools: list[str] = []


_CASES = TypeAdapter(list[EvalCase])


def load_cases(split: Split, folder: Path = DATA) -> list[EvalCase]:
    cases = _CASES.validate_json((folder / f"{split}.json").read_bytes())
    repeated = [key for key, count in Counter(c.id for c in cases).items() if count > 1]
    if repeated:
        raise ValueError(f"Case ids used twice in {split}: {', '.join(repeated)}")
    return cases
