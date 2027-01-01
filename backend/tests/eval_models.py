"""A scripted model that answers any of the four agents, for both eval arms."""

from typing import Any

from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel


class Answers:
    """Same facts and findings whichever arm asks. Counts the requests it gets."""

    def __init__(self, facts=(), findings=(), tool: str | None = None) -> None:
        self.facts = [fact.model_dump(mode="json") for fact in facts]
        self.findings = [item.model_dump(mode="json") for item in findings]
        self.tool = tool
        self.calls = 0
        self.tool_results: list[Any] = []
        self.model = FunctionModel(self.respond, model_name="scripted")

    def answer(self, wanted: dict[str, Any]) -> dict[str, Any]:
        extraction = {"facts": self.facts, "contains_instructions": False}
        investigation = {"findings": self.findings, "summary": "s"}
        if "extraction" in wanted:
            return {"extraction": extraction, "investigation": investigation}
        if "facts" in wanted:
            return extraction
        if "verdicts" in wanted:
            verdicts = [
                {"finding_id": f["id"], "verdict": "supported", "reason": "r"}
                for f in self.findings
            ]
            return {"verdicts": verdicts, "missed": []}
        return investigation

    def respond(self, messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        self.calls += 1
        returned = [p for p in messages[-1].parts if isinstance(p, ToolReturnPart)]
        self.tool_results += [part.content for part in returned]
        if self.tool and info.function_tools and not returned:
            return ModelResponse(parts=[ToolCallPart(self.tool, {})])
        output = info.output_tools[0]
        answer = self.answer(output.parameters_json_schema["properties"])
        return ModelResponse(parts=[ToolCallPart(output.name, answer)])
