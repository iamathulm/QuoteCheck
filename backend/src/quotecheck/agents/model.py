"""Settings shared by every agent.

Agents are built without a model. It is passed in at run time, so tests can use a
scripted one and the real one comes from settings.
"""

import asyncio
from typing import Any

from pydantic_ai import UsageLimits
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart
from pydantic_ai.models import Model, ModelRequestParameters, infer_model
from pydantic_ai.models.wrapper import WrapperModel
from pydantic_ai.settings import ModelSettings

# The investigator may use tools, so it needs several turns.
INVESTIGATOR_LIMITS = UsageLimits(request_limit=8)
# One answer and at most two corrections.
SINGLE_CALL_LIMITS = UsageLimits(request_limit=3)

# A rate limit is waited out only if the provider asks for a short wait.
MAX_RATE_LIMIT_RETRIES = 2
MAX_RATE_LIMIT_WAIT_S = 30

# Change this whenever an agent's instructions change, so results can be compared.
PROMPT_VERSION = "1"


def _unparsed_reply(body: Any) -> str | None:
    """The text of a reply the provider could not parse, if that is why it refused."""
    error = body.get("error", body) if isinstance(body, dict) else None
    if not isinstance(error, dict) or error.get("code") != "output_parse_failed":
        return None
    return str(error.get("failed_generation") or "")


class RecoveringModel(WrapperModel):
    """Keeps a stage going through two failures that are worth another try.

    A short rate limit is waited out. And Groq sometimes refuses a reply from gpt-oss in
    which it thought out loud instead of answering: handing the text back as a plain reply
    makes the agent ask again, and that request still counts towards its limit.
    """

    def __init__(
        self,
        wrapped: Model,
        max_wait_s: float = MAX_RATE_LIMIT_WAIT_S,
        max_retries: int = MAX_RATE_LIMIT_RETRIES,
    ) -> None:
        super().__init__(wrapped)
        self.max_wait_s = max_wait_s
        self.max_retries = max_retries

    async def request(
        self,
        messages: list[ModelMessage],
        model_settings: ModelSettings | None,
        model_request_parameters: ModelRequestParameters,
    ) -> ModelResponse:
        retries = 0
        while True:
            try:
                return await super().request(messages, model_settings, model_request_parameters)
            except ModelHTTPError as error:
                wait = error.retry_after
                if (
                    error.status_code == 429
                    and retries < self.max_retries
                    and wait is not None
                    and wait <= self.max_wait_s
                ):
                    retries += 1
                    await asyncio.sleep(wait)
                    continue
                text = _unparsed_reply(error.body)
                if text is None:
                    raise
                return ModelResponse(
                    parts=[TextPart(text)] if text else [],
                    model_name=error.model_name,
                    finish_reason="error",
                )


def build_model(name: str) -> Model:
    """The model named in settings, such as ``groq:openai/gpt-oss-120b``."""
    return RecoveringModel(infer_model(name))
