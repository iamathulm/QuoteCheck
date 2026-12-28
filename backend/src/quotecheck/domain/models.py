"""Data types shared across the application."""

from datetime import date
from typing import Annotated, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

FormField = Literal[
    "driver_age",
    "years_licensed",
    "accidents_3y",
    "citations_3y",
    "annual_miles",
    "vehicle_use",
    "vehicle_value",
    "coverage",
]
FORM_FIELDS: tuple[FormField, ...] = get_args(FormField)
VehicleUse = Literal["personal", "commute", "business"]
Coverage = Literal["basic", "balanced", "enhanced"]
Severity = Literal["material", "minor"]
EvidenceSource = Literal["note", "form", "guideline", "prior_quote"]

ApplicantRef = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class QuoteForm(BaseModel):
    """The broker's form. A blank field is ``None``; zero is an answer."""

    model_config = ConfigDict(extra="forbid")

    applicant_ref: ApplicantRef
    driver_age: int | None = Field(default=None, ge=16, le=100)
    years_licensed: int | None = Field(default=None, ge=0, le=84)
    accidents_3y: int | None = Field(default=None, ge=0, le=20)
    citations_3y: int | None = Field(default=None, ge=0, le=20)
    annual_miles: int | None = Field(default=None, ge=0, le=200_000)
    vehicle_use: VehicleUse | None = None
    vehicle_value: int | None = Field(default=None, gt=0)
    coverage: Coverage | None = None


class Submission(BaseModel):
    form: QuoteForm
    broker_note: str = Field(default="", max_length=4000)


class Fact(BaseModel):
    """Something read from the broker's note, with the words it came from."""

    field: FormField
    value: int | str
    quote: str


class EvidenceRef(BaseModel):
    source: EvidenceSource
    ref: str
    quote: str


class Finding(BaseModel):
    id: str
    claim: str
    severity: Severity
    evidence: list[EvidenceRef] = Field(min_length=1)


class PriorQuote(BaseModel):
    submitted_on: date
    form: QuoteForm


VerdictValue = Literal["supported", "not_supported", "unsure"]
FindingOrigin = Literal["investigator", "critic"]
Tier = Literal["LOW", "MEDIUM", "HIGH"]
Outcome = Literal["AUTO_APPROVE", "REQUEST_INFO", "REFER"]


class Conflict(BaseModel):
    """The note disagrees with the form, or with itself when the form is blank."""

    field: FormField
    form_value: int | str | None
    note_value: int | str
    quote: str


class MergedQuote(BaseModel):
    """The form with blanks filled from the note."""

    form: QuoteForm
    conflicts: list[Conflict] = []
    missing: list[FormField] = []
    filled_from_note: list[FormField] = []


class Verdict(BaseModel):
    """The critic's opinion of one finding."""

    finding_id: str
    verdict: VerdictValue
    reason: str


class CheckedFinding(BaseModel):
    finding: Finding
    verdict: Verdict
    origin: FindingOrigin


class RuleHit(BaseModel):
    rule_id: str
    points: int
    explanation: str


class Risk(BaseModel):
    points: int
    tier: Tier
    hits: list[RuleHit]


class Decision(BaseModel):
    outcome: Outcome
    hits: list[RuleHit]
    risk: Risk | None
