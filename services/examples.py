"""Ready requests that show one pattern each."""
from services import cases

EXAMPLES = [
    {
        "title": "Reviewers and debate",
        "department": "Data",
        "texts": ["We need 25 laptops within 30 days, budget 1,200,000 EGP"],
        "expect": "IT rejects Nile Supplies because of its 8 GB memory. "
                  "Then Delta Trading and Lotus Systems are debated.",
    },
    {
        "title": "Debate, and a manager who disagrees",
        "department": "Marketing",
        "texts": ["We need 10 office chairs within 21 days, budget 70,000 EGP"],
        "expect": "Luxor Solutions is cheaper, Horus Group is faster. On the manager page, "
                  "approving the offer that was not recommended needs a reason.",
    },
    {
        "title": "No real choice, no debate",
        "department": "Marketing",
        "texts": ["We need 20 laptops within 14 days, budget 900,000 EGP"],
        "expect": "Only Delta Trading meets the conditions, so the debate is skipped.",
    },
    {
        "title": "One purchase split into two requests",
        "department": "HR",
        "texts": ["We need 5 office chairs within 21 days, budget 40,000 EGP"] * 2,
        "expect": "The same request is sent twice. Compliance warns about the second one.",
    },
    {
        "title": "The department budget is used up",
        "department": "HR",
        "texts": ["We need 20 laptops within 14 days, budget 900,000 EGP",
                  "We need 5 laptops within 14 days, budget 230,000 EGP"],
        "approve_first": True,
        "expect": "The first request is approved automatically. Finance then rejects every offer "
                  "for the second one.",
    },
]


def run_example(example, on_step=None):
    """Send the requests of one example and return the id of the last one."""
    for number, text in enumerate(example["texts"], start=1):
        case_id = cases.create_case(text, example["department"])
        case = cases.process(case_id, on_step)

        is_last = number == len(example["texts"])
        pause = case["pause"] or {}
        # on a second run the budget is already gone, so there is nothing to approve
        if example.get("approve_first") and not is_last and "approve" in pause.get("actions", []):
            cases.decide(case_id, "approve")
    return case_id
