import pytest

import config
from rag.chunks import load_chunks
from rag.search import fuse, search
from tools.quotes import find_quotes


@pytest.fixture(autouse=True)
def storage(fake_llm):
    pass


def test_every_rule_becomes_one_chunk():
    chunks = load_chunks()
    rules = [c["rule"] for c in chunks]
    assert len(rules) == len(set(rules))
    assert all(c["rule"][0] == str(c["page"]) for c in chunks)


def test_search_finds_the_quotation_rule_and_its_page():
    results = search("How many written quotations above 500,000 EGP?")
    assert {"3.3": 3}.items() <= {r["rule"]: r["page"] for r in results}.items()


def test_fuse_prefers_rules_found_by_both_searches():
    assert fuse(["1.1", "2.2"], ["2.2", "3.3"])[0] == "2.2"


def test_quotes_are_read_from_pdf():
    first = find_quotes("Laptop")[0]
    assert first == {"number": "Q-001", "vendor": "Nile Supplies", "product": "Laptop",
                     "unit_price": 39_000, "days": 30, "warranty": 24,
                     "specs": "Core i5, 8 GB RAM, 512 GB SSD"}


def test_damaged_quote_is_skipped():
    (config.QUOTES_DIR / "broken.pdf").write_text("not a pdf")
    assert len(find_quotes("Laptop")) == 6
