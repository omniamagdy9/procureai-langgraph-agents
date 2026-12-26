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
