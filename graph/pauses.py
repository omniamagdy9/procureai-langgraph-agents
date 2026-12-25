"""The two places where the graph stops and waits for a person."""
from langgraph.graph import END
from langgraph.types import Command, interrupt

import config
from graph.state import missing_fields

# clearing these makes the supervisor repeat only that part of the work
REDO_QUOTES = {"quotes": None, "scores": None, "report": None}


def clarify(state):
    missing = missing_fields(state["request"])
    answers = interrupt({"type": "question", "missing": missing})
    known = {name: answers[name] for name in missing if answers.get(name)}
    return {"request": {**state["request"], **known}}


def allowed_actions(state):
    scores = state["scores"]
    enough_quotes = len(scores) >= state["policy"]["min_quotes"]

    actions = ["reject"]
    if state.get("revisions", 0) < config.MAX_REVISIONS:
        actions.insert(0, "revise")
    if scores and not scores[0]["problems"] and enough_quotes:
        actions.insert(0, "approve")
    return actions


def approval(state):
    actions = allowed_actions(state)
    decision = interrupt({"type": "approval", "actions": actions})
    action = decision["action"]

    if action not in actions:
        return Command(goto="approval")
    if action == "approve":
        return Command(goto="create_order", update={"decision": decision})
    if action == "revise":
        revisions = state.get("revisions", 0) + 1
        return Command(goto="supervisor", update={"revisions": revisions, **REDO_QUOTES})
    return Command(goto=END, update={"decision": decision})
