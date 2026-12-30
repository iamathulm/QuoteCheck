"""Run the cases, saving each result, so a run stopped by a limit can carry on.

A result caused by the provider (a rate limit, an outage, a bad key) is not saved: it
says nothing about either arm.
"""

import hashlib
import json
import os
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models import Model, ModelRequestParameters, infer_model
from pydantic_ai.models.wrapper import WrapperModel
from pydantic_ai.settings import ModelSettings

from quotecheck.agents.model import PROMPT_VERSION, RecoveringModel
from quotecheck.evals.arms import Arm, run_arm
from quotecheck.evals.cases import EvalCase
from quotecheck.workflow.state import CaseState

_OUTAGE_STATUS = {401, 403, 404, 408, 429}
# Free tiers limit tokens per minute, so waits of about a minute are normal.
MAX_WAIT_S = 90
MAX_RETRIES = 10


class RunResult(BaseModel):
    case_id: str
    arm: Arm
    repeat: int
    model: str
    prompt_version: str
    ran_at: datetime
    # Time spent in model requests that succeeded, so waiting for a limit is left out.
    seconds: float
    # Counted at the model, so requests in a stage that later failed are included.
    requests: int
    input_tokens: int
    output_tokens: int
    state: CaseState


@dataclass
class RunSet:
    results: list[RunResult]
    remaining: int = 0
    stopped: str | None = None


class Meter(WrapperModel):
    """Times model requests and notices when the provider, not the model, failed."""

    def __init__(self, wrapped: Model) -> None:
        super().__init__(wrapped)
        self.seconds = 0.0
        self.requests = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.outage: str | None = None

    async def request(
        self,
        messages: list[ModelMessage],
        model_settings: ModelSettings | None,
        model_request_parameters: ModelRequestParameters,
    ) -> ModelResponse:
        started = time.perf_counter()
        try:
            response = await super().request(messages, model_settings, model_request_parameters)
        except ModelHTTPError as error:
            status = error.status_code
            if status in _OUTAGE_STATUS or status >= 500:
                limit = " (rate limit)" if status == 429 else ""
                self.outage = f"the provider returned HTTP {status}{limit}"
            raise
        except ModelAPIError:
            self.outage = "the provider could not be reached"
            raise
        self.outage = None
        self.seconds += time.perf_counter() - started
        self.requests += 1
        self.input_tokens += response.usage.input_tokens
        self.output_tokens += response.usage.output_tokens
        return response


def provider_model(name: str) -> Model:
    """The model to measure. The client's own retries are off so waits are not timed."""
    if not name.startswith("groq:"):
        return infer_model(name)

    from groq import AsyncGroq
    from pydantic_ai.models.groq import GroqModel
    from pydantic_ai.providers.groq import GroqProvider

    client = AsyncGroq(max_retries=0)
    return GroqModel(name.removeprefix("groq:"), provider=GroqProvider(groq_client=client))


def _path(cache: Path, case: EvalCase, arm: Arm, model: str, version: str, repeat: int) -> Path:
    key = [arm, model, version, case.id, repeat, case.model_dump(mode="json")]
    return cache / f"{hashlib.sha256(json.dumps(key).encode()).hexdigest()}.json"


def _save(path: Path, result: RunResult) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    os.replace(part, path)


async def run_evals(
    cases: Sequence[EvalCase],
    arms: Sequence[Arm],
    model: Model,
    model_name: str,
    cache: Path,
    *,
    repeat: int = 1,
    prompt_version: str = PROMPT_VERSION,
    say: Callable[[str], None] = print,
) -> RunSet:
    """Both arms take each case in turn, so a stopped run compares like with like."""
    planned = [(n, case, arm) for n in range(repeat) for case in cases for arm in arms]
    done = RunSet(results=[])
    for position, (n, case, arm) in enumerate(planned, start=1):
        path = _path(cache, case, arm, model_name, prompt_version, n)
        if path.is_file():
            done.results.append(RunResult.model_validate_json(path.read_bytes()))
            continue

        meter = Meter(model)
        waiting = RecoveringModel(meter, max_wait_s=MAX_WAIT_S, max_retries=MAX_RETRIES)
        output = await run_arm(case, arm, waiting)
        if output.state.failure is not None and meter.outage is not None:
            done.stopped = meter.outage
            break

        result = RunResult(
            case_id=case.id,
            arm=arm,
            repeat=n,
            model=model_name,
            prompt_version=prompt_version,
            ran_at=datetime.now(UTC),
            seconds=round(meter.seconds, 3),
            requests=meter.requests,
            input_tokens=meter.input_tokens,
            output_tokens=meter.output_tokens,
            state=output.state,
        )
        _save(path, result)
        done.results.append(result)
        outcome = output.state.decision.outcome if output.state.decision else "none"
        say(f"[{position}/{len(planned)}] {case.id} {arm}: {outcome}")

    # Anything still unsaved, counting results already cached further down the list.
    have = {(r.repeat, r.case_id, r.arm) for r in done.results}
    for n, case, arm in planned:
        path = _path(cache, case, arm, model_name, prompt_version, n)
        if (n, case.id, arm) not in have and path.is_file():
            done.results.append(RunResult.model_validate_json(path.read_bytes()))
    done.remaining = len(planned) - len(done.results)
    return done
