import logging

import config
from agents.report import write_facts
from tools.checks import invented_amounts
from tools.offers import recommended

log = logging.getLogger(__name__)


def find_mistake(text, facts, best):
    """One concrete fix, or None if the report is fine."""
    invented = invented_amounts(text, facts)
    if invented:
        return f"these amounts are not in the facts: {', '.join(f'{n:,}' for n in invented)}."
    if best and best["vendor"] not in text:
        return f"the recommended vendor, {best['vendor']}, is not named."
    return None


def critic(state):
    facts = write_facts(state)
    mistake = find_mistake(state["draft"], facts, recommended(state))
    if not mistake:
        return {"report": state["draft"]}
    if state["drafts"] < config.MAX_DRAFTS:
        log.info("critic: %s", mistake)
        return {"fix": mistake}
    log.warning("the report is still wrong, using the plain version")
    return {"report": facts}
