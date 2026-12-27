import logging

from langgraph.types import Command

from graph.state import missing_fields
from tools.offers import find_rival

log = logging.getLogger(__name__)

# these run at the same time
REVIEWERS = ["it_review", "finance_review", "compliance_review"]
DEBATERS = ["cheapest_side", "rival_side"]


def next_step(state):
    """The first missing piece decides who works next."""
    if state.get("request") is None:
        return "intake"
    if missing_fields(state["request"]):
        return "clarify"
    if state.get("policy") is None:
        return "policy"
    if state.get("quotes") is None:
        return "vendor"
    if state.get("scores") is None:
        return "analyst"
    if state.get("reviews") is None:
        return REVIEWERS
    if state.get("choice") is None and find_rival(state):
        return DEBATERS if state.get("arguments") is None else "judge"
    if state.get("report") is None:
        # a new draft goes to the critic, a draft with a mistake goes back to the writer
        return "critic" if state.get("draft") and not state.get("fix") else "report"
    return "approval"


def supervisor(state):
    step = next_step(state)
    log.info("supervisor -> %s", step)
    return Command(goto=step)
