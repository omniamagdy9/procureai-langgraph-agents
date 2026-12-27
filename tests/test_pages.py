import pytest
from streamlit.testing.v1 import AppTest

import config
from services import cases


@pytest.fixture(autouse=True)
def storage_is_ready(monkeypatch):
    # conftest already built the files, so the pages must not download the model
    monkeypatch.setattr("services.startup.setup", lambda: None)


def test_employee_page_sends_a_request(fake_llm):
    page = AppTest.from_file(str(config.ROOT / "app.py"), default_timeout=30).run()
    page.text_area[0].input("We need 20 laptops")
    page.button[0].click().run()
    assert not page.exception
    assert [c["status"] for c in cases.list_cases()] == ["waiting"]


def test_manager_page_approves(fake_llm):
    case = cases.process(cases.create_case("20 laptops", "HR"))
    page = AppTest.from_file(str(config.ROOT / "pages" / "manager.py"), default_timeout=30).run()
    assert not page.exception
    page.button(key=f"{case['id']}-approve").click().run()
    assert not page.exception
    assert cases.get_case(case["id"])["status"] == "approved"


def test_manager_page_approves_another_offer_with_a_reason(fake_llm):
    fake_llm.request = {"item": "Office Chair", "quantity": 10, "budget": 70_000, "days": 21}
    case = cases.process(cases.create_case("10 chairs", "HR"))
    page = AppTest.from_file(str(config.ROOT / "pages" / "manager.py"), default_timeout=30).run()
    page.selectbox(key=f"{case['id']}-offer").select("Q-012").run()

    page.button(key=f"{case['id']}-approve").click().run()
    assert "rule 4.4" in page.error[0].value

    page.text_input(key=f"{case['id']}-reason").input("We need them early").run()
    page.button(key=f"{case['id']}-approve").click().run()
    assert not page.exception
    assert cases.get_case(case["id"])["state"]["order"]["vendor"] == "Horus Group"


def test_patterns_page_runs_an_example_and_the_critic(fake_llm):
    fake_llm.request = {"item": "Office Chair", "quantity": 10, "budget": 70_000, "days": 21}
    page = AppTest.from_file(str(config.ROOT / "app.py"), default_timeout=30).run()
    page.switch_page("pages/patterns.py").run()
    assert not page.exception
    page.button[0].click().run()
    assert not page.exception
    assert "**Judge: Luxor Solutions**" in [m.value for m in page.markdown]
    # Streamlit prints the help of any object that stands alone on a line
    assert not page.get("doc_string")

    page.button[1].click().run()
    assert not page.exception
    assert "1,234" in page.error[-1].value
    assert page.success[-1].value == "Critic: accepted"
