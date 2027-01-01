"""Measure retrieval quality: hit@1 and hit@3 over a labelled question set.

Run from the project root:  python -m eval.eval_retrieval
"""
import json
from pathlib import Path

from opspilot.bootstrap import RUNBOOK_DIR
from opspilot.retriever import Retriever


def main() -> None:
    retriever = Retriever.from_directory(RUNBOOK_DIR)
    cases = json.loads((Path(__file__).parent / "questions.json").read_text())
    hit1 = hit3 = 0
    for case in cases:
        results = retriever.search(case["q"], k=3)
        keys = [(c.source, c.heading) for c, _ in results]
        want = (case["source"], case["heading"])
        hit1 += keys[:1] == [want]
        hit3 += want in keys
        if want not in keys[:1]:
            print(f"MISS@1: {case['q']!r} -> got {keys[:1]}, wanted {want}")
    n = len(cases)
    print(f"questions={n}  hit@1={hit1}/{n} ({hit1/n:.0%})  hit@3={hit3}/{n} ({hit3/n:.0%})")


if __name__ == "__main__":
    main()
