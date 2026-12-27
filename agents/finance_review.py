from tools.history import budget_left


def finance_review(state):
    left = budget_left(state["department"])
    rejected = {o["number"]: "department budget is not enough" for o in state["scores"] if o["price"] > left}
    note = f"The {state['department']} department has {left:,} EGP left this year."
    return {"reviews": [{"reviewer": "Finance", "notes": [note], "rejected": rejected}]}
