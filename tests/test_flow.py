import pytest

import config
from agents.report import matches_facts
from services import cases, llm
from services.database import connect


def send(department="Data"):
    return cases.process(cases.create_case("20 laptops", department))


def vendors(case):
    return [q["vendor"] for q in case["state"]["scores"]]


def count(table):
    with connect() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_stops_and_waits_for_the_manager(fake_llm):
    case = send()
    assert case["status"] == "waiting"
    assert vendors(case)[0] == "Delta Trading"
    assert case["pause"]["actions"] == ["approve", "revise", "reject"]
    assert "order" not in case["state"]


def test_sources_come_only_from_the_policy(fake_llm):
    # the fake model also claims a rule 9.9 that does not exist
    sources = send()["state"]["policy"]["sources"]
    assert "9.9" not in [s["rule"] for s in sources]
    assert all(s["rule"][0] == str(s["page"]) for s in sources)


def test_missing_details_are_asked_once(fake_llm):
    fake_llm.request["days"] = None
    case = send()
    assert case["status"] == "needs_info"
    assert case["pause"]["missing"] == ["days"]
    assert cases.answer(case["id"], {"days": 14})["status"] == "waiting"


def test_product_we_do_not_buy_is_asked_again(fake_llm):
    fake_llm.request["item"] = "Helicopter"
    assert send()["pause"]["missing"] == ["item"]


def test_approve_saves_the_order_and_the_pdf(fake_llm):
    before = count("orders")
    case = cases.decide(send()["id"], "approve")
    assert case["status"] == "approved"
    assert case["state"]["order"]["total"] == 860_000
    assert count("orders") == before + 1
    assert (config.ORDERS_DIR / case["state"]["order"]["file"]).exists()


def test_second_click_does_not_create_a_second_order(fake_llm):
    case = send()
    cases.decide(case["id"], "approve")
    before = count("orders")
    with pytest.raises(ValueError):
        cases.decide(case["id"], "approve")
    assert count("orders") == before


def test_reject_creates_no_order(fake_llm):
    before = count("orders")
    assert cases.decide(send()["id"], "reject")["status"] == "rejected"
    assert count("orders") == before


def test_revise_adds_a_quote_and_stops_after_two(fake_llm):
    case = send()
    assert len(vendors(case)) == 3
    case = cases.decide(case["id"], "revise")
    assert len(vendors(case)) == 4
    case = cases.decide(case["id"], "revise")
    assert case["pause"]["actions"] == ["approve", "reject"]


def test_cannot_approve_when_every_offer_is_late(fake_llm):
    fake_llm.request["days"] = 5
    assert send()["pause"]["actions"] == ["revise", "reject"]


def test_cannot_approve_with_too_few_quotes(fake_llm, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "QUOTES_DIR", tmp_path)
    case = send()
    assert case["state"]["scores"] == []
    assert case["pause"]["actions"] == ["revise", "reject"]


def test_waiting_request_survives_a_restart(fake_llm):
    case_id = send()["id"]
    cases.get_app.cache_clear()
    assert cases.decide(case_id, "approve")["status"] == "approved"


def test_request_continues_after_an_error(fake_llm, monkeypatch):
    def broken(prompt):
        raise ConnectionError("no internet")

    monkeypatch.setattr(llm, "write", broken)
    case_id = cases.create_case("20 laptops", "Data")
    with pytest.raises(ConnectionError):
        cases.process(case_id)
    assert cases.get_case(case_id)["status"] == "processing"

    monkeypatch.setattr(llm, "write", fake_llm.write)
    assert cases.process(case_id)["status"] == "waiting"


def test_report_with_an_invented_price_is_replaced(fake_llm):
    fake_llm.report = "I recommend Delta Trading at 700,000 EGP."
    assert send()["state"]["report"].startswith("Request: 20 x Laptop")


def test_matches_facts_checks_the_vendor_name():
    best = {"vendor": "Delta Trading"}
    assert matches_facts("Delta Trading costs 860,000 EGP.", "860,000 EGP", best)
    assert not matches_facts("Pick the second one.", "860,000 EGP", best)
