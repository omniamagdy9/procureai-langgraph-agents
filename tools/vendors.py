from services.database import connect


def get_ratings(names):
    marks = ", ".join("?" * len(names))
    with connect() as conn:
        rows = conn.execute(f"SELECT name, rating FROM vendors WHERE name IN ({marks})", names)
        return {row["name"]: row["rating"] for row in rows}
