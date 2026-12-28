"""What would have to differ for a referred quote to be approved."""

from itertools import combinations, product

from pydantic import BaseModel

from quotecheck.domain.models import CheckedFinding, FormField, MergedQuote
from quotecheck.domain.rules import HIGH_VALUE, decide

MAX_SUGGESTIONS = 3

# Only things a customer could plausibly be different on. Never age or experience.
CHANGEABLE: tuple[FormField, ...] = (
    "accidents_3y",
    "citations_3y",
    "annual_miles",
    "vehicle_use",
    "vehicle_value",
)


class Change(BaseModel):
    field: FormField
    current: int | str
    needed: int | str


def _options(quote: MergedQuote, field: FormField) -> list[Change]:
    """Lower-risk values for one field, the closest to the current value first."""
    current = getattr(quote.form, field)
    needed: list[int | str] = []
    match field, current:
        case (("accidents_3y" | "citations_3y"), int()):
            needed = list(range(current - 1, -1, -1))
        case "annual_miles", int():
            needed = [miles for miles in (35_000, 20_000) if miles < current]
        case "vehicle_use", "business":
            needed = ["commute"]
        case "vehicle_value", int() if current > HIGH_VALUE:
            needed = [HIGH_VALUE]
    return [Change(field=field, current=current, needed=value) for value in needed]


def what_would_change(
    quote: MergedQuote,
    findings: list[CheckedFinding],
    *,
    note_has_instructions: bool = False,
) -> list[list[Change]]:
    """Up to three smallest sets of changes that would get the quote approved."""

    def approves(changes: tuple[Change, ...]) -> bool:
        form = quote.form.model_copy(update={str(c.field): c.needed for c in changes})
        decision = decide(
            quote.model_copy(update={"form": form}),
            findings,
            note_has_instructions=note_has_instructions,
        )
        return decision.outcome == "AUTO_APPROVE"

    if approves(()):
        return []

    suggestions: list[list[Change]] = []
    solved_alone: set[FormField] = set()
    for size in (1, 2):
        for fields in combinations(CHANGEABLE, size):
            if solved_alone.intersection(fields):
                continue
            choices = [list(enumerate(_options(quote, field))) for field in fields]
            # Smallest total step away from the current values first.
            for choice in sorted(product(*choices), key=lambda c: sum(step for step, _ in c)):
                changes = tuple(change for _, change in choice)
                if approves(changes):
                    suggestions.append(list(changes))
                    if size == 1:
                        solved_alone.add(fields[0])
                    break
    return suggestions[:MAX_SUGGESTIONS]
