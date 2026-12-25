import logging

from langgraph.types import Command

from graph.state import missing_fields

log = logging.getLogger(__name__)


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
    if state.get("report") is None:
        return "report"
    return "approval"


def supervisor(state):
    step = next_step(state)
    log.info("supervisor -> %s", step)
    return Command(goto=step)
