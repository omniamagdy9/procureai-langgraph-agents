import logging
import re

from services import llm

log = logging.getLogger(__name__)

PROMPT = """Write a short recommendation for the manager who approves this purchase.

{facts}

Write 2 to 4 plain sentences in English. Name the recommended vendor and say why it wins.
Say why each cheaper offer was not chosen. If nothing can be recommended, say that clearly.
Use only the facts above. Do not calculate new numbers. No headings and no lists."""


def write_facts(state):
    request, scores = state["request"], state["scores"]
    lines = [f"Request: {request['quantity']} x {request['item']}, "
             f"budget {request['budget']:,} EGP, needed in {request['days']} days."]

    best = scores[0] if scores and not scores[0]["problems"] else None
    if best:
        lines.append(f"Recommended: {best['vendor']}, {best['price']:,} EGP, {best['days']} days.")
    else:
        lines.append("Recommended: none, no offer meets all the conditions.")

    for q in scores:
        if q is not best:
            reason = ", ".join(q["problems"]) or "more expensive"
            lines.append(f"Not chosen: {q['vendor']}, {q['price']:,} EGP, {q['days']} days: {reason}.")
    return "\n".join(lines), best


def matches_facts(text, facts, best):
    """Every large number in the text must also be in the facts."""
    def amounts(value):
        found = re.findall(r"\d[\d,]*", value)
        return {n for n in (int(x.replace(",", "")) for x in found) if n >= 1000}

    return amounts(text) <= amounts(facts) and (best is None or best["vendor"] in text)


def report(state):
    facts, best = write_facts(state)
    text = llm.write(PROMPT.format(facts=facts))
    if not matches_facts(text, facts, best):
        log.warning("the report did not match the facts, using the plain version")
        text = facts
    return {"report": text}
