import re
import shutil

import pytest

import config
from agents.policy import PolicyCheck
from rag import search
from scripts.make_data import make_data
from scripts.make_pdfs import make_policy, make_quotes
from services import cases, llm


@pytest.fixture(scope="session")
def built_storage(tmp_path_factory):
    folder = tmp_path_factory.mktemp("storage")
    patch = pytest.MonkeyPatch()
    use_folder(patch, folder)
    make_data()
    make_policy()
    make_quotes()
    patch.undo()
    return folder


def use_folder(patch, folder):
    patch.setattr(config, "DB_PATH", folder / "procure.db")
    patch.setattr(config, "CHECKPOINT_PATH", folder / "checkpoints.db")
    patch.setattr(config, "POLICY_PDF", folder / "policy.pdf")
    patch.setattr(config, "QUOTES_DIR", folder / "quotes")
    patch.setattr(config, "ORDERS_DIR", folder / "orders")


class FakeLLM:
    """Answers like a well behaved model, so tests need no key and no internet."""

    def __init__(self):
        self.request = {"item": "Laptop", "quantity": 20, "budget": 900_000, "days": 14}
        self.report = None

    def extract(self, schema, prompt):
        if schema is PolicyCheck:
            budget = int(re.search(r"budget ([\d,]+)", prompt).group(1).replace(",", ""))
            quotes, approver = (3, "Finance Director") if budget > 500_000 else (2, "department manager")
            return PolicyCheck(min_quotes=quotes, min_rating=3.0, min_warranty=24, approver=approver,
                               notes=[], rules_used=["3.3", "4.1", "9.9"])
        return schema(**self.request)

    def write(self, prompt):
        if self.report:
            return self.report
        best = re.search(r"Recommended: ([^,]+)", prompt).group(1)
        return f"I recommend {best} because it meets all the conditions."


@pytest.fixture
def fake_llm(monkeypatch, built_storage, tmp_path):
    # every test works on its own copy
    use_folder(monkeypatch, shutil.copytree(built_storage, tmp_path / "storage"))
    cases.get_app.cache_clear()
    search._keyword_index.cache_clear()
    monkeypatch.setattr(search, "vector_rank", lambda question: [])

    fake = FakeLLM()
    monkeypatch.setattr(llm, "extract", fake.extract)
    monkeypatch.setattr(llm, "write", fake.write)
    return fake
