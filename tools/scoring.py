def find_problems(quote, request, policy):
    problems = []
    if quote["price"] > request["budget"]:
        problems.append("over budget")
    if quote["days"] > request["days"]:
        problems.append("arrives too late")
    if quote["warranty"] < policy["min_warranty"]:
        problems.append("warranty too short")
    if quote["rating"] is None:
        problems.append("vendor not registered")
    elif quote["rating"] < policy["min_rating"]:
        problems.append("vendor rating too low")
    return problems


def best_first(offer):
    """Offers without problems come first, then the cheapest."""
    return len(offer["problems"]) > 0, offer["price"]


def rank_quotes(quotes, request, policy):
    ranked = [{**q, "problems": find_problems(q, request, policy)} for q in quotes]
    return sorted(ranked, key=best_first)
