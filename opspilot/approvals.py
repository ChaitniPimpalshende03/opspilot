"""Human-in-the-loop approval queue for sensitive tool calls."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from .tools import ToolRegistry

log = logging.getLogger("opspilot.approvals")


@dataclass
class PendingAction:
    id: int
    tool: str
    args: dict[str, Any]
    status: str = "pending"  # pending | approved | denied
    result: str | None = None


@dataclass
class ApprovalQueue:
    _items: dict[int, PendingAction] = field(default_factory=dict)
    _next_id: int = 1

    def submit(self, tool: str, args: dict[str, Any]) -> PendingAction:
        item = PendingAction(self._next_id, tool, dict(args))
        self._items[item.id] = item
        self._next_id += 1
        log.info("approval_requested id=%s tool=%s args=%s", item.id, tool, args)
        return item

    def get(self, action_id: int) -> PendingAction:
        if action_id not in self._items:
            raise KeyError(action_id)
        return self._items[action_id]

    def pending(self) -> list[PendingAction]:
        return [i for i in self._items.values() if i.status == "pending"]

    def approve(self, action_id: int, registry: ToolRegistry) -> PendingAction:
        item = self._require_pending(action_id)
        item.result = registry.run(item.tool, item.args)
        item.status = "approved"
        log.info("approval_granted id=%s tool=%s", item.id, item.tool)
        return item

    def deny(self, action_id: int) -> PendingAction:
        item = self._require_pending(action_id)
        item.status = "denied"
        log.info("approval_denied id=%s tool=%s", item.id, item.tool)
        return item

    def _require_pending(self, action_id: int) -> PendingAction:
        item = self.get(action_id)
        if item.status != "pending":
            raise ValueError(f"Action {action_id} is already {item.status}")
        return item
