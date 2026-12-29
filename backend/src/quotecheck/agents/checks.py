"""Checks on an agent's answer. A failed check sends it back to the model."""

from collections import Counter

from pydantic_ai import ModelRetry

from quotecheck.domain.evidence import Sources, find_invalid
from quotecheck.domain.models import Finding


def check_findings(findings: list[Finding], sources: Sources) -> None:
    """Every finding needs its own ID and quotes that really are in their sources."""
    repeated = [key for key, count in Counter(f.id for f in findings).items() if count > 1]
    if repeated:
        raise ModelRetry(f"Each finding needs its own id. Repeated: {', '.join(repeated)}")

    invalid = find_invalid([ref for f in findings for ref in f.evidence], sources)
    if invalid:
        listed = "; ".join(f'{ref.source} {ref.ref}: "{ref.quote}"' for ref in invalid)
        raise ModelRetry(
            f"These quotes are not in the source they name: {listed}. "
            "Copy the words exactly, or drop the finding."
        )
