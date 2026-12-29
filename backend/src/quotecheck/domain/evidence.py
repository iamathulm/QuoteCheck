"""Check that quoted evidence really appears in the source it names."""

import re
import unicodedata
from dataclasses import dataclass

from quotecheck.domain.models import FORM_FIELDS, EvidenceRef, PriorQuote, QuoteForm

_PUNCTUATION = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
    }
)


@dataclass(frozen=True)
class Sources:
    """Everything a piece of evidence may quote from."""

    note: str
    form: QuoteForm
    guidelines: dict[str, str]
    prior_quotes: list[PriorQuote]


def normalise(text: str) -> str:
    """Remove differences in spacing, quote marks, dashes and case."""
    text = unicodedata.normalize("NFKC", text).translate(_PUNCTUATION)
    return " ".join(text.split()).casefold()


def _contains(text: str, quote: str) -> bool:
    """Whether ``text`` contains ``quote`` without cutting a word or number in half."""
    start = r"(?<!\w)" if re.match(r"\w", quote) else ""
    end = r"(?!\w)" if re.search(r"\w$", quote) else ""
    return re.search(start + re.escape(quote) + end, text) is not None


def is_quoted(quote: str, text: str) -> bool:
    """Whether the words of ``quote`` appear in ``text``."""
    quote = normalise(quote)
    # Blank or punctuation alone would match almost anything.
    return bool(re.search(r"\w", quote)) and _contains(normalise(text), quote)


def _field_lines(form: QuoteForm) -> list[str]:
    values = form.model_dump()
    return [f"{field}: {values[field]}" for field in FORM_FIELDS if values[field] is not None]


def _is_supported(reference: EvidenceRef, sources: Sources) -> bool:
    quote = normalise(reference.quote)
    # Blank or punctuation alone would match almost anything.
    if not re.search(r"\w", quote):
        return False

    match reference.source:
        case "note":
            return reference.ref == "note" and is_quoted(reference.quote, sources.note)
        case "guideline":
            text = sources.guidelines.get(reference.ref)
            return text is not None and is_quoted(reference.quote, text)
        case "form":
            # The whole value, so that "12" cannot pass for 12000.
            value = sources.form.model_dump().get(reference.ref)
            if reference.ref not in FORM_FIELDS or value is None:
                return False
            return quote in (normalise(str(value)), normalise(f"{reference.ref}: {value}"))
        case "prior_quote":
            index = re.fullmatch(r"prior:(\d+)", reference.ref)
            if index is None or int(index[1]) >= len(sources.prior_quotes):
                return False
            prior = sources.prior_quotes[int(index[1])]
            lines = [f"submitted_on: {prior.submitted_on}", *_field_lines(prior.form)]
            return quote in map(normalise, lines)


def find_invalid(refs: list[EvidenceRef], sources: Sources) -> list[EvidenceRef]:
    """Return the references whose quote is not in the source they name."""
    return [reference for reference in refs if not _is_supported(reference, sources)]
