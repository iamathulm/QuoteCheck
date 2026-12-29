"""Cases in a SQLite database, one row each."""

from datetime import UTC, datetime

from sqlalchemy import Column, Integer, MetaData, String, Table, Text, insert, select, update
from sqlalchemy.ext.asyncio import create_async_engine

from quotecheck.domain.models import PriorQuote
from quotecheck.workflow.state import CaseState, CaseStatus

# Keeps the investigator's input small for an applicant with a long history.
PRIOR_QUOTE_LIMIT = 5

_metadata = MetaData()
_cases = Table(
    "cases",
    _metadata,
    Column("id", String, primary_key=True),
    Column("applicant_ref", String, nullable=False, index=True),
    Column("status", String, nullable=False, index=True),
    Column("created_at", String, nullable=False, index=True),
    Column("version", Integer, nullable=False),
    Column("data", Text, nullable=False),
)


class StaleCase(Exception):
    """The case changed since it was read."""


def _stamp(moment: datetime) -> str:
    """Text that sorts in time order."""
    return moment.astimezone(UTC).isoformat(timespec="microseconds")


def _row(state: CaseState) -> dict[str, str | int]:
    return {
        "id": state.id,
        "applicant_ref": state.submission.form.applicant_ref,
        "status": state.status,
        "created_at": _stamp(state.created_at),
        "version": state.version,
        "data": state.model_dump_json(),
    }


class CaseStore:
    def __init__(self, url: str) -> None:
        self._engine = create_async_engine(url)

    async def init(self) -> None:
        async with self._engine.begin() as connection:
            await connection.run_sync(_metadata.create_all)

    async def close(self) -> None:
        await self._engine.dispose()

    async def create(self, state: CaseState) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(insert(_cases).values(_row(state)))

    async def get(self, case_id: str) -> CaseState | None:
        async with self._engine.connect() as connection:
            query = select(_cases.c.data).where(_cases.c.id == case_id)
            data = (await connection.execute(query)).scalar_one_or_none()
        return None if data is None else CaseState.model_validate_json(data)

    async def save(self, state: CaseState) -> CaseState:
        """Write the case if nobody else has since it was read, and return the new copy."""
        saved = state.model_copy(
            update={"version": state.version + 1, "updated_at": datetime.now(UTC)}
        )
        statement = (
            update(_cases)
            .where(_cases.c.id == state.id, _cases.c.version == state.version)
            .values(_row(saved))
        )
        async with self._engine.begin() as connection:
            result = await connection.execute(statement)
            if result.rowcount != 1:
                raise StaleCase(f"Case {state.id} has changed. Read it again.")
        return saved

    async def prior_quotes(self, applicant_ref: str, before: datetime) -> list[PriorQuote]:
        """The applicant's earlier submissions, newest first."""
        query = (
            select(_cases.c.data)
            .where(_cases.c.applicant_ref == applicant_ref, _cases.c.created_at < _stamp(before))
            .order_by(_cases.c.created_at.desc())
            .limit(PRIOR_QUOTE_LIMIT)
        )
        async with self._engine.connect() as connection:
            rows = (await connection.execute(query)).scalars().all()
        states = [CaseState.model_validate_json(data) for data in rows]
        return [
            PriorQuote(submitted_on=state.created_at.date(), form=state.submission.form)
            for state in states
        ]

    # Last, because a method called "list" hides the built-in for those after it.
    async def list(self, status: CaseStatus | None = None, limit: int | None = 50):
        """Cases, newest first. A limit of ``None`` returns all of them."""
        query = select(_cases.c.data).order_by(_cases.c.created_at.desc()).limit(limit)
        if status is not None:
            query = query.where(_cases.c.status == status)
        async with self._engine.connect() as connection:
            rows = (await connection.execute(query)).scalars().all()
        return [CaseState.model_validate_json(data) for data in rows]
