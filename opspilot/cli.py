"""Interactive terminal chat with an approval prompt for sensitive actions."""
from __future__ import annotations

import logging

from .bootstrap import build_agent


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    agent, queue, registry = build_agent()
    print("OpsPilot ready. Type a question, or 'quit'.")
    while True:
        question = input("\nyou> ").strip()
        if question.lower() in {"quit", "exit"}:
            break
        if not question:
            continue
        result = agent.ask(question)
        print(f"\nopspilot> {result.answer}")
        for action in queue.pending():
            reply = input(f"\nApprove {action.tool}({action.args})? [y/N] ").strip().lower()
            if reply == "y":
                done = queue.approve(action.id, registry)
                print(f"  approved: {done.result}")
            else:
                queue.deny(action.id)
                print("  denied.")


if __name__ == "__main__":
    main()
