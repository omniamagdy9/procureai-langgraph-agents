import re
import shutil

import pytest

import config
from agents.debate import Verdict
from agents.it_review import MemoryList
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
        self.reports = []   # used first, one for each draft
        self.memory = {}    # quote number: GB, everything else gets 16
        self.winner = None  # quote number for the judge, or the first side
        self.reason = "It is the better choice."
        self.prompts = []

    def extract(self, schema, prompt):
        if schema is PolicyCheck:
            budget = int(re.search(r"budget ([\d,]+)", prompt).group(1).replace(",", ""))
            quotes, approver = (3, "Finance Director") if budget > 500_000 else (2, "department manager")
            return PolicyCheck(min_quotes=quotes, min_rating=3.0, min_warranty=24 if " x Laptop" in prompt else 0,
                               min_memory=16 if " x Laptop" in prompt else 0, approver=approver, notes=[], rules_used=["3.3", "4.1", "9.9"])
        numbers = re.findall(r"^(Q-\d+)", prompt, re.M)
        if schema is MemoryList:
            return MemoryList(offers=[{"number": n, "memory_gb": self.memory.get(n, 16)} for n in numbers])
        if schema is Verdict:
            return Verdict(number=self.winner or numbers[0], reason=self.reason)
        return schema(**self.request)

    def write(self, prompt):
        self.prompts.append(prompt)
        if "Argue for" in prompt:
            return "This offer is the better one."
        if self.reports:
            return self.reports.pop(0)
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
