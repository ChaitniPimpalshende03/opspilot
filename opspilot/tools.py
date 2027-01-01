"""Tools the agent may call. Sensitive tools are flagged and never run without approval."""
from __future__ import annotations

import json
from typing import Any

from .retriever import Retriever

ALLOWED_SERVICES = ("payments-api", "auth-service", "orders-db")

# Tools that change state. The agent can only *request* these; a human approves them.
REQUIRES_APPROVAL = {"restart_service"}

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "name": "search_runbooks",
        "description": "Search the internal runbooks and return the most relevant sections.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to look up."}},
            "required": ["query"],
        },
    },
    {
        "name": "get_service_status",
        "description": "Get current status and error rate for a service. Read-only.",
        "input_schema": {
            "type": "object",
            "properties": {"service": {"type": "string", "enum": list(ALLOWED_SERVICES)}},
            "required": ["service"],
        },
    },
    {
        "name": "restart_service",
        "description": (
            "Request a restart of a service. This is a sensitive action: it is queued for "
            "human approval and does NOT run immediately."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"service": {"type": "string", "enum": list(ALLOWED_SERVICES)}},
            "required": ["service"],
        },
    },
]


class ToolError(Exception):
    """Raised for bad tool names or arguments. The agent reports it back to the model."""


def default_status() -> dict[str, dict[str, Any]]:
    # Simulated service state. Replace with calls to a real monitoring system.
    return {
        "payments-api": {"status": "degraded", "error_rate_percent": 7.2},
        "auth-service": {"status": "healthy", "error_rate_percent": 0.1},
        "orders-db": {"status": "healthy", "error_rate_percent": 0.0},
    }


class ToolRegistry:
    def __init__(self, retriever: Retriever, status: dict[str, dict[str, Any]] | None = None):
        self.retriever = retriever
        self.status = status if status is not None else default_status()

    def validate(self, name: str, args: dict[str, Any]) -> None:
        """Validate tool name and arguments (input validation / least privilege)."""
        known = {t["name"] for t in TOOL_SCHEMAS}
        if name not in known:
            raise ToolError(f"Unknown tool: {name!r}")
        if not isinstance(args, dict):
            raise ToolError("Tool arguments must be an object")
        if name == "search_runbooks":
            query = args.get("query")
            if not isinstance(query, str) or not query.strip():
                raise ToolError("'query' must be a non-empty string")
            if len(query) > 500:
                raise ToolError("'query' is too long (max 500 characters)")
        else:
            service = args.get("service")
            if service not in ALLOWED_SERVICES:
                raise ToolError(
                    f"'service' must be one of {', '.join(ALLOWED_SERVICES)}; got {service!r}"
                )

    def run(self, name: str, args: dict[str, Any]) -> str:
        """Execute a tool. Callers must route REQUIRES_APPROVAL tools through the queue first."""
        self.validate(name, args)
        if name == "search_runbooks":
            hits = self.retriever.search(args["query"], k=3)
            if not hits:
                return "No relevant runbook sections found."
            return "\n\n".join(
                f"[{c.source} > {c.heading}] (score {score:.2f})\n{c.text}" for c, score in hits
            )
        if name == "get_service_status":
            return json.dumps({"service": args["service"], **self.status[args["service"]]})
        if name == "restart_service":
            self.status[args["service"]] = {"status": "healthy", "error_rate_percent": 0.0}
            return f"{args['service']} restarted successfully."
        raise ToolError(f"Unknown tool: {name!r}")  # unreachable, kept for safety
