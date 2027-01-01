"""Run with: uvicorn opspilot.server:build_app --factory  (needs OPSPILOT_API_KEY and ANTHROPIC_API_KEY)"""
from __future__ import annotations

import logging
import os

from .api import create_app
from .bootstrap import build_agent


def build_app():
    logging.basicConfig(level=logging.INFO)
    agent, queue, registry = build_agent()
    return create_app(agent, queue, registry, api_key=os.environ["OPSPILOT_API_KEY"])
