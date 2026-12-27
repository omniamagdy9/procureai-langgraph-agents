"""The two places where the graph stops and waits for a person."""
from langgraph.graph import END
from langgraph.types import Command, interrupt

import config
from graph.state import missing_fields
from tools.history import budget_left
from tools.offers import open_offers, recommended

# clearing these makes the supervisor repeat only that part of the work
REDO_QUOTES = dict.fromkeys(
    ("quotes", "scores", "reviews", "arguments", "choice", "draft", "drafts", "fix", "report")
)


def clarify(state):
    missing = missing_fields(state["request"])
    answers = interrupt({"type": "question", "missing": missing})
    known = {name: answers[name] for name in missing if answers.get(name)}
    return {"request": {**state["request"], **known}}


def allowed_actions(state):
    enough_quotes = len(state["scores"]) >= state["policy"]["min_quotes"]

    actions = ["reject"]
    if state.get("revisions", 0) < config.MAX_REVISIONS:
        actions.insert(0, "revise")
    if open_offers(state) and enough_quotes:
        actions.insert(0, "approve")
    return actions


def check_decision(state, decision):
    """Why this decision cannot be accepted, or None."""
    if decision["action"] not in allowed_actions(state):
        return "This action is not allowed for this request."
    if decision["action"] != "approve":
        return None

    offer = next((o for o in open_offers(state) if o["number"] == decision["number"]), None)
    if offer is None:
        return "This offer does not meet the conditions."
    # another order may have used the money while this one was waiting
    if offer["price"] > budget_left(state["department"]):
        return "The department does not have enough budget left for this offer."
    if offer["number"] != recommended(state)["number"] and not decision.get("reason"):
        return "Write why you chose an offer that was not recommended (rule 4.4)."
    return None


def approval(state):
    decision = interrupt({"type": "approval", "actions": allowed_actions(state)})
    action = decision["action"]

    if check_decision(state, decision):
        return Command(goto="approval")
    if action == "approve":
        return Command(goto="create_order", update={"decision": decision})
    if action == "revise":
        revisions = state.get("revisions", 0) + 1
        return Command(goto="supervisor", update={"revisions": revisions, **REDO_QUOTES})
    return Command(goto=END, update={"decision": decision})
