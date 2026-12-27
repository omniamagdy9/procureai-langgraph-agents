from services import llm
from tools.offers import recommended, reviewed_offers

PROMPT = """Write a short recommendation for the manager who approves this purchase.

{facts}

Write 2 to 4 plain sentences in English. Name the recommended vendor and say why it wins.
Say why each cheaper offer was not chosen. If nothing can be recommended, say that clearly.
Use only the facts above. Do not calculate new numbers. No headings and no lists."""

FIX = """

Your last version was:
{draft}

Correct this mistake and keep the rest: {fix}"""


def write_facts(state):
    request, best = state["request"], recommended(state)
    lines = [f"Request: {request['quantity']} x {request['item']}, "
             f"budget {request['budget']:,} EGP, needed in {request['days']} days."]
    if best:
        lines.append(f"Recommended: {best['vendor']}, {best['price']:,} EGP, {best['days']} days.")
        if state.get("choice"):
            lines.append(f"Reason: {state['choice']['reason']}")
    else:
        lines.append("Recommended: none, no offer meets all the conditions.")

    for o in reviewed_offers(state):
        if best and o["number"] == best["number"]:
            continue
        reason = ", ".join(o["problems"])
        if not reason:
            reason = "more expensive" if o["price"] > best["price"] else "meets the conditions, but is not the better choice"
        lines.append(f"Not chosen: {o['vendor']}, {o['price']:,} EGP, {o['days']} days: {reason}.")
    return "\n".join(lines)


def report(state):
    prompt = PROMPT.format(facts=write_facts(state))
    if state.get("fix"):
        prompt += FIX.format(draft=state["draft"], fix=state["fix"])
    return {"draft": llm.write(prompt), "fix": None, "drafts": (state.get("drafts") or 0) + 1}
