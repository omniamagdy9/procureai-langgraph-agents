"""Parts that more than one page shows."""
import streamlit as st

from tools.offers import recommended


def plain(text):
    """Escape "$" because Streamlit reads it as a formula."""
    return text.replace("$", "\\$")


def show_quotes(offers):
    st.dataframe(
        [
            {
                "Vendor": q["vendor"],
                "Result": ", ".join(q["problems"]) or "Meets all conditions",
                "Total (EGP)": q["price"],
                "Days": q["days"],
                "Warranty (months)": q["warranty"],
                "Rating": q["rating"],
                "Specs": q.get("specs", ""),
            }
            for q in offers
        ],
        hide_index=True,
    )


def show_reviews(state):
    for review in state.get("reviews") or []:
        for note in review["notes"]:
            is_rule = "(rule" in note
            (st.warning if is_rule else st.info)(f"{review['reviewer']}: {note}")


def show_debate(state):
    for column, side in zip(st.columns(2), state["arguments"]):
        column.markdown(f"**For {side['vendor']}**")
        column.write(plain(side["text"]))
    st.markdown(f"**Judge: {recommended(state)['vendor']}**")
    st.write(plain(state["choice"]["reason"]))
