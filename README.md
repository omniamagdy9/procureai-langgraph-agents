# ProcureAI

A team of agents that prepares purchase requests. An employee writes what they need in
English or Arabic, the agents check the company policy, compare vendor quotes and review the
offers, and a manager makes the final decision. No order is created without that approval.

## Live Demo

**[Open ProcureAI](https://hbdur2ps2fbvug7vv6gdnd.streamlit.app/)**

Open the **patterns** page in the sidebar and run **Reviewers and debate**. It shows the
reviewers, the debate and the report check in one request.



## How it works

```mermaid
flowchart TD
    E[Employee] --> S{Supervisor}
    S <--> I[Intake: text to fields]
    S <--> C[Clarify: ask for missing details]
    S <--> P[Policy: search the policy PDF]
    S <--> V[Vendor: read the quote PDFs]
    S <--> A[Analyst: check and rank offers]
    S --> B1[IT review] & B2[Finance review] & B3[Compliance review]
    B1 & B2 & B3 --> S
    S -- two good offers --> D1[For the cheapest] & D2[For the rival]
    D1 & D2 --> S
    S <--> J[Judge: pick one]
    S <--> R[Report: explain the choice]
    S <--> K[Critic: check the report]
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
| IT review | Compares laptop memory with the policy | LLM reads the specs, Python compares |
| Finance review | Checks what is left of the department budget | SQLite |
| Compliance review | Warns about one purchase split into small requests | SQLite |
| Debate and judge | Argue for two good offers, then pick one | LLM |
| Report | Explains the recommendation | LLM |
| Critic | Sends a wrong report back once with one fix | Plain Python |

## Multi-agent patterns

| Pattern | Where it is used | Code |
|---|---|---|
| Supervisor | Decides which agent works next | `graph/supervisor.py` |
| Fan-out and blackboard | Three reviewers check the offers at the same time | `agents/it_review.py`, `finance_review.py`, `compliance_review.py` |
| Debate and judge | Two agents argue for two good offers, a third picks one | `agents/debate.py` |
| Answer revision | A critic sends a wrong report back to the writer | `agents/critic.py`, `report.py` |
| Human in the loop | The graph stops for missing details and for approval | `graph/pauses.py` |

### Fan-out and blackboard

The IT, finance and compliance reviewers run in parallel. They never talk to each other, each
one adds its notes to `reviews` in the shared state. An offer rejected by IT or finance cannot
be approved. Compliance only warns, because a person has to judge a possible split purchase.

### Debate and judge

The cheapest offer normally wins (rule 4.3). If another valid offer is faster, has a longer
warranty or a better rating, one agent argues for each offer and a judge picks one with a
reason. When there is no real choice, the debate is skipped and no LLM call is spent on it.

### Answer revision

The critic is plain Python. It looks for amounts that are not in the facts and for a missing
vendor name, then sends the report back with one concrete fix. After one correction, a report
that is still wrong is replaced by the plain facts.

### See them in the app

The `patterns` page has five ready examples:

| Example | What it shows |
|---|---|
| Reviewers and debate | IT rejects a laptop with 8 GB of memory, then two offers are debated |
| Debate, and a manager who disagrees | Approving another offer needs a written reason |
| No real choice, no debate | Only one offer is valid, so the debate is skipped |
| One purchase split into two requests | Compliance warns about the second request |
| The department budget is used up | Finance rejects every offer |

For each request the page shows the steps in order, the notes of the reviewers, the debate and
the report check.

## Design decisions

- **The supervisor uses rules, not an LLM.** The order of the work is known, so the first
  missing piece of the shared state decides which agent runs next.
- **The LLM never does the maths.** Prices, limits and ranking are calculated in Python.
- **Sources come from the PDF.** Rule numbers given by the model are kept only if the
  search really returned them, and the page number is read from the document.
- **The manager can disagree.** Another valid offer can be approved with a written reason
  (rule 4.4). The budget is checked again at that moment.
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

The first page is for employees, the `manager` page in the sidebar is for approvals. The
`patterns` page runs ready examples and shows which agents worked on a request.
To try the same flow in the terminal:

```bash
uv run python main.py
```

Example request:

> We need 20 laptops within 14 days, budget 900,000 EGP

To see the reviewers and the debate in one request:

> We need 25 laptops within 30 days, budget 1,200,000 EGP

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
pages/            manager and patterns pages
views.py          parts shared by the pages
main.py           terminal version
config.py         paths and settings
agents/           one file for each agent, the debate is in debate.py
graph/            state, supervisor, pauses, builder
rag/              chunks, store, search
tools/            quotes, vendors, scoring, offers, history, checks, orders
services/         database, LLM, purchase cases, examples, first start
scripts/          builds the database, PDFs and index
data/             database schema and vendor quotes
policies/         purchasing policy
eval/             evaluation sets and script
tests/
storage/          generated files, not in Git
```