from pydantic import BaseModel, ConfigDict, Field

from services import llm
from services.database import list_names

PROMPT = """Read this purchase request. It can be in English or Arabic.

Products we buy: {products}

Rules:
- item must be one name from the list, written exactly the same. Use null if nothing matches.
- quantity is the number of units.
- budget is the total budget in Egyptian pounds. "900k" and "900 ألف" both mean 900000.
- days is how many days until the items are needed. Two weeks means 14.
- Use null for anything the request does not say. Never guess.

Request:
{text}"""


class PurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item: str | None = Field(description="product name from the list")
    quantity: int | None
    budget: int | None = Field(description="total budget in EGP")
    days: int | None = Field(description="days until needed")


def intake(state):
    products = list_names("products")
    prompt = PROMPT.format(products=", ".join(products), text=state["user_text"])
    request = llm.extract(PurchaseRequest, prompt).model_dump()

    # a wrong value is treated like a missing one, so the employee is asked again
    if request["item"] not in products:
        request["item"] = None
    for name in ("quantity", "budget", "days"):
        if request[name] is not None and request[name] <= 0:
            request[name] = None
    return {"request": request}
