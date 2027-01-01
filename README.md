# OpsPilot: Runbook Assistant Agent (RAG + Tool Use + Human Approval)

An on-call assistant that answers operations questions from internal runbooks and can
take actions, but **never runs a sensitive action without a human approving it**.

## What it demonstrates
- **RAG:** runbooks are split into sections and ranked with TF-IDF (scikit-learn); the model
  retrieves them through a `search_runbooks` tool and cites the section it used.
- **Tool use / agent loop:** Claude chooses between `search_runbooks`, `get_service_status`
  and `restart_service` in a multi-step loop with a step limit.
- **Human oversight:** `restart_service` only *queues* a request. A person approves or denies it
  in the CLI or through the REST API. Denied or unapproved actions never run.
- **Security basics:** API-key auth (constant-time compare), strict input validation
  (service allow-list, query length limits), Pydantic request validation, graceful tool errors.
- **Observability:** structured logging for tool calls, errors and approvals.
- **Testing and evaluation:** 20 unit/API tests using a scripted fake model (no API key needed),
  plus a retrieval eval (hit@1 / hit@3) on a labelled question set.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Run the tests and the eval (no API key needed)
```bash
pytest -q
python -m eval.eval_retrieval
```

## Chat in the terminal (needs an Anthropic API key)
```bash
export ANTHROPIC_API_KEY=your-key        # Windows PowerShell: $env:ANTHROPIC_API_KEY="your-key"
python -m opspilot.cli
```
Try: `payments-api error rate is high, what should I do?` then `restart payments-api`.
You will be asked to approve before anything runs.

## Run the REST API
```bash
export ANTHROPIC_API_KEY=your-key OPSPILOT_API_KEY=choose-a-secret
uvicorn opspilot.server:build_app --factory
```
| Method | Path | Purpose |
|---|---|---|
| POST | `/ask` | `{"question": "..."}` returns answer, tool calls, pending approval ids |
| GET | `/approvals` | list pending actions |
| POST | `/approvals/{id}/approve` | approve and run |
| POST | `/approvals/{id}/deny` | deny |

Send the header `X-API-Key: <OPSPILOT_API_KEY>` on every request.
Set a different model with `OPSPILOT_MODEL`.

## Project layout
```
opspilot/retriever.py   chunking + TF-IDF search
opspilot/tools.py       tool schemas, validation, implementations
opspilot/approvals.py   approval queue
opspilot/agent.py       agent loop
opspilot/api.py         FastAPI app     opspilot/cli.py  terminal UI
data/runbooks/          sample runbooks (replace with your own)
tests/  eval/           tests and retrieval evaluation
```

## Limitations (be upfront about these in interviews)
- Service status is simulated in memory; real use would call a monitoring API.
- Retrieval is keyword-based TF-IDF. A natural upgrade is embeddings plus a vector store.
- The approval queue is in memory and resets on restart; production would persist it and add per-user identity.
- The eval set is small (10 questions) and written by the author, so treat the numbers as a smoke test.

## Ideas to extend (each makes a stronger resume bullet)
1. Swap TF-IDF for embeddings and compare hit@k in the eval.
2. Persist approvals in PostgreSQL with SQLAlchemy and record who approved.
3. Add a React page that lists pending approvals with Approve/Deny buttons.
4. Add a Dockerfile and a GitHub Actions workflow that runs pytest.
