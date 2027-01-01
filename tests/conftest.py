from types import SimpleNamespace

import pytest

from opspilot.agent import Agent
from opspilot.approvals import ApprovalQueue
from opspilot.bootstrap import RUNBOOK_DIR
from opspilot.retriever import Retriever
from opspilot.tools import ToolRegistry


def text(t):
    return SimpleNamespace(type="text", text=t)


def tool_use(id_, name, **args):
    return SimpleNamespace(type="tool_use", id=id_, name=name, input=args)


def response(*blocks, stop="end_turn"):
    return SimpleNamespace(content=list(blocks), stop_reason=stop)


class FakeClient:
    """Returns scripted responses in order, standing in for the real model."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self._responses.pop(0)


@pytest.fixture
def retriever():
    return Retriever.from_directory(RUNBOOK_DIR)


@pytest.fixture
def registry(retriever):
    return ToolRegistry(retriever)


@pytest.fixture
def queue():
    return ApprovalQueue()


@pytest.fixture
def make_agent(registry, queue):
    def _make(responses, **kw):
        client = FakeClient(responses)
        return Agent(client, registry, queue, **kw), client

    return _make
