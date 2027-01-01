"""Wire the real components together."""
from __future__ import annotations

from pathlib import Path

from .agent import Agent
from .approvals import ApprovalQueue
from .retriever import Retriever
from .tools import ToolRegistry

RUNBOOK_DIR = Path(__file__).resolve().parent.parent / "data" / "runbooks"


def build_agent(client=None):
    """Create (agent, queue, registry). Builds an Anthropic client from ANTHROPIC_API_KEY if none given."""
    if client is None:
        import anthropic

        client = anthropic.Anthropic()
    registry = ToolRegistry(Retriever.from_directory(RUNBOOK_DIR))
    queue = ApprovalQueue()
    return Agent(client, registry, queue), queue, registry
