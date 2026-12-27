import re


def amounts(text):
    """The large numbers in a text. Days and months are too small to count."""
    found = (int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", text))
    return {n for n in found if n >= 1000}


def invented_amounts(text, facts):
    return sorted(amounts(text) - amounts(facts))
