"""What every agent hands back: its answer and what it cost."""

from pydantic import BaseModel
from pydantic_ai import AgentRunResult
from pydantic_ai.messages import ModelRequest, ToolReturnPart


class StageResult[T](BaseModel):
    output: T
    input_tokens: int = 0
    output_tokens: int = 0
    requests: int = 0
    tool_calls: list[str] = []


def stage_result[T](run: AgentRunResult[T]) -> StageResult[T]:
    # Tools that actually ran. A made-up or refused call is marked as retried.
    calls = [
        part.tool_name
        for message in run.all_messages()
        if isinstance(message, ModelRequest)
        for part in message.parts
        # The final answer is also a tool call, but not a tool the agent chose to use.
        if isinstance(part, ToolReturnPart)
        and part.outcome == "success"
        and not part.tool_name.startswith("final_result")
    ]
    usage = run.usage
    return StageResult(
        output=run.output,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        requests=usage.requests,
        tool_calls=calls,
    )
