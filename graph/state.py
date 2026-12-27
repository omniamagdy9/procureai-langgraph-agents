from typing import Annotated, TypedDict

REQUIRED = ("item", "quantity", "budget", "days")


def add_or_clear(board, notes):
    """Agents that run together add to the same list. Writing None empties it."""
    return None if notes is None else (board or []) + notes


class ProcureState(TypedDict, total=False):
    case_id: str
    user_text: str
    department: str
    request: dict | None      # item, quantity, budget, days
    policy: dict | None       # min_quotes, min_rating, min_warranty, min_memory, approver, notes, sources
    quotes: list | None
    scores: list | None       # the quotes in order, each with its problems
    reviews: Annotated[list | None, add_or_clear]    # the board: reviewer, notes, rejected
    arguments: Annotated[list | None, add_or_clear]  # one argument for each side of the debate
    choice: dict | None       # number and reason from the judge
    draft: str | None         # a report that is not checked yet
    drafts: int | None        # how many were written so far
    fix: str | None           # what the critic wants changed
    report: str | None
    decision: dict | None
    revisions: int
    order: dict | None


def missing_fields(request):
    return [name for name in REQUIRED if not request.get(name)]
