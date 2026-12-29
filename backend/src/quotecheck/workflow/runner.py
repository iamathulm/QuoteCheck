"""Run cases in the background, a few at a time, and pick up unfinished ones."""

import asyncio
import logging

from quotecheck.workflow.pipeline import PipelineDeps, run_case

logger = logging.getLogger(__name__)


class CaseRunner:
    def __init__(self, deps: PipelineDeps, max_concurrent: int = 2) -> None:
        self._deps = deps
        self._slots = asyncio.Semaphore(max_concurrent)
        self._tasks: dict[str, asyncio.Task[None]] = {}
        # Cases started again while their task was still going.
        self._again: set[str] = set()

    def start(self, case_id: str) -> None:
        """Run the case in the background. A case never has two tasks at once."""
        if case_id in self._tasks:
            self._again.add(case_id)
            return
        self._tasks[case_id] = asyncio.create_task(self._run(case_id))

    async def recover(self) -> None:
        """Carry on with cases that were still running when the process stopped."""
        for state in await self._deps.store.list(status="RUNNING", limit=None):
            self.start(state.id)

    async def wait(self) -> None:
        """Wait until nothing is running."""
        while self._tasks:
            await asyncio.gather(*self._tasks.values())

    async def shutdown(self) -> None:
        """Stop work in progress. Those cases stay running and are recovered later."""
        tasks = list(self._tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        # A task cancelled before it began never removes itself.
        self._tasks.clear()

    async def _run(self, case_id: str) -> None:
        try:
            while True:
                self._again.discard(case_id)
                async with self._slots:
                    await self._run_once(case_id)
                if case_id not in self._again:
                    return
        finally:
            self._tasks.pop(case_id, None)

    async def _run_once(self, case_id: str) -> None:
        try:
            state = await self._deps.store.get(case_id)
            if state is not None:
                await run_case(state, self._deps)
        except Exception:
            logger.exception("Case %s stopped. It is retried on the next start.", case_id)
