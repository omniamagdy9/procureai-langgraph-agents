"""Creates the policy document and one PDF for every vendor quote."""
import csv

from fpdf import FPDF

import config


def add_line(pdf, text, size=12, bold=False):
    pdf.set_font("Helvetica", "B" if bold else "", size)
    pdf.multi_cell(0, size * 0.7, text, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)


def make_policy():
    text = config.POLICY_TXT.read_text(encoding="utf-8")
    pdf = FPDF()
    # one section per page, so a page number is a useful source
    for section in text.split("# ")[1:]:
        title, body = section.split("\n", 1)
        pdf.add_page()
        add_line(pdf, title, size=18, bold=True)
        for rule in body.strip().split("\n"):
            add_line(pdf, rule)
    pdf.output(str(config.POLICY_PDF))
    return pdf.page_no()


def make_quotes():
    config.QUOTES_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.QUOTES_CSV, encoding="utf-8", newline="") as f:
        quotes = list(csv.DictReader(f))

    for quote in quotes:
        pdf = FPDF()
        pdf.add_page()
        add_line(pdf, "Quotation", size=20, bold=True)
        add_line(pdf, f"Quote number: {quote['number']}")
        add_line(pdf, f"Vendor: {quote['vendor']}")
        add_line(pdf, f"Product: {quote['product']}")
        add_line(pdf, f"Unit price: {int(quote['unit_price']):,} EGP")
        add_line(pdf, f"Delivery: {quote['delivery_days']} days")
        add_line(pdf, f"Warranty: {quote['warranty_months']} months")
        add_line(pdf, f"Specs: {quote['specs']}")
        pdf.output(str(config.QUOTES_DIR / f"{quote['number']}.pdf"))
    return len(quotes)
