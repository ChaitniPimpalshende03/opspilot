import pytest
from fastapi.testclient import TestClient

from conftest import response, text, tool_use
from opspilot.api import create_app

KEY = {"X-API-Key": "secret"}


@pytest.fixture
def client(make_agent, queue, registry):
    agent, _ = make_agent([
        response(tool_use("t1", "restart_service", service="payments-api"), stop="tool_use"),
        response(text("Queued.")),
    ])
    return TestClient(create_app(agent, queue, registry, api_key="secret"))


def test_requires_api_key(client):
    assert client.post("/ask", json={"question": "hi"}).status_code == 401
    assert client.post("/ask", json={"question": "hi"}, headers={"X-API-Key": "nope"}).status_code == 401


def test_validates_input(client):
    assert client.post("/ask", json={"question": ""}, headers=KEY).status_code == 422


def test_approval_flow(client, registry):
    r = client.post("/ask", json={"question": "restart payments-api"}, headers=KEY)
    assert r.json()["pending_approval_ids"] == [1]
    assert client.get("/approvals", headers=KEY).json()[0]["tool"] == "restart_service"

    ok = client.post("/approvals/1/approve", headers=KEY)
    assert ok.status_code == 200 and ok.json()["status"] == "approved"
    assert registry.status["payments-api"]["status"] == "healthy"
    assert client.post("/approvals/1/approve", headers=KEY).status_code == 409  # no double-run
    assert client.post("/approvals/99/deny", headers=KEY).status_code == 404
