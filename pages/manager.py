import streamlit as st

from services import cases
from services.startup import prepare

st.set_page_config(page_title="Manager approval", page_icon="✅")
prepare()
st.title("Waiting for approval")

LABELS = {"approve": "Approve", "revise": "Get one more quote", "reject": "Reject"}


def show_quotes(scores):
    st.dataframe(
        [
            {
                "Vendor": q["vendor"],
                "Total (EGP)": q["price"],
                "Days": q["days"],
                "Warranty (months)": q["warranty"],
                "Rating": q["rating"],
                "Result": ", ".join(q["problems"]) or "Meets all conditions",
            }
            for q in scores
        ],
        hide_index=True,
    )


def show_case(case):
    state, policy = case["state"], case["state"]["policy"]
    request = state["request"]

    st.subheader(f"{request['quantity']} x {request['item']} for {case['department']}")
    st.caption(f"Budget {request['budget']:,} EGP · needed in {request['days']} days · approver: {policy['approver']}")
    # escape "$" because Streamlit reads it as a formula
    st.write(state["report"].replace("$", "\\$"))
    show_quotes(state["scores"])

    if len(state["scores"]) < policy["min_quotes"]:
        st.warning(f"The policy asks for {policy['min_quotes']} quotes, but only {len(state['scores'])} were found.")
    for note in policy["notes"]:
        st.info(note)
    with st.expander("Policy rules used"):
        for source in policy["sources"]:
            st.write(f"Page {source['page']}: {source['text']}")

    for column, action in zip(st.columns(3), case["pause"]["actions"]):
        kind = "primary" if action == "approve" else "secondary"
        if column.button(LABELS[action], key=f"{case['id']}-{action}", type=kind):
            try:
                with st.spinner("Working..."):
                    cases.decide(case["id"], action)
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
