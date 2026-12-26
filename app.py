import streamlit as st

import config
from services import cases
from services.database import list_names
from services.startup import prepare

st.set_page_config(page_title="ProcureAI", page_icon="📦")
prepare()

STATUS = {
    "processing": "Stopped before finishing",
    "needs_info": "Needs more details",
    "waiting": "Waiting for the manager",
    "approved": "Approved",
    "rejected": "Rejected",
}


def run(action, *args):
    """Run one step and keep the error on the page instead of crashing it."""
    try:
        with st.spinner("The agents are working..."):
            action(*args)
    except Exception as error:
        st.error(f"This step failed: {error}")
        return
    st.rerun()


def ask_details(case):
    st.write("Some details are missing. Please complete them.")
    with st.form(f"details-{case['id']}"):
        fields = {}
        for name in case["pause"]["missing"]:
            if name == "item":
                fields[name] = st.selectbox("Product", list_names("products"))
            else:
                label = {"quantity": "Quantity", "budget": "Total budget (EGP)", "days": "Needed in (days)"}[name]
                fields[name] = st.number_input(label, min_value=1, step=1)
        if st.form_submit_button("Send"):
            run(cases.answer, case["id"], fields)


def show_order(case):
    order = case["state"]["order"]
    st.write(f"{order['vendor']}, {order['total']:,} EGP")
    path = config.ORDERS_DIR / order["file"]
    if path.exists():
        st.download_button("Download purchase order", path.read_bytes(), order["file"], key=case["id"])


st.title("Purchase requests")

with st.form("new", clear_on_submit=True):
    department = st.selectbox("Department", list_names("departments"))
    text = st.text_area("What do you need?", placeholder="We need 20 laptops within 14 days, budget 900,000 EGP")
    if st.form_submit_button("Send request", type="primary"):
        if text.strip():
            run(cases.process, cases.create_case(text.strip(), department))
        else:
            st.warning("Please describe what you need.")

st.subheader("Recent requests")
rows = cases.list_cases()
if not rows:
    st.caption("No requests yet.")

for row in rows[:20]:
    with st.expander(f"{row['user_text'][:60]} · {STATUS[row['status']]}", expanded=row["status"] == "needs_info"):
        st.caption(f"{row['department']} · {row['id']}")
        if row["status"] == "needs_info":
            ask_details(cases.get_case(row["id"]))
        elif row["status"] == "approved":
            show_order(cases.get_case(row["id"]))
        elif row["status"] == "processing" and st.button("Try again", key=row["id"]):
            run(cases.process, row["id"])
