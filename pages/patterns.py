import streamlit as st

from agents.critic import critic
from agents.report import report, write_facts
from services import cases
from services.examples import EXAMPLES, run_example
from services.startup import prepare
from tools.offers import open_offers, recommended, reviewed_offers
from views import plain, show_debate, show_quotes

st.set_page_config(page_title="Agent patterns", page_icon="🧩")
prepare()

# node name: what the page calls it, and what it does
AGENTS = {
    "intake": ("Intake", "Read the request"),
    "clarify": ("Clarify", "Asked the employee"),
    "policy": ("Policy", "Searched the policy"),
    "vendor": ("Vendor", "Collected the quotes"),
    "analyst": ("Analyst", "Ranked the offers"),
    "it_review": ("IT review", "Checked the memory"),
    "finance_review": ("Finance review", "Checked the budget"),
    "compliance_review": ("Compliance review", "Looked for split requests"),
    "cheapest_side": ("Cheapest side", "Argued for the lowest price"),
    "rival_side": ("Rival side", "Argued for the other offer"),
    "judge": ("Judge", "Picked one offer"),
    "report": ("Report", "Wrote the recommendation"),
    "critic": ("Critic", "Checked the report"),
    "approval": ("Manager", "Approval"),
    "create_order": ("Order", "Created the purchase order"),
}


def describe(name, result):
    if name == "critic":
        return "Sent it back with one fix" if result.get("fix") else "Accepted the report"
    if name == "it_review" and result:
        rejected = len(result["reviews"][0]["rejected"])
        return f"Rejected {rejected} offer(s)" if rejected else "No objection"
    return AGENTS[name][1]


def show_steps(steps):
    st.caption("The supervisor chooses every step. Boxes in the same row ran at the same time.")
    for number, step in enumerate(steps, start=1):
        label, row = st.columns([1, 14], vertical_alignment="center")
        label.markdown(f"**{number}**")
        for box, (name, result) in zip(row.columns(len(step)), step.items()):
            box.container(border=True).markdown(f"**{AGENTS[name][0]}**  \n:small[{describe(name, result)}]")


def show_board(state):
    st.caption("Fan-out and blackboard: three reviewers work at the same time and write on one shared board.")
    if not state.get("reviews"):
        st.info("The reviewers did not run for this request.")
        return

    vendors = {o["number"]: o["vendor"] for o in state["scores"]}
    for column, review in zip(st.columns(3), state["reviews"]):
        with column.container(border=True):
            st.markdown(f"**{review['reviewer']}**")
            for note in review["notes"]:
                st.write(note)
            for number, reason in review["rejected"].items():
                st.error(f"{vendors[number]}: {reason}")
            if not review["notes"] and not review["rejected"]:
                st.write("Nothing to report.")
    st.markdown("**Offers after the review**")
    show_quotes(reviewed_offers(state))


def show_debate_tab(state):
    st.caption("Debate and judge: two agents argue for two offers, a third one picks the winner.")
    if state.get("choice"):
        show_debate(state)
    elif not state.get("reviews"):
        st.info("This request did not reach the debate.")
    elif len(open_offers(state)) < 2:
        st.info(f"Skipped: {len(open_offers(state))} offer(s) meet the conditions, so there is nothing to compare.")
    else:
        st.info("Skipped: the cheapest offer is also at least as good in delivery, warranty and rating.")


def show_revision(case, steps):
    st.caption("Answer revision: the critic checks every report. A wrong one goes back to the writer once.")
    for step in steps:
        if "report" in step and step["report"]:
            st.markdown(f"**Draft {step['report']['drafts']}**")
            st.write(plain(step["report"]["draft"]))
        if "critic" in step and step["critic"]:
            fix = step["critic"].get("fix")
            if fix:
                st.error(f"Critic: {fix}")
            else:
                st.success("Critic: accepted")

    if case["state"].get("report"):
        try_critic(case)


def try_critic(case):
    """The model rarely makes a mistake, so the visitor can write one. Nothing here is saved."""
    st.divider()
    st.markdown("**Try it yourself**")
    st.write("This report has a wrong price. Send it to the critic, or write your own mistake first.")

    state = case["state"]
    best = recommended(state)
    wrong = f"I recommend {best['vendor']} because it costs only 1,234 EGP." if best else "The best price is 1,234 EGP."
    text = st.text_area("Report", wrong, key=f"{case['id']}-wrong")
    with st.expander("Facts the critic compares with"):
        st.text(write_facts(state))
    if not st.button("Send to the critic"):
        return

    state = {**state, "draft": text, "drafts": 1, "fix": None}
    first = critic(state)
    if "fix" not in first:
        st.success("Critic: accepted, no mistake was found.")
        return
    st.error(f"Critic: {first['fix']}")
    try:
        with st.spinner("The writer is correcting the report..."):
            state.update(report({**state, **first}))
    except Exception as error:
        st.error(f"This step failed: {error}")
        return
    st.markdown("**Draft 2**")
    st.write(plain(state["draft"]))
    if critic(state)["report"] == state["draft"]:
        st.success("Critic: accepted")
    else:
        st.warning("Critic: still wrong, the manager would see the plain facts instead.")


st.title("Agent patterns")
st.write("Run an example, then see which agents worked on it and why.")

example = st.selectbox("Example", EXAMPLES, format_func=lambda e: e["title"])
with st.container(border=True):
    st.markdown(f"**{example['department']}** department")
    for text in dict.fromkeys(example["texts"]):
        st.markdown(f"> {text}")
    st.markdown(f"**What to expect:** {example['expect']}")

clicked = st.button("Run example", type="primary")
# always there, because the tabs below jump back to the first one if the page layout changes
progress = st.empty()
if clicked:
    try:
        with progress.status("The agents are working...") as status:
            def on_step(name):
                if name in AGENTS:
                    st.write(f"{AGENTS[name][0]} finished")

            st.session_state["request"] = run_example(example, on_step)
            status.update(label="Finished", state="complete")
    except Exception as error:
        st.error(f"This step failed: {error}")

rows = {row["id"]: row for row in cases.list_cases()}
if not rows:
    st.caption("No requests yet.")
    st.stop()

st.subheader("What happened")
case_id = st.selectbox(
    "Request", list(rows), key="request",
    format_func=lambda i: f"{rows[i]['user_text'][:60]} · {rows[i]['department']} · {i}",
)
case, steps = cases.get_case(case_id), cases.get_steps(case_id)
if case["status"] == "needs_info":
    st.warning("Some details are missing. Complete them on the first page.")
if case["status"] == "waiting":
    st.page_link("pages/manager.py", label="Open the manager page to decide", icon="✅")

tabs = st.tabs(["Steps", "Reviewers", "Debate", "Report check"])
with tabs[0]:
    show_steps(steps)
with tabs[1]:
    show_board(case["state"])
with tabs[2]:
    show_debate_tab(case["state"])
with tabs[3]:
    show_revision(case, steps)
