# ProcureAI

A team of agents that prepares purchase requests. An employee writes what they need in
English or Arabic, the agents check the company policy and compare vendor quotes, and a
manager makes the final decision. No order is created without that approval.

## How it works

```mermaid
flowchart TD
    E[Employee] --> S{Supervisor}
    S <--> I[Intake: text to fields]
    S <--> C[Clarify: ask for missing details]
    S <--> P[Policy: search the policy PDF]
    S <--> V[Vendor: read the quote PDFs]
    S <--> A[Analyst: check and rank offers]
    S <--> R[Report: explain the choice]
    S --> M{Manager}
    M -- approve --> O[Purchase order]
    M -- one more quote --> S
    M -- reject --> X[Closed]
```

| Agent | What it does | How |
|---|---|---|
| Intake | Reads item, quantity, budget and deadline | Groq LLM, structured output |
| Policy | Finds the rules for this purchase, with page numbers | Hybrid RAG and LLM |
| Vendor | Collects quotes and vendor ratings | PDF parsing and SQLite |
| Analyst | Rejects offers that break a rule, ranks the rest | Plain Python |
| Report | Explains the recommendation | LLM, checked against the facts |

## Design decisions

- **The supervisor uses rules, not an LLM.** The order of the work is known, so the first
  missing piece of the shared state decides which agent runs next.
- **The LLM never does the maths.** Prices, limits and ranking are calculated in Python.
- **Sources come from the PDF.** Rule numbers given by the model are kept only if the
  search really returned them, and the page number is read from the document.
- **Reports are checked.** If the text contains an amount that is not in the facts, the app
  shows a plain version instead.
- **Waiting requests are saved.** The graph pauses with `interrupt` and its state is stored
  in SQLite, so a request survives a restart.

## Setup

You need [uv](https://docs.astral.sh/uv/) and a free [Groq API key](https://console.groq.com/keys).

```bash
uv sync
```

Copy `.env.example` to `.env` and add your key:

```bash
cp .env.example .env
```

Build the database, the PDFs and the search index. The first run downloads the embedding
model (about 220 MB).

```bash
uv run python -m scripts.setup
```

## Run

```bash
uv run streamlit run app.py
```

The first page is for employees, the `manager` page in the sidebar is for approvals.
To try the same flow in the terminal:

```bash
uv run python main.py
```

Example request:

> We need 20 laptops within 14 days, budget 900,000 EGP

## Tests and evaluation

```bash
uv run pytest
uv run python -m eval.run search
uv run python -m eval.run intake
```

The tests replace the LLM with a fake one, so they need no key and no internet.
`search` compares vector, keyword and hybrid search on 20 questions.
`intake` measures the extracted fields on 30 requests, including incomplete ones.

## Docker

```bash
docker compose up --build
```

Then open http://localhost:8501.

## Project structure

```
app.py            employee page
pages/            manager page
main.py           terminal version
config.py         paths and settings
agents/           intake, policy, vendor, analyst, report
graph/            state, supervisor, pauses, builder
rag/              chunks, store, search
tools/            quotes, vendors, scoring, orders
services/         database, LLM, purchase cases
scripts/          builds the database, PDFs and index
data/             database schema and vendor quotes
policies/         purchasing policy
eval/             evaluation sets and script
tests/
storage/          generated files, not in Git
```

## Limits

- All vendors, prices, quotes and history are synthetic.
- There is no login. The app shows who must approve a request but does not verify it.
- Quote PDFs must follow the layout created by `scripts/make_pdfs.py`.
