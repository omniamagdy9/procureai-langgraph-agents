"""Two agents argue for two offers, a judge picks one. Runs only when there is a real choice."""
import logging

from pydantic import BaseModel, ConfigDict, Field

from services import llm
from tools.checks import invented_amounts
from tools.offers import find_rival, open_offers

log = logging.getLogger(__name__)

SIDE_PROMPT = """A company must choose one of two offers. Both meet all the rules.

{facts}

Argue for {vendor}. Write at most 3 short sentences, the strongest point first.
Use only the facts above. Do not calculate new numbers."""

JUDGE_PROMPT = """You choose between two offers for a purchase. Both meet all the rules.

{facts}

{arguments}

The policy prefers the lowest price. Choose the more expensive offer only if its advantages
matter for this request and are worth the extra money.

Fill in:
- number: the quote number of the winner.
- reason: one or two sentences for the manager. Use only the facts, do not calculate new numbers."""


class Verdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: str = Field(description="quote number such as Q-013")
    reason: str


def write_facts(state):
    request = state["request"]
    cheapest, rival = open_offers(state)[0], find_rival(state)
    lines = [f"Request: {request['quantity']} x {request['item']}, "
             f"budget {request['budget']:,} EGP, needed in {request['days']} days."]
    for o in (cheapest, rival):
        lines.append(f"{o['number']}, {o['vendor']}: {o['price']:,} EGP, delivery in {o['days']} days, "
                     f"warranty {o['warranty']} months, vendor rating {o['rating']}, {o.get('specs', 'no specs')}.")
    lines.append(f"{rival['vendor']} costs {rival['price'] - cheapest['price']:,} EGP more.")
    return "\n".join(lines)


def _argue(state, offer):
    facts = write_facts(state)
    text = llm.write(SIDE_PROMPT.format(facts=facts, vendor=offer["vendor"]))
    if invented_amounts(text, facts):
        log.warning("the argument for %s had an invented amount, it was left out", offer["vendor"])
        text = "No valid argument."
    return {"arguments": [{"number": offer["number"], "vendor": offer["vendor"], "text": text}]}


def cheapest_side(state):
    return _argue(state, open_offers(state)[0])


def rival_side(state):
    return _argue(state, find_rival(state))


def judge(state):
    facts = write_facts(state)
    arguments = "\n\n".join(f"For {a['number']}, {a['vendor']}:\n{a['text']}" for a in state["arguments"])
    verdict = llm.extract(Verdict, JUDGE_PROMPT.format(facts=facts, arguments=arguments)).model_dump()

    # without a usable verdict the policy decides: the lowest price wins (rule 4.3)
    known = [a["number"] for a in state["arguments"]]
    if verdict["number"] not in known or invented_amounts(verdict["reason"], facts):
        log.warning("the verdict was not valid, using the cheapest offer")
        verdict = {"number": open_offers(state)[0]["number"], "reason": "It has the lowest price (rule 4.3)."}
    return {"choice": verdict}
