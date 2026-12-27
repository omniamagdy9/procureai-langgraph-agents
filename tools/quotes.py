import logging
import re

from pypdf import PdfReader

import config

log = logging.getLogger(__name__)

FIELDS = {
    "number": r"Quote number: (\S+)",
    "vendor": r"Vendor: (.+)",
    "product": r"Product: (.+)",
    "unit_price": r"Unit price: ([\d,]+) EGP",
    "days": r"Delivery: (\d+) days",
    "warranty": r"Warranty: (\d+) months",
    "specs": r"Specs: (.+)",
}
NUMBERS = ("unit_price", "days", "warranty")


def read_quote(path):
    text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    quote = {}
    for name, pattern in FIELDS.items():
        match = re.search(pattern, text)
        if not match:
            raise ValueError(f"{name} not found")
        quote[name] = match.group(1).strip()
    for name in NUMBERS:
        quote[name] = int(quote[name].replace(",", ""))
    return quote


def find_quotes(product):
    """All readable quotes for one product, oldest first."""
    quotes = []
    for path in config.QUOTES_DIR.glob("*.pdf"):
        try:
            quote = read_quote(path)
        except Exception as error:
            # one damaged file should not stop the request
            log.warning("skipped %s: %s", path.name, error)
            continue
        if quote["product"] == product:
            quotes.append(quote)
    return sorted(quotes, key=lambda q: q["number"])
