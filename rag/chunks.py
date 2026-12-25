import re

from pypdf import PdfReader

import config


def load_chunks():
    chunks = []
    for number, page in enumerate(PdfReader(config.POLICY_PDF).pages, start=1):
        # every rule starts on a new line with a number like 3.1
        title, *rules = re.split(r"\n(?=\d\.\d )", page.extract_text())
        for rule in rules:
            text = " ".join(rule.split())
            chunks.append({"rule": text[:3], "page": number, "text": f"{title.strip()}: {text}"})
    return chunks
