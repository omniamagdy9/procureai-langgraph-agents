"""The report revision, the three reviewers and the debate."""
import sqlite3

import pytest

import config
from agents.critic import find_mistake
from services import cases, llm
from services.database import connect, upgrade
from services.examples import EXAMPLES, run_example
from tools.history import budget_left

CHAIRS = {"item": "Office Chair", "quantity": 10, "budget": 70_000, "days": 21}
CHEAPEST, RIVAL = "Q-013", "Q-012"


def send(department="Data"):
    return cases.process(cases.create_case("a request", department))


def review(case, name):
    return next(r for r in case["state"]["reviews"] if r["reviewer"] == name)


# report revision

def test_wrong_report_is_corrected_once(fake_llm):
    fake_llm.reports = ["I recommend Delta Trading at 700,000 EGP."]
    state = send()["state"]
    assert state["report"] == "I recommend Delta Trading because it meets all the conditions."
    assert state["drafts"] == 2
    assert "700,000" in fake_llm.prompts[-1]


def test_report_that_stays_wrong_is_replaced_by_the_facts(fake_llm):
    fake_llm.reports = ["Delta Trading costs 700,000 EGP."] * 2
    state = send()["state"]
    assert state["report"].startswith("Request: 20 x Laptop")
    assert state["drafts"] == 2


def test_find_mistake():
    best = {"vendor": "Delta Trading"}
    assert find_mistake("Delta Trading costs 860,000 EGP.", "860,000 EGP", best) is None
    assert "Delta Trading" in find_mistake("Pick the second one.", "860,000 EGP", best)
    assert "700,000" in find_mistake("Delta Trading, 700,000 EGP.", "860,000 EGP", best)


# reviewers

def test_all_reviewers_write_on_the_board_once(fake_llm):
    case = send()
    assert sorted(r["reviewer"] for r in case["state"]["reviews"]) == ["Compliance", "Finance", "IT"]
    case = cases.decide(case["id"], "revise")
    assert len(case["state"]["reviews"]) == 3


def test_it_rejects_a_laptop_with_little_memory(fake_llm):
    fake_llm.memory = {"Q-002": 8}
    case = send()
    assert review(case, "IT")["rejected"] == {"Q-002": "8 GB memory, 16 GB needed"}
    assert "rule 6.4" in review(case, "IT")["notes"][0]
    assert case["pause"]["actions"] == ["revise", "reject"]


def test_it_rejects_a_laptop_without_a_known_memory(fake_llm):
    fake_llm.memory = {"Q-002": None}
    assert review(send(), "IT")["rejected"] == {"Q-002": "memory not stated"}


def test_finance_counts_the_approved_orders(fake_llm):
    case = send("HR")
    waiting = send("HR")
    cases.decide(case["id"], "approve")
    assert budget_left("HR") == 1_000_000 - 860_000

    # this one was fine when it was reviewed, but the money is gone now
    with pytest.raises(ValueError, match="budget"):
        cases.decide(waiting["id"], "approve")
    assert cases.get_case(waiting["id"])["status"] == "waiting"
    assert "Q-002" in review(send("HR"), "Finance")["rejected"]


def test_split_purchase_is_reported(fake_llm):
    fake_llm.request = {**CHAIRS, "quantity": 5, "budget": 40_000}
    assert review(send(), "Compliance")["notes"] == []
    assert "80,000 EGP together" in review(send(), "Compliance")["notes"][0]
    # another department is not part of it
    assert review(send("HR"), "Compliance")["notes"] == []


def test_only_the_failed_reviewer_runs_again(fake_llm, monkeypatch):
    working = llm.extract

    def broken(schema, prompt):
        if schema.__name__ == "MemoryList":
            raise ConnectionError("no internet")
        return working(schema, prompt)

    monkeypatch.setattr(llm, "extract", broken)
    case_id = cases.create_case("20 laptops", "Data")
    with pytest.raises(ConnectionError):
        cases.process(case_id)
    monkeypatch.setattr(llm, "extract", working)
    assert len(cases.process(case_id)["state"]["reviews"]) == 3


# debate

def test_no_debate_with_one_good_offer(fake_llm):
    state = send()["state"]
    assert "arguments" not in state and "choice" not in state


def test_judge_can_pick_the_more_expensive_offer(fake_llm):
    fake_llm.request, fake_llm.winner = CHAIRS, RIVAL
    case = send()
    assert {a["number"] for a in case["state"]["arguments"]} == {CHEAPEST, RIVAL}
    assert "Horus Group" in case["state"]["report"]
    order = cases.decide(case["id"], "approve")["state"]["order"]
    assert (order["vendor"], order["total"]) == ("Horus Group", 56_000)


@pytest.mark.parametrize("winner, reason", [("Q-999", "Best."), (RIVAL, "It saves 9,999 EGP.")])
def test_bad_verdict_falls_back_to_the_cheapest(fake_llm, winner, reason):
    fake_llm.request, fake_llm.winner, fake_llm.reason = CHAIRS, winner, reason
    assert send()["state"]["choice"]["number"] == CHEAPEST


def test_another_offer_needs_a_reason(fake_llm):
    fake_llm.request, fake_llm.winner = CHAIRS, CHEAPEST
    case = send()
    with pytest.raises(ValueError, match="rule 4.4"):
        cases.decide(case["id"], "approve", RIVAL)
    done = cases.decide(case["id"], "approve", RIVAL, "We need them early")
    assert done["state"]["order"]["vendor"] == "Horus Group"
    assert done["state"]["decision"]["reason"] == "We need them early"
    with connect() as conn:
        saved = conn.execute("""SELECT v.name FROM orders o JOIN quotes q ON q.id = o.quote_id
                                JOIN vendors v ON v.id = q.vendor_id ORDER BY o.id DESC""").fetchone()
    assert saved["name"] == "Horus Group"


def test_an_offer_with_problems_cannot_be_approved(fake_llm):
    with pytest.raises(ValueError, match="conditions"):
        cases.decide(send()["id"], "approve", "Q-001", "It is cheap")


def test_a_new_quote_starts_a_new_debate(fake_llm):
    fake_llm.request, fake_llm.winner = CHAIRS, RIVAL
    case = cases.decide(send()["id"], "revise")
    assert len(case["state"]["arguments"]) == 2


# what the patterns page shows

def test_steps_keep_the_order_and_the_parallel_agents(fake_llm):
    fake_llm.request = CHAIRS
    fake_llm.reports = ["It costs 999,000 EGP."]
    steps = cases.get_steps(send()["id"])
    assert [set(step) for step in steps] == [
        {"intake"}, {"policy"}, {"vendor"}, {"analyst"},
        {"it_review", "finance_review", "compliance_review"},
        {"cheapest_side", "rival_side"}, {"judge"},
        {"report"}, {"critic"}, {"report"}, {"critic"}, {"approval"},
    ]
    assert "999,000" in steps[8]["critic"]["fix"]


def test_budget_example_can_run_twice(fake_llm):
    example = next(e for e in EXAMPLES if e.get("approve_first"))
    for _ in range(2):
        case = cases.get_case(run_example(example))
        assert "approve" not in case["pause"]["actions"]


# older databases

def test_old_database_gets_the_new_columns(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "old.db")
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("CREATE TABLE cases (id TEXT PRIMARY KEY)")
    conn.close()
    upgrade()
    upgrade()
    with connect() as conn:
        assert [r["name"] for r in conn.execute("PRAGMA table_info(cases)")] == ["id", "product", "budget"]
