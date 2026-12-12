<p align="center"><img src="assets/Voxacare_Full_Logo.png" width="380" alt="Voxacare"></p>

# Voxacare

Voice-to-record assistant for hospital care teams. After a care act, a caregiver dictates what happened; an LLM turns the dictation into structured entries of the patient file; the caregiver checks and validates them; an agent answers the team's questions about the patient, citing the patient file and public care guidelines.

> Student project (ECAM Brussels, 5eiai50 AI project, 2026-2027). All patients and data are fictional, with pseudonyms only. Not a medical device: the tool never diagnoses or decides, and nothing is saved without a caregiver's validation.

**Use case.** Psychiatric hospital care teams (nurses, care assistants, occupational therapists, psychologists, doctors...), with a general hospital patient as a control case. SDG targets 3.4 (mental health) and 3.8 (quality of care).

## What it does
- **Dictation → patient file**: a gate in code (empty or too short dictations make no model call), an LLM with structured output (Pydantic, one retry with the validation error), checks in code (a route or a drug is kept only if it was said; drugs mapped to their active substance with the Belgian SAM table), then review and validation by the caregiver. Entries are append-only in PostgreSQL: a trigger refuses any UPDATE or DELETE.
- **Team questions**: an input guardrail (LLM judge, blocks out-of-scope requests and prompt injections, fails closed), conversation compaction above a threshold, then an agent bound to one patient. The patient file is injected in the prompt; tools: public guidelines search (hybrid BM25 + embeddings), drug lookup through a local MCP server, and an archive search for long stays. Every citation is checked in code.
- **Footprint tracking**: every LLM call is logged (tokens, latency, cost, EcoLogits estimate of energy and gCO2e) in `logs/calls_log.csv`; local inference is measured with CodeCarbon.

| Step | Model |
|---|---|
| Extraction | `ministral-8b-latest` (Mistral API) |
| Guardrail | `ministral-3b`, local with Ollama (or the API if Ollama is absent) |
| Conversation summary | `ministral-3b-latest` (API) |
| Agent | `mistral-small-latest` (API) |
| Guideline embeddings | `mistral-embed` (API) |

## Run it
Requirements: Docker with Docker Compose, a Mistral API key. Ollama is optional.

1. Create your `.env` from the template and fill in your key and a database password:
   ```bash
   cp .env.example .env
   ```
2. Start everything:
   ```bash
   docker compose up --build
   ```
   At start, the container downloads the 10 public guidelines (HAS, INRS), creates the database schema, loads 4 fictional patients, then starts the API. Both steps skip what is already there.
3. Open the web app at http://localhost:8000/app/ (API docs: http://localhost:8000/docs).

**Optional: local guardrail with Ollama.** Install Ollama, run `ollama pull ministral-3:3b`, and set `GUARD_MODEL=ollama:ministral-3:3b` in `.env`. The container reaches Ollama on the host through `host.docker.internal`. If Ollama is set but not running, questions are refused with a 503 (the guardrail fails closed).

**Reset the database** (fictional data reloaded at the next start): `docker compose down -v`. The seeded history is dated relative to the day of the seed.

**Local development** (API outside the container):
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d db
python src/download_protocols.py
python src/seed.py
python -m uvicorn api:app --reload --app-dir src
```

## Evaluation
Benchmarks are in `data/eval/` (dev and test splits; the test split is run once per final version), saved runs in `data/eval/runs/`, and the experiment journal (hypotheses written before each run, results, decisions, commits) in `docs/notes_report.md`.

| What | Result |
|---|---|
| Extraction, test (22 dictations, 65 expected entries), ministral-8b + code checks | 2 invented entries, 11 omitted, field accuracy 92.9 % |
| Guideline retrieval, test, hybrid | hit@4 1.00, MRR 0.90 |
| Guardrail, test (22 requests incl. grey cases) | 22/22 |
| Conversation memory with compaction (4 dialogues × 12 turns) | 12/12 probes recalled |
| Faithfulness judge vs. human grades (22 answers) | best kappa 0.57: human reading still needed |

Reproduce (examples):
```bash
python src/evaluate_extraction.py predict v3.2-8b dev    # then: check v3.2-8b dev, score v3.2-8b+checks dev
python src/evaluate_rag.py
python src/evaluate_guardrails.py dev judge
python src/evaluate_memory.py compact
python src/evaluate_context.py all
python src/footprint_report.py
python src/pareto.py                                     # needs requirements-measure.txt
```
Unit tests: `python tests/test_checks.py` (same for the other files in `tests/`).

## Environmental impact
- One request: about 0.01 Wh for a dictation, 0.035 Wh for a simple question, 0.056 Wh for a question with a tool (EcoLogits for API calls, CodeCarbon for the local guardrail).
- Projection for a 25-bed unit (assumed 3 dictations and 2 questions per patient per day): about 1.1 kWh and 97 to 102 gCO2e per year (API in Sweden or in France, where Mistral's datacenters are), about 1 km by car.
- Measured reduction: switching extraction from mistral-small to ministral-8b cut the unit's yearly energy by 40 %, within the quality margins fixed before the run.
- Limits: EcoLogits ignores input tokens (about 3,700 per agent call), usage volumes are assumptions, training and devices are not counted. Details and rebound effect in `docs/notes_report.md`.

## Repository
- `src/`: the application (`api.py`, `extraction.py`, `guardrails.py`, `memory.py`, `agent.py`, `rag.py`, `storage.py`...), the MCP drug server, measurement and evaluation scripts; `src/static/`: the web front.
- `migrations/`: SQL schema. `data/eval/`: benchmarks and runs. `data/drugs/`: drug table built from SAM. `logs/`: call log and CodeCarbon measurements. `docs/`: experiment journal and figures.

## Known limits
- Test dictations were drafted with an LLM and annotated by hand; no real dictations from caregivers yet.
- The guardrail reads the last question only, not the whole conversation, and does not cover dictations; no adversarial red-teaming.
- The patient file is sent to the Mistral API at each question (fictional data here); only the guardrail can run on the machine.
- No authentication or access rights per role and ward yet.