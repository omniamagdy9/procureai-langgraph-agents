import streamlit as st

from services import cases
from services.startup import prepare
from tools.offers import open_offers, recommended, reviewed_offers
from views import plain, show_debate, show_quotes, show_reviews

st.set_page_config(page_title="Manager approval", page_icon="✅")
prepare()
st.title("Waiting for approval")

LABELS = {"approve": "Approve", "revise": "Get one more quote", "reject": "Reject"}


def pick_offer(case):
    """The recommended offer is selected first, any other one needs a reason."""
    offers, best = open_offers(case["state"]), recommended(case["state"])
    if len(offers) < 2:
        return best["number"], ""
    names = {o["number"]: f"{o['vendor']}, {o['price']:,} EGP" for o in offers}
    names[best["number"]] += " (recommended)"
    number = st.selectbox("Offer to approve", list(names), index=list(names).index(best["number"]),
                          format_func=names.get, key=f"{case['id']}-offer")
    if number == best["number"]:
        return number, ""
    return number, st.text_input("Why this offer?", key=f"{case['id']}-reason")


def show_case(case):
    state, policy = case["state"], case["state"]["policy"]
    request = state["request"]

    st.subheader(f"{request['quantity']} x {request['item']} for {case['department']}")
    st.caption(f"Budget {request['budget']:,} EGP · needed in {request['days']} days · approver: {policy['approver']}")
    st.write(plain(state["report"]))
    show_quotes(reviewed_offers(state))
    if state.get("choice"):
        with st.expander("Debate between the two best offers"):
            show_debate(state)

    if len(state["scores"]) < policy["min_quotes"]:
        st.warning(f"The policy asks for {policy['min_quotes']} quotes, but only {len(state['scores'])} were found.")
    show_reviews(state)
    for note in policy["notes"]:
        st.info(note)
    with st.expander("Policy rules used"):
        for source in policy["sources"]:
            st.write(f"Page {source['page']}: {source['text']}")

    number, reason = pick_offer(case) if "approve" in case["pause"]["actions"] else (None, "")
    for column, action in zip(st.columns(3), case["pause"]["actions"]):
        kind = "primary" if action == "approve" else "secondary"
        if column.button(LABELS[action], key=f"{case['id']}-{action}", type=kind):
            try:
                with st.spinner("Working..."):
                    cases.decide(case["id"], action, number, reason)
            except Exception as error:
                st.error(f"This step failed: {error}")
            else:
                st.rerun()


waiting = cases.list_cases("waiting")
if not waiting:
    st.caption("Nothing to approve right now.")
for row in waiting:
    with st.container(border=True):
        show_case(cases.get_case(row["id"]))
