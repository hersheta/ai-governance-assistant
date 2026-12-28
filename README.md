# AI Governance Assistant

Describe an AI system, pick India, the EU or both, and get a plain report: the likely risk level, the rules that may apply and what to do next, each with the document name and section.

A learning project and working prototype. It runs on a local computer and is not legal advice.

**What is inside**

- **RAG:** searches public documents (the EU AI Act and India's AI Governance Guidelines) stored in Postgres with pgvector
- **Memory:** a paused check waits for your answers, and finished reports are saved
- **Guardrails:** common private data, such as emails and phone numbers, is removed before the AI sees the text and again from the AI's answer, and each quote is checked against the source
- **Evaluation:** sample cases and Ragas scores

**Built with:** Python, LangGraph, FastAPI, Postgres, pgvector, sentence-transformers, Ragas

## Use case

A company describes the AI system it is building for India, the EU, or both.
The assistant checks that description against the governance rules of those places.
It then says which rules likely apply, how risky the system is, and what to do next, with a source for each point.

It gives guidance only. It does not certify that a system is compliant, and it does not replace a legal expert.

## Example

**Input**

> We are building an AI tool that helps HR teams shortlist job candidates. It reads resumes, gives each candidate a score, and suggests the top 10. It uses names, education and work history. A recruiter makes the final decision. We will launch it in India and Germany.

**Output**

- Likely risk level
- Rules for each region, each marked **Applies**, **Does not apply** or **Not sure**
- A to-do list
- The document and section behind every point

## How it works

```mermaid
flowchart TD
    A["Description and region"] --> B["Pick out the facts"]
    B --> C{"Something important missing?"}
    C -->|yes| D["Ask the user"]
    C -->|no| E["Search only the documents of that region"]
    D --> E
    E --> F["AI compares facts with the rules"]
    F --> G["Check every source and quote"]
    G --> H["Report"]
```

1. The company writes a description and picks the region.
2. The LLM picks out the facts: purpose, data, users, region.
3. The assistant asks for anything important that is missing.
4. It searches the vector database, only in that region's documents.
5. The LLM compares the facts with the rules it found.
6. A check makes sure every point has a source.
7. The company gets the report.

## Rules the assistant must follow

- No source found means no claim.
- "Nothing found" is reported as **Not sure**, never as **Does not apply**.
- **Does not apply** needs a reason from the document itself.
- If the first search finds nothing, rewrite the question and search once more, then stop.
- Laws and voluntary guidance are always labelled differently.

## Setup

You need Python 3.10+ and a database. On this Mac the database is Postgres with pgvector, installed with Homebrew. On another computer, open Docker Desktop instead. Then run this inside the project folder:

```
python setup_project.py
```

On a Mac, use `python3`. It prints OK or TODO for each step, and is safe to run again.

## Folder structure

```
ai-governance-assistant/
  README.md            the use case (this file)
  setup_project.py     one-time setup
  docker-compose.yml   the same database, through Docker
  requirements.txt     Python libraries
  .env.example         names of the secret keys needed
  .gitignore           files Git must skip
  countries/           one folder per region
    eu/pack.yaml       document details for the EU
    india/pack.yaml    document details for India
  data/raw/            the PDF files you download
  prompts/             instructions for the LLM
  docs/                notes on the design
  src/
    ingest/            load PDFs, split them, store them
    search/            find the matching rules
    agent/             run the steps in order
    llm/               one place to call the AI model
    guardrails/        one file for each safety layer (see docs/guardrails.md)
    observability/     record every step
    memory/            remember paused checks and past reports
    api/               the web page and the API behind it
  evals/               sample cases and scoring
```

## Documents

Start with the first two. Add the rest once those give good answers.

| Region | Document | Type | Link |
|---|---|---|---|
| EU | AI Act, version of 27 July 2026 | Law | https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng/pdf |
| India | AI Governance Guidelines, November 2025 | Guidance | https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc2025115685601.pdf |
| India | DPDP Act 2023 | Law | https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf |
| Global | NIST AI RMF 1.0 | Guidance | https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf |
| Global | NIST Generative AI Profile | Guidance | https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf |

Use public documents only.

## Run it

1. Install Codex once: `curl -fsSL https://chatgpt.com/codex/install.sh | sh`, then sign in with `codex login`
   (uses your ChatGPT plan; for testing on your own computer only).
2. Load the documents: `.venv/bin/python -m src.ingest.store`
3. Start the app: `.venv/bin/python -m uvicorn src.api.app:app --port 8000`
4. Open http://127.0.0.1:8000

## Tests

Run each with `.venv/bin/python -m <name>`.

| Name | What it checks | Uses the AI |
|---|---|---|
| `evals.run_search` | search finds the expected sections (Ragas recall and precision) | No |
| `evals.run_sources` | made-up sources are removed | No |
| `evals.run_guardrails` | private data is removed and trick instructions are refused | No |
| `evals.run_flow` | the order of steps and follow-up questions | No |
| `evals.run_memory` | saving, restarting and deleting | No |
| `evals.run_input` | the AI refuses steering and abusive text, and allows normal text | Yes |
| `evals.run_support` | the AI catches quotes that do not support the verdict | Yes |
| `evals.run_report` | sample systems get the expected risk level and rules | Yes |
| `evals.run_ragas` | reasons follow from the quotes (Ragas faithfulness) | Yes |

## Before putting it online

- Use an AI model API key. The ChatGPT sign-in is for your own testing only.
- Add user accounts. Today anyone who can open the page sees all past checks.
- Get a legal expert to review sample reports.

## Build order

- [x] 1. Load the two documents and split them by article or section
- [x] 2. Search them and check that the right section comes back
- [x] 3. Pick out the facts and write the report
- [x] 4. Add sample cases and score the answers
- [x] 5. Add follow-up questions with LangGraph
- [x] 6. Add guardrails and tracking
- [ ] 7. Add the API and put it online (API and web page done, not online yet)
