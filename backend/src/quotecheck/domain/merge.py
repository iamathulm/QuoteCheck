"""Combine the broker's form with the facts read from the note."""

from pydantic import ValidationError

from quotecheck.domain.models import (
    FORM_FIELDS,
    Conflict,
    Fact,
    FormField,
    MergedQuote,
    QuoteForm,
)


def _parse(field: FormField, value: int | str) -> int | str | None:
    """The value as the form would store it, or ``None`` if the field cannot hold it."""
    if isinstance(value, str):
        value = value.strip().lower()
    try:
        form = QuoteForm.model_validate({"applicant_ref": "-", field: value})
    except ValidationError:
        return None
    return getattr(form, field)


def merge(form: QuoteForm, facts: list[Fact]) -> MergedQuote:
    """Fill blank fields from the note and record every disagreement."""
    conflicts: list[Conflict] = []
    filled: dict[FormField, int | str] = {}

    for field in FORM_FIELDS:
        current = getattr(form, field)
        said: dict[int | str, Fact] = {}
        unusable: list[Fact] = []
        for fact in (fact for fact in facts if fact.field == field):
            value = _parse(field, fact.value)
            if value is None:
                unusable.append(fact)
            else:
                said.setdefault(value, fact)

        if current is not None:
            disagreeing = [(value, fact) for value, fact in said.items() if value != current]
        else:
            disagreeing = list(said.items()) if len(said) > 1 else []
        disagreeing += [(fact.value, fact) for fact in unusable]

        conflicts += [
            Conflict(field=field, form_value=current, note_value=value, quote=fact.quote)
            for value, fact in disagreeing
        ]
        if current is None and len(said) == 1 and not unusable:
            filled[field] = next(iter(said))

    merged = form.model_copy(update={str(field): value for field, value in filled.items()})
    return MergedQuote(
        form=merged,
        conflicts=conflicts,
        missing=[field for field in FORM_FIELDS if getattr(merged, field) is None],
        filled_from_note=list(filled),
    )
