from tools.quotes import find_quotes
from tools.vendors import get_ratings


def vendor(state):
    request = state["request"]
    # every revision from the manager brings one more quote
    wanted = state["policy"]["min_quotes"] + state.get("revisions", 0)
    quotes = find_quotes(request["item"])[:wanted]

    ratings = get_ratings([q["vendor"] for q in quotes])
    for quote in quotes:
        quote["price"] = quote["unit_price"] * request["quantity"]
        quote["rating"] = ratings.get(quote["vendor"])
    return {"quotes": quotes}
