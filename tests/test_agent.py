from conftest import response, text, tool_use


def test_answers_after_tool_use(make_agent):
    agent, client = make_agent([
        response(tool_use("t1", "search_runbooks", query="payments error rate"), stop="tool_use"),
        response(text("Check recent deployments first (payments-api > High error rate).")),
    ])
    result = agent.ask("payments-api errors are high")
    assert "deployments" in result.answer
    assert result.tool_calls == [{"name": "search_runbooks", "args": {"query": "payments error rate"}}]
    # the retrieved runbook text was fed back to the model
    tool_result = client.calls[1]["messages"][-1]["content"][0]
    assert tool_result["tool_use_id"] == "t1"
    assert "payments-api > High error rate" in tool_result["content"]


def test_restart_is_queued_not_executed(make_agent, registry, queue):
    agent, client = make_agent([
        response(tool_use("t1", "restart_service", service="payments-api"), stop="tool_use"),
        response(text("Restart requested; awaiting approval.")),
    ])
    result = agent.ask("restart payments-api")
    assert result.pending_approval_ids == [1]
    assert registry.status["payments-api"]["status"] == "degraded"  # unchanged
    assert "NOT run" in client.calls[1]["messages"][-1]["content"][0]["content"]

    queue.approve(1, registry)
    assert registry.status["payments-api"]["status"] == "healthy"


def test_denied_action_never_runs(make_agent, registry, queue):
    agent, _ = make_agent([
        response(tool_use("t1", "restart_service", service="auth-service"), stop="tool_use"),
        response(text("queued")),
    ])
    agent.ask("restart auth")
    queue.deny(1)
    assert queue.get(1).status == "denied"
    assert registry.status["auth-service"]["error_rate_percent"] == 0.1  # untouched


def test_invalid_tool_args_fail_gracefully(make_agent, queue):
    agent, client = make_agent([
        response(tool_use("t1", "restart_service", service="billing"), stop="tool_use"),
        response(text("That service is not allowed.")),
    ])
    result = agent.ask("restart billing")
    assert queue.pending() == []  # bad request never reaches the queue
    assert result.pending_approval_ids == []
    assert client.calls[1]["messages"][-1]["content"][0]["content"].startswith("Error:")
    assert result.answer == "That service is not allowed."


def test_step_limit(make_agent):
    looping = [response(tool_use(f"t{i}", "get_service_status", service="orders-db"), stop="tool_use")
               for i in range(3)]
    agent, _ = make_agent(looping, max_steps=3)
    assert "step limit" in agent.ask("loop forever").answer
