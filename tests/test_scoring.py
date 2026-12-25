from tools.scoring import find_problems, rank_quotes

REQUEST = {"budget": 900_000, "days": 14}
POLICY = {"min_rating": 3.0, "min_warranty": 24}


def quote(**changes):
    return {"vendor": "A", "price": 860_000, "days": 10, "warranty": 24, "rating": 4.0, **changes}


def test_good_quote_has_no_problems():
    assert find_problems(quote(), REQUEST, POLICY) == []


def test_limits_are_included():
    edge = quote(price=900_000, days=14, warranty=24, rating=3.0)
    assert find_problems(edge, REQUEST, POLICY) == []


def test_every_problem_is_listed():
    bad = quote(price=900_001, days=15, warranty=12, rating=2.9)
    assert find_problems(bad, REQUEST, POLICY) == [
        "over budget", "arrives too late", "warranty too short", "vendor rating too low"]


def test_unknown_vendor_is_a_problem():
    assert find_problems(quote(rating=None), REQUEST, POLICY) == ["vendor not registered"]


def test_cheapest_quote_loses_if_it_is_late():
    late = quote(vendor="B", price=700_000, days=30)
    assert rank_quotes([late, quote()], REQUEST, POLICY)[0]["vendor"] == "A"
