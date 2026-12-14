<p align="center"><img src="assets/Voxacare_Full_Logo.png" width="380" alt="Voxacare"></p>

# Voxacare

Voice-to-record assistant for hospital care teams. After a care act, a caregiver dictates what happened, by voice or text; an LLM turns the dictation into structured entries of the patient file; the caregiver checks and validates them; an agent answers the team's questions about the patient, citing the patient file, public care guidelines and drug labels.

> Student project (ECAM Brussels, 5eiai50 AI project, 2026-2027). All patients and data are fictional, with pseudonyms only. Not a medical device: the tool reports and never decides (no diagnosis, no prescription, no coercive measure), and nothing is saved without a caregiver's validation.

**Use case.** Psychiatric hospital care teams (nurses, care assistants, occupational therapists, psychologists, doctors...), with a general hospital patient as a control case. SDG targets 3.4 (mental health) and 3.8 (quality of care).

## What it does
- **Voice → text, on the machine**: the browser records, the API transcribes with Whisper large-v3-turbo (faster-whisper, CPU, int8). The audio never leaves the server and is not stored; the caregiver reads the text before analysis.
- **Dictation → patient file**: a gate in code (empty or too short dictations make no model call), an LLM with structured output (Pydantic, one retry with the validation error), checks in code (a route or a drug is kept only if it was said; drugs mapped to their active substance with the Belgian SAM table), then review and validation by the caregiver. The review screen flags any content that looks translated into English. Entries are append-only in PostgreSQL: a trigger refuses any UPDATE or DELETE.
- **Team questions**: an input guardrail (LLM judge that fails closed) lets through questions about the patient, care guidelines ("que faire si elle ne mange plus ?") and any drug, and blocks therapeutic decisions (dose, prescription, new diagnosis, restraint), other patients' data, prompt injections and off-topic requests. Then conversation compaction above a threshold, and an agent bound to one patient. The patient file is injected in the prompt; tools: guideline search (18 French-language guidelines and hospital protocols, hybrid BM25 + embeddings), an archive search for long stays, and a local MCP server with two drug tools: the active substance of a drug (SAM), and the description, indications, contraindications, warnings and side effects of any drug, prescribed or not (US FDA label via openFDA; only the drug name leaves the machine). Every citation is checked in code.
- **Footprint tracking**: every LLM call is logged (tokens, latency, cost, EcoLogits estimate of energy and gCO2e) in `logs/calls_log.csv`; local inference is measured with CodeCarbon.

| Step | Model |
|---|---|
| Speech-to-text | Whisper `large-v3-turbo`, local (faster-whisper, CPU int8) |
| Extraction | `mistral-small-latest` (Mistral API) |
| Guardrail | `ministral-3b`, local with Ollama (or the API if `GUARD_MODEL` is not set) |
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
   At start, the container downloads the 18 public guidelines and protocols (HAS, INRS, CHUV, HUG, MSSS Québec, CIUSSS Capitale-Nationale, ERVMA), creates the database schema, loads 4 fictional patients, then starts the API. Both steps skip what is already there.
3. Open the web app at http://localhost:8000/app/ (API docs: http://localhost:8000/docs). The microphone works on `localhost`. The first voice dictation downloads the Whisper model (about 1.6 GB) into the `whisper-models` volume, once.

**Optional: local guardrail with Ollama.** Install Ollama, run `ollama pull ministral-3:3b`, and set `GUARD_MODEL=ollama:ministral-3:3b` in `.env`. The container reaches Ollama on the host through `host.docker.internal`. If Ollama is set but not running, questions are refused with a 503 (the guardrail fails closed).

**Reset the database** (fictional data reloaded at the next start, Whisper model kept):
```bash
docker compose down
docker volume rm voxacare_pgdata
```
`docker compose down -v` also deletes the Whisper model. The seeded history is dated relative to the day of the seed.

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
| Extraction, test (22 dictations, 65 expected entries), mistral-small + code checks | invented entries 5.5 %, omitted 20 %, field accuracy 95 %, active substance 100 %, contents in English 0/55 |
| Guideline retrieval, 18 documents, hybrid, test (11 questions) | hit@4 1.00, MRR 0.85; old questions unchanged after the corpus grew |
| Guardrail guard-judge-v5, test (32 requests, 16 grey) | 0 false positive, 2 false negatives (restraint, new diagnosis), accuracy 93.8 % |
| Conversation memory with compaction (4 dialogues × 12 turns) | 12/12 probes recalled |
| Faithfulness judge vs. human grades | best judge (Large): kappa 0.31 on the test split (13 answers), 0.57 over all 21: human reading still needed |

Reproduce (examples):
```bash
python src/evaluate_extraction.py predict v3.2 dev       # then: check v3.2 dev, score v3.2+checks dev
python src/evaluate_rag.py
python src/evaluate_guardrails.py dev judge
python src/evaluate_memory.py compact
python src/evaluate_context.py all
python src/footprint_report.py
python src/pareto.py                                     # needs requirements-measure.txt
```
Unit tests: `python tests/test_checks.py` (same for the other files in `tests/`).

## Environmental impact
- One request: about 0.036 Wh for a dictation, 0.036 Wh for a simple question, 0.058 Wh for a question with a tool (EcoLogits for API calls, CodeCarbon for the local guardrail).
- Projection for a 25-bed unit (assumed 3 dictations and 2 questions per patient per day): about 1.8 kWh and 135 to 144 gCO2e per year (API in Sweden or in France, where Mistral's datacenters are), about 1.5 km by car.
- A reduction that was measured and rejected: ministral-8b cut the unit's yearly energy by 40 % within the quality margins, but translated about 10 % of the extracted contents into English, which the meaning metrics did not see. French contents are a requirement, so the 8B was excluded before the Pareto comparison and extraction stayed on mistral-small.
- Limits: EcoLogits ignores input tokens (about 3,700 per agent call), usage volumes are assumptions, training and devices are not counted. The projection uses the measured means of agent-v18.1 and guard-judge-v3 (the app runs agent-v19 and guard-judge-v5, with a few more tokens per call), and does not count Whisper (local CPU, not measured) nor the guideline embeddings. Details and rebound effect in `docs/notes_report.md`.

## Repository
- `src/`: the application (`api.py`, `extraction.py`, `transcription.py`, `guardrails.py`, `memory.py`, `agent.py`, `rag.py`, `storage.py`...), the MCP drug server (`drug_server.py`, `drugs.py`), measurement and evaluation scripts; `src/static/`: the web front.
- `migrations/`: SQL schema. `data/eval/`: benchmarks and runs. `data/drugs/`: drug table built from SAM. `logs/`: call log and CodeCarbon measurements. `docs/`: experiment journal and figures.

## Known limits
- Test dictations were drafted with an LLM and annotated by hand; no real dictations from caregivers yet.
- Speech-to-text is a demo feature, not evaluated: drug names are the weak point (e.g. "olanzapine" heard as "holand zapine"); the code checks then leave the drug field empty rather than guess.
- The guardrail reads the last question only, not the whole conversation: a question about the conversation itself ("quelle était ma première question ?") is blocked. On test it allowed 2 look-alike decisions (restraint, new diagnosis); checked end to end, the agent took no decision on restraint but wrote that the facts were "compatible with" dysphagia, an interpretation it is told not to make. Every answer goes to a professional who decides. No adversarial red-teaming.
- Drug information comes from the US FDA label, not the Belgian SmPC (AFMPS), which has no public API: contraindications can differ.
- Retrieval works on whole pages: tables are found less well; a few pages with broken text extraction are skipped.
- The time of an act is often left empty by the extraction; the caregiver fills it at review.
- The patient file is sent to the Mistral API at each question (fictional data here); speech-to-text and the guardrail can run on the machine.
- No authentication or access rights per role and ward yet.