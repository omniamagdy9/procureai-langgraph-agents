from langgraph.graph import END, START, StateGraph

from agents.analyst import analyst
from agents.compliance_review import compliance_review
from agents.critic import critic
from agents.debate import cheapest_side, judge, rival_side
from agents.finance_review import finance_review
from agents.intake import intake
from agents.it_review import it_review
from agents.policy import policy
from agents.report import report
from agents.vendor import vendor
from graph.pauses import approval, clarify
from graph.state import ProcureState
from graph.supervisor import supervisor
from tools.offers import reviewed_offers
from tools.orders import save_order, write_order_pdf

# every worker reports back to the supervisor when it finishes
WORKERS = {
    "intake": intake,
    "clarify": clarify,
    "policy": policy,
    "vendor": vendor,
    "analyst": analyst,
    "it_review": it_review,
    "finance_review": finance_review,
    "compliance_review": compliance_review,
    "cheapest_side": cheapest_side,
    "rival_side": rival_side,
    "judge": judge,
    "report": report,
    "critic": critic,
}


def create_order(state):
    offers = reviewed_offers(state)
    chosen = next(o for o in offers if o["number"] == state["decision"]["number"])
    order_id = save_order(state["case_id"], state["department"], state["request"], offers, chosen)
    file = write_order_pdf(order_id, state["department"], state["request"], chosen)
    return {"order": {"id": order_id, "vendor": chosen["vendor"], "total": chosen["price"], "file": file}}


def build_graph(checkpointer):
    graph = StateGraph(ProcureState)

    graph.add_node("supervisor", supervisor, destinations=(*WORKERS, "approval"))
    for name, worker in WORKERS.items():
        graph.add_node(name, worker)
        graph.add_edge(name, "supervisor")

    graph.add_node("approval", approval, destinations=("supervisor", "create_order", "approval", END))
    graph.add_node("create_order", create_order)

    graph.add_edge(START, "supervisor")
    graph.add_edge("create_order", END)
    return graph.compile(checkpointer=checkpointer)
