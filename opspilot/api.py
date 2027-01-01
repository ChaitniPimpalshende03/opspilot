"""REST API: ask questions, review and approve queued actions. Protected by an API key."""
from __future__ import annotations

import hmac
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .agent import Agent
from .approvals import ApprovalQueue
from .tools import ToolRegistry


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


def create_app(agent: Agent, queue: ApprovalQueue, registry: ToolRegistry, api_key: str) -> FastAPI:
    if not api_key:
        raise ValueError("api_key must be set")
    app = FastAPI(title="OpsPilot")

    def require_key(x_api_key: str = Header(default="")) -> None:
        if not hmac.compare_digest(x_api_key.encode(), api_key.encode()):
            raise HTTPException(status_code=401, detail="Invalid or missing API key")

    def view(item) -> dict[str, Any]:
        return {"id": item.id, "tool": item.tool, "args": item.args,
                "status": item.status, "result": item.result}

    @app.post("/ask", dependencies=[Depends(require_key)])
    def ask(body: AskRequest) -> dict[str, Any]:
        r = agent.ask(body.question)
        return {"answer": r.answer, "tool_calls": r.tool_calls,
                "pending_approval_ids": r.pending_approval_ids}

    @app.get("/approvals", dependencies=[Depends(require_key)])
    def list_pending() -> list[dict[str, Any]]:
        return [view(i) for i in queue.pending()]

    @app.post("/approvals/{action_id}/approve", dependencies=[Depends(require_key)])
    def approve(action_id: int) -> dict[str, Any]:
        try:
            return view(queue.approve(action_id, registry))
        except KeyError:
            raise HTTPException(status_code=404, detail="Unknown action id")
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc))

    @app.post("/approvals/{action_id}/deny", dependencies=[Depends(require_key)])
    def deny(action_id: int) -> dict[str, Any]:
        try:
            return view(queue.deny(action_id))
        except KeyError:
            raise HTTPException(status_code=404, detail="Unknown action id")
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc))

    return app
