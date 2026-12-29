"""A stand-in model that gives prepared answers, so tests make no LLM calls."""

from typing import Any

from pydantic import BaseModel
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel


class Script:
    """Answers in order, repeating the last one, and remembers what it was sent.

    A step is either the agent's final answer, or a ``(tool name, arguments)`` pair.
    """

    def __init__(self, *steps: BaseModel | tuple[str, dict[str, Any]]) -> None:
        self.steps = steps
        self.requests: list[list[ModelMessage]] = []
        self.instructions = ""
        self.tool_names: list[str] = []
        self.model = FunctionModel(self._respond)

    def _respond(self, messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        self.requests.append(list(messages))
        self.instructions = info.instructions or ""
        self.tool_names = [tool.name for tool in info.function_tools]
        step = self.steps[min(len(self.requests), len(self.steps)) - 1]
        if isinstance(step, BaseModel):
            step = (info.output_tools[0].name, step.model_dump(mode="json"))
        return ModelResponse(parts=[ToolCallPart(*step)])

    def prompt(self) -> str:
        """The first user message."""
        parts = self.requests[0][0].parts
        return next(str(part.content) for part in parts if isinstance(part, UserPromptPart))
