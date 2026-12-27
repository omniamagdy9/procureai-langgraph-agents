"""What the departments already asked for and spent through the app."""
import config
from services.database import connect


def budget_left(department):
    """The department budget minus the orders approved this year."""
    with connect() as conn:
        row = conn.execute(
            """SELECT d.budget - COALESCE(SUM(q.total_price), 0) AS money
               FROM departments d
               LEFT JOIN cases c ON c.department = d.name
                    AND strftime('%Y', c.created_at) = strftime('%Y', 'now')
               LEFT JOIN orders o ON o.id = c.order_id
               LEFT JOIN quotes q ON q.id = o.quote_id
               WHERE d.name = ?""",
            (department,),
        ).fetchone()
    return row["money"]


def recent_requests(case_id, department, product):
    """Budgets of other recent requests for the same product, without the rejected ones."""
    with connect() as conn:
        rows = conn.execute(
            """SELECT budget FROM cases
               WHERE id != ? AND department = ? AND product = ? AND status != 'rejected'
               AND created_at >= datetime('now', ?)""",
            (case_id, department, product, f"-{config.SPLIT_DAYS} days"),
        )
        return [row["budget"] for row in rows]
