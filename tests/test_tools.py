import json

import pytest

from opspilot.tools import ToolError


def test_status_is_json(registry):
    data = json.loads(registry.run("get_service_status", {"service": "payments-api"}))
    assert data["status"] == "degraded"


@pytest.mark.parametrize("service", ["../etc/passwd", "billing", "", None])
def test_rejects_unknown_service(registry, service):
    with pytest.raises(ToolError):
        registry.run("get_service_status", {"service": service})


def test_rejects_unknown_tool(registry):
    with pytest.raises(ToolError):
        registry.run("delete_database", {})


def test_rejects_bad_query(registry):
    with pytest.raises(ToolError):
        registry.run("search_runbooks", {"query": "  "})
    with pytest.raises(ToolError):
        registry.run("search_runbooks", {"query": "x" * 501})
