from pydantic import BaseModel, ConfigDict

from services import llm

PROMPT = """Read the memory size (RAM) of each laptop offer.

{offers}

Rules:
- memory_gb is the total memory of one laptop. "2 x 8 GB" means 16.
- Storage such as SSD or HDD is not memory.
- Use null if the memory is not written. Never guess."""


class LaptopMemory(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: str
    memory_gb: int | None


class MemoryList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    offers: list[LaptopMemory]


def it_review(state):
    request = state["request"]
    if request["item"] != "Laptop":
        return {"reviews": [{"reviewer": "IT", "notes": ["No IT rules for this product."], "rejected": {}}]}

    notes, rejected = [], {}
    if request["quantity"] > 10:
        notes.append("More than 10 laptops: the IT department must review the order first (rule 6.4).")

    # the model reads the specs, the comparison with the policy stays in Python
    needed = state["policy"].get("min_memory", 0)
    offers = [o for o in state["scores"] if not o["problems"]]
    if needed and offers:
        lines = "\n".join(f"{o['number']}: {o.get('specs', 'not written')}" for o in offers)
        answer = llm.extract(MemoryList, PROMPT.format(offers=lines))
        memory = {o.number: o.memory_gb for o in answer.offers}
        for offer in offers:
            size = memory.get(offer["number"])
            if size is None:
                rejected[offer["number"]] = "memory not stated"
            elif size < needed:
                rejected[offer["number"]] = f"{size} GB memory, {needed} GB needed"
    return {"reviews": [{"reviewer": "IT", "notes": notes, "rejected": rejected}]}
