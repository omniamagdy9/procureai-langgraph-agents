"""Measures the parts that can be wrong.

    uv run python -m eval.run search     20 questions, no API calls
    uv run python -m eval.run intake     30 requests, one API call each
"""
import json
import sys
import time
from pathlib import Path

from agents.intake import intake
from rag.search import fuse, keyword_rank, vector_rank

FOLDER = Path(__file__).parent
FIELDS = ("item", "quantity", "budget", "days")
TOP = 4


def load(name):
    return json.loads((FOLDER / name).read_text(encoding="utf-8"))


def eval_search():
    """How often is the right rule in the first four results?"""
    questions = load("questions.json")
    hits = {"vector": 0, "keyword": 0, "hybrid": 0}
    for q in questions:
        vector, keyword = vector_rank(q["question"]), keyword_rank(q["question"])
        for name, ranking in [("vector", vector), ("keyword", keyword), ("hybrid", fuse(vector, keyword))]:
            hits[name] += q["rule"] in ranking[:TOP]
    for name, count in hits.items():
        print(f"{name:<8} {count}/{len(questions)}  ({count / len(questions):.0%})")


def eval_intake():
    requests = load("requests.json")
    correct = dict.fromkeys(FIELDS, 0)
    perfect = 0
    for number, expected in enumerate(requests, start=1):
        found = intake({"user_text": expected["text"]})["request"]
        wrong = [f for f in FIELDS if found[f] != expected[f]]
        for field in FIELDS:
            correct[field] += field not in wrong
        perfect += not wrong
        for field in wrong:
            print(f"#{number} {field}: expected {expected[field]}, got {found[field]}")
        time.sleep(3)  # stay under the free Groq limit

    print()
    for field, count in correct.items():
        print(f"{field:<9} {count}/{len(requests)}  ({count / len(requests):.0%})")
    print(f"all four  {perfect}/{len(requests)}  ({perfect / len(requests):.0%})")


if __name__ == "__main__":
    parts = {"search": eval_search, "intake": eval_intake}
    if len(sys.argv) != 2 or sys.argv[1] not in parts:
        sys.exit(__doc__)
    parts[sys.argv[1]]()
