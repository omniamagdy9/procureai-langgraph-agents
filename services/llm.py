import os
from functools import lru_cache

from langchain_groq import ChatGroq

import config


@lru_cache
def get_llm():
    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError("GROQ_API_KEY is missing. Copy .env.example to .env and add your key.")
    return ChatGroq(model=config.LLM_MODEL, temperature=0, max_retries=3)


def extract(schema, prompt):
    """Ask for an answer that fits a Pydantic model."""
    model = get_llm().with_structured_output(schema, method="json_schema", strict=True)
    return model.invoke(prompt)


def write(prompt):
    return get_llm().invoke(prompt).content.strip()
