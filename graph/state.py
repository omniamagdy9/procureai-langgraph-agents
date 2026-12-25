from typing import TypedDict

REQUIRED = ("item", "quantity", "budget", "days")


class ProcureState(TypedDict, total=False):
    case_id: str
    user_text: str
    department: str
    request: dict | None      # item, quantity, budget, days
    policy: dict | None       # min_quotes, min_rating, min_warranty, approver, notes, sources
    quotes: list | None
    scores: list | None       # the quotes in order, each with its problems
    report: str | None
    decision: dict | None
    revisions: int
    order: dict | None


def missing_fields(request):
    return [name for name in REQUIRED if not request.get(name)]
