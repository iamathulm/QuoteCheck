from datetime import timedelta

import pytest

from quotecheck.workflow.store import CaseStore, StaleCase
from tests.cases import new_state


async def test_a_saved_case_can_be_read_back(store: CaseStore):
    state = new_state()
    await store.create(state)

    assert await store.get(state.id) == state
    assert await store.get("missing") is None


async def test_saving_returns_the_next_version(store: CaseStore):
    state = new_state()
    await store.create(state)

    saved = await store.save(state.model_copy(update={"status": "APPROVED"}))

    assert saved.version == 2
    assert saved.updated_at > state.updated_at
    assert await store.get(state.id) == saved


async def test_saving_a_stale_copy_is_refused(store: CaseStore):
    state = new_state()
    await store.create(state)
    await store.save(state.model_copy(update={"status": "APPROVED"}))

    with pytest.raises(StaleCase):
        await store.save(state.model_copy(update={"status": "DECLINED"}))

    current = await store.get(state.id)
    assert current is not None and current.status == "APPROVED"


async def test_the_list_is_newest_first_and_can_be_filtered(store: CaseStore):
    first, second = new_state(), new_state()
    second.created_at = first.created_at + timedelta(seconds=1)
    second.status = "APPROVED"
    await store.create(first)
    await store.create(second)

    assert [c.id for c in await store.list()] == [second.id, first.id]
    assert [c.id for c in await store.list(status="RUNNING")] == [first.id]
    assert [c.id for c in await store.list(limit=1)] == [second.id]


async def test_prior_quotes_are_earlier_cases_of_the_same_applicant(store: CaseStore):
    old = new_state(accidents_3y=2)
    current = new_state()
    other = new_state(applicant_ref="B-2")
    later = new_state()
    for index, case in enumerate([old, other, current, later]):
        case.created_at = old.created_at + timedelta(seconds=index)
        await store.create(case)

    priors = await store.prior_quotes("A-1", before=current.created_at)

    assert [prior.form.accidents_3y for prior in priors] == [2]
    assert priors[0].submitted_on == old.created_at.date()


async def test_only_the_latest_prior_quotes_are_kept(store: CaseStore):
    start = new_state().created_at
    for index in range(8):
        case = new_state(annual_miles=1000 + index)
        case.created_at = start + timedelta(seconds=index)
        await store.create(case)

    priors = await store.prior_quotes("A-1", before=start + timedelta(minutes=1))

    assert [prior.form.annual_miles for prior in priors] == [1007, 1006, 1005, 1004, 1003]
