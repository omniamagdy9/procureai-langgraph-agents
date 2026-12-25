from langgraph.graph import END, START, StateGraph

from agents.analyst import analyst
from agents.intake import intake
from agents.policy import policy
from agents.report import report
from agents.vendor import vendor
from graph.pauses import approval, clarify
from graph.state import ProcureState
from graph.supervisor import supervisor
from tools.orders import save_order, write_order_pdf

# every worker reports back to the supervisor when it finishes
WORKERS = {
    "intake": intake,
    "clarify": clarify,
    "policy": policy,
    "vendor": vendor,
    "analyst": analyst,
    "report": report,
}


def create_order(state):
    best = state["scores"][0]
    order_id = save_order(state["case_id"], state["department"], state["request"], state["scores"], best)
    file = write_order_pdf(order_id, state["department"], state["request"], best)
    return {"order": {"id": order_id, "vendor": best["vendor"], "total": best["price"], "file": file}}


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
