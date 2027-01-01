"""The agent loop: the model decides which tools to call; sensitive ones go to a human."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from typing import Any

from .approvals import ApprovalQueue
from .tools import REQUIRES_APPROVAL, TOOL_SCHEMAS, ToolError, ToolRegistry

log = logging.getLogger("opspilot.agent")

DEFAULT_MODEL = os.environ.get("OPSPILOT_MODEL", "claude-sonnet-5-5")

SYSTEM_PROMPT = """You are OpsPilot, an assistant for on-call engineers.
- Use search_runbooks to ground every answer in the runbooks, and name the runbook section you used.
- Use get_service_status to check live state before recommending actions.
- restart_service only QUEUES a request for a human to approve. Never say a restart has happened
  unless a tool result says it was executed. If it is queued, tell the engineer it is awaiting approval.
- If the runbooks do not cover the question, say so instead of guessing."""


@dataclass
class AgentResult:
    answer: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    pending_approval_ids: list[int] = field(default_factory=list)


class Agent:
    def __init__(
        self,
        client: Any,
        registry: ToolRegistry,
        queue: ApprovalQueue,
        model: str = DEFAULT_MODEL,
        max_steps: int = 6,
    ):
        self.client = client
        self.registry = registry
        self.queue = queue
        self.model = model
        self.max_steps = max_steps

    def ask(self, question: str) -> AgentResult:
        messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
        result = AgentResult(answer="")

        for step in range(self.max_steps):
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                tools=TOOL_SCHEMAS,
                messages=messages,
            )
            tool_uses = [b for b in response.content if b.type == "tool_use"]

            if response.stop_reason != "tool_use" or not tool_uses:
                result.answer = "".join(b.text for b in response.content if b.type == "text").strip()
                return result

            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in tool_uses:
                output = self._handle_tool_call(block, result)
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": output}
                )
            messages.append({"role": "user", "content": tool_results})

        result.answer = "I could not finish within the step limit. Please narrow the question."
        log.warning("max_steps_reached question=%r", question)
        return result

    def _handle_tool_call(self, block: Any, result: AgentResult) -> str:
        name, args = block.name, block.input
        log.info("tool_call name=%s args=%s", name, args)
        result.tool_calls.append({"name": name, "args": args})
        try:
            self.registry.validate(name, args)
            if name in REQUIRES_APPROVAL:
                item = self.queue.submit(name, args)
                result.pending_approval_ids.append(item.id)
                return (
                    f"Queued for human approval (id {item.id}). The action has NOT run yet. "
                    "Tell the engineer to approve or deny it."
                )
            return self.registry.run(name, args)
        except ToolError as exc:
            log.warning("tool_error name=%s error=%s", name, exc)
            return f"Error: {exc}"
