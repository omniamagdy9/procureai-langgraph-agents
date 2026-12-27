"""Try the whole flow in the terminal."""
import logging
import sys

from services import cases, llm
from services.database import list_names
from tools.offers import open_offers, recommended, reviewed_offers

QUESTIONS = {
    "quantity": "How many units? ",
    "budget": "Total budget in EGP? ",
    "days": "Needed in how many days? ",
}


def ask_number(question):
    while True:
        answer = input(question).replace(",", "").strip()
        if answer.isdigit() and int(answer) > 0:
            return int(answer)
        print("Please write a number.")


def ask_choice(question, options):
    while True:
        answer = input(f"{question} ({' / '.join(options)}): ").strip().lower()
        for option in options:
            if option.lower() == answer:
                return option


def ask_employee(missing):
    print("\nSome details are missing.")
    return {
        name: ask_choice("Which product?", list_names("products")) if name == "item"
        else ask_number(QUESTIONS[name])
        for name in missing
    }


def show_offer(state):
    print(f"\n--- For the {state['policy']['approver']} ---\n{state['report']}\n")
    for q in reviewed_offers(state):
        note = ", ".join(q["problems"]) or "ok"
        print(f"  {q['vendor']:<18}{q['price']:>12,} EGP {q['days']:>4} days   {note}")
    for review in state["reviews"]:
        for text in review["notes"]:
            print(f"\n{review['reviewer']}: {text}")
    if state.get("choice"):
        print(f"\nJudge: {recommended(state)['vendor']}. {state['choice']['reason']}")
    print("\nPolicy:", "; ".join(f"rule {s['rule']} (page {s['page']})" for s in state["policy"]["sources"]))


def ask_decision(case):
    action = ask_choice("Decision", case["pause"]["actions"])
    offers = open_offers(case["state"])
    if action != "approve" or len(offers) < 2:
        return action, None, ""

    vendor = ask_choice("Which offer?", [o["vendor"] for o in offers])
    number = next(o["number"] for o in offers if o["vendor"] == vendor)
    if number == recommended(case["state"])["number"]:
        return action, number, ""
    return action, number, input("Why this offer? ")


def main():
    logging.basicConfig(level=logging.WARNING, format="  %(message)s")
    logging.getLogger("graph").setLevel(logging.INFO)

    try:
        llm.get_llm()
    except RuntimeError as error:
        sys.exit(str(error))

    department = ask_choice("Department", list_names("departments"))
    case_id = cases.create_case(input("What do you need? "), department)
    case = cases.process(case_id)

    while case["pause"]:
        if case["pause"]["type"] == "question":
            case = cases.answer(case_id, ask_employee(case["pause"]["missing"]))
        else:
            show_offer(case["state"])
            try:
                case = cases.decide(case_id, *ask_decision(case))
            except ValueError as problem:
                print(f"\n{problem}")

    order = case["state"].get("order")
    if order:
        print(f"\nOrder created: {order['vendor']}, {order['total']:,} EGP (storage/orders/{order['file']})")
    else:
        print("\nRequest rejected, no order was created.")


if __name__ == "__main__":
    main()
