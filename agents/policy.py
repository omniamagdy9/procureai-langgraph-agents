from pydantic import BaseModel, ConfigDict, Field

from rag.search import search
from services import llm

QUESTIONS = [
    "How many written quotations does a purchase of {budget:,} EGP need?",
    "Which vendor rating is too low to be selected?",
    "What warranty, memory and other rules apply to {item}?",
    "Who approves purchases of {budget:,} EGP?",
]

PROMPT = """You check purchases against the company policy. Use only the rules below.

Purchase: {quantity} x {item}, budget {budget:,} EGP.

Rules:
{rules}

Fill in:
- min_quotes: how many quotations this purchase needs, based on its budget.
- min_rating: the lowest vendor rating allowed.
- min_warranty: the minimum warranty in months for this item, or 0 if no rule sets one.
- min_memory: the minimum memory in GB for this item, or 0 if no rule sets one.
- approver: the job title of the person who must approve this purchase.
- notes: other rules in the list that the approver must check for this purchase. Can be empty.
- rules_used: the numbers of the rules you used, for example 3.3."""


class PolicyCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_quotes: int
    min_rating: float
    min_warranty: int = Field(description="months, 0 if there is no rule")
    min_memory: int = Field(description="GB, 0 if there is no rule")
    approver: str
    notes: list[str]
    rules_used: list[str] = Field(description="rule numbers such as 3.3")


def find_rules(request):
    found = {}
    for question in QUESTIONS:
        for chunk in search(question.format(**request)):
            found[chunk["rule"]] = chunk
    return found


def policy(state):
    request = state["request"]
    found = find_rules(request)
    rules = "\n".join(chunk["text"] for chunk in found.values())
    check = llm.extract(PolicyCheck, PROMPT.format(**request, rules=rules)).model_dump()

    # keep only rules that were really retrieved; the page comes from the PDF, not the model
    used = [found[rule] for rule in check.pop("rules_used") if rule in found]
    if not used:
        raise ValueError("The policy answer has no source. Try again.")
    check["sources"] = [{"rule": c["rule"], "page": c["page"], "text": c["text"]} for c in used]
    return {"policy": check}
