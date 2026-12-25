from fpdf import FPDF

import config
from services.database import connect


def save_order(case_id, department, request, quotes, chosen):
    """Save the request, its quotes and the order together, or nothing at all."""
    with connect() as conn:
        existing = conn.execute("SELECT order_id FROM cases WHERE id = ?", (case_id,)).fetchone()
        if existing["order_id"]:
            return existing["order_id"]

        request_id = conn.execute(
            """INSERT INTO requests (department_id, product_id, quantity, budget)
               SELECT d.id, p.id, ?, ? FROM departments d, products p
               WHERE d.name = ? AND p.name = ?""",
            (request["quantity"], request["budget"], department, request["item"]),
        ).lastrowid

        for quote in quotes:
            quote_id = conn.execute(
                """INSERT INTO quotes (request_id, vendor_id, total_price, delivery_days)
                   SELECT ?, id, ?, ? FROM vendors WHERE name = ?""",
                (request_id, quote["price"], quote["days"], quote["vendor"]),
            ).lastrowid
            if quote["number"] == chosen["number"]:
                chosen_id = quote_id

        order_id = conn.execute(
            "INSERT INTO orders (request_id, quote_id) VALUES (?, ?)", (request_id, chosen_id)
        ).lastrowid
        conn.execute("UPDATE cases SET order_id = ? WHERE id = ?", (order_id, case_id))
        return order_id


def write_order_pdf(order_id, department, request, chosen):
    config.ORDERS_DIR.mkdir(parents=True, exist_ok=True)
    path = config.ORDERS_DIR / f"PO-{order_id:05d}.pdf"

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 16, f"Purchase order PO-{order_id:05d}", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", size=12)
    for label, value in [
        ("Department", department),
        ("Vendor", chosen["vendor"]),
        ("Quote", chosen["number"]),
        ("Item", request["item"]),
        ("Quantity", request["quantity"]),
        ("Unit price", f"{chosen['unit_price']:,} EGP"),
        ("Total", f"{chosen['price']:,} EGP"),
        ("Delivery", f"{chosen['days']} days"),
        ("Warranty", f"{chosen['warranty']} months"),
    ]:
        pdf.cell(45, 9, label)
        pdf.cell(0, 9, str(value), new_x="LMARGIN", new_y="NEXT")

    pdf.output(str(path))
    return path.name
