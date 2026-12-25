"""Everything the CLI and the web pages need: start, answer, decide, read."""
import sqlite3
import uuid
from functools import lru_cache

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

import config
from graph.builder import build_graph
from services.database import connect


@lru_cache
def get_app():
    # Streamlit runs every click in a new thread
    conn = sqlite3.connect(config.CHECKPOINT_PATH, check_same_thread=False)
    return build_graph(SqliteSaver(conn))


def _thread(case_id):
    return {"configurable": {"thread_id": case_id}}


def _run(case_id, step):
    app = get_app()
    app.invoke(step, _thread(case_id))
    snapshot = app.get_state(_thread(case_id))

    if snapshot.interrupts:
        status = "waiting" if snapshot.interrupts[0].value["type"] == "approval" else "needs_info"
    else:
        status = "approved" if snapshot.values.get("order") else "rejected"

    with connect() as conn:
        conn.execute("UPDATE cases SET status = ? WHERE id = ?", (status, case_id))
    return get_case(case_id)


def _expect_pause(case_id, kind):
    pause = get_case(case_id)["pause"]
    if not pause or pause["type"] != kind:
        raise ValueError("This request has already moved on. Refresh the page.")


def create_case(user_text, department):
    case_id = uuid.uuid4().hex[:8]
    with connect() as conn:
        conn.execute(
            "INSERT INTO cases (id, department, user_text) VALUES (?, ?, ?)",
            (case_id, department, user_text),
        )
    return case_id


def process(case_id):
    """Run a new case, or continue one that stopped because of an error."""
    case = get_case(case_id)
    if case["state"]:
        return _run(case_id, None)
    return _run(case_id, {
        "case_id": case_id,
        "user_text": case["user_text"],
        "department": case["department"],
    })


def answer(case_id, fields):
    _expect_pause(case_id, "question")
    return _run(case_id, Command(resume=fields))


def decide(case_id, action):
    _expect_pause(case_id, "approval")
    return _run(case_id, Command(resume={"action": action}))


def get_case(case_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    if row is None:
        raise KeyError(case_id)
    snapshot = get_app().get_state(_thread(case_id))
    pause = snapshot.interrupts[0].value if snapshot.interrupts else None
    return {**dict(row), "state": snapshot.values, "pause": pause}


def list_cases(status=None):
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM cases WHERE ? IS NULL OR status = ? ORDER BY created_at DESC, rowid DESC",
            (status, status),
        )
        return [dict(row) for row in rows]
