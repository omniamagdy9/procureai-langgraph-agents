import config
from tools.history import recent_requests


def quotes_needed(budget):
    return 1 + sum(budget > limit for limit in config.QUOTE_LIMITS)


def compliance_review(state):
    """Several small requests can hide one big purchase. This is a warning, a person decides."""
    request = state["request"]
    earlier = recent_requests(state["case_id"], state["department"], request["item"])
    total = sum(earlier) + request["budget"]

    notes = []
    if quotes_needed(total) > max(quotes_needed(b) for b in [*earlier, request["budget"]]):
        notes.append(
            f"Possible split purchase (rule 3.5): {len(earlier) + 1} requests for {request['item']} "
            f"in {config.SPLIT_DAYS} days, {total:,} EGP together. "
            f"One request of this size needs {quotes_needed(total)} quotes."
        )
    return {"reviews": [{"reviewer": "Compliance", "notes": notes, "rejected": {}}]}
