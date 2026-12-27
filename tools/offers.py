"""What is left after the analyst and the reviewers, and which offer is recommended."""
from collections import defaultdict

from tools.scoring import best_first


def reviewed_offers(state):
    """The ranked offers, with the reviewers' objections added to their problems."""
    objections = defaultdict(list)
    for review in state.get("reviews") or []:
        for number, reason in review["rejected"].items():
            objections[number].append(reason)

    offers = [{**o, "problems": o["problems"] + objections[o["number"]]} for o in state["scores"]]
    return sorted(offers, key=best_first)


def open_offers(state):
    """Only the offers that a manager is allowed to approve, cheapest first."""
    return [offer for offer in reviewed_offers(state) if not offer["problems"]]


def recommended(state):
    offers = open_offers(state)
    choice = state.get("choice")
    for offer in offers:
        if choice and offer["number"] == choice["number"]:
            return offer
    return offers[0] if offers else None


def find_rival(state):
    """The offer that beats the cheapest one on the most points, or None."""
    offers = open_offers(state)
    if len(offers) < 2:
        return None
    cheapest, *others = offers

    def advantages(offer):
        return ((offer["days"] < cheapest["days"])
                + (offer["warranty"] > cheapest["warranty"])
                + (offer["rating"] > cheapest["rating"]))

    # max keeps the first of equals, and the offers are sorted by price
    rival = max(others, key=advantages)
    return rival if advantages(rival) else None
