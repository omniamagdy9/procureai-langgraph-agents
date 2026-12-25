from tools.scoring import rank_quotes


def analyst(state):
    return {"scores": rank_quotes(state["quotes"], state["request"], state["policy"])}
