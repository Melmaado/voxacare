from typing import Optional
from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from agent import answer, qa_history
from extraction import ExtractedEvent, extract, save_entries, check_events
from schemas import Entry, PatientFile, Profession
from storage import list_patient_ids, load_patient, load_dictation
from pathlib import Path
from fastapi.staticfiles import StaticFiles
import logging
import httpx
from pydantic import ValidationError, Field
from langchain_core.exceptions import OutputParserException
from migrate import migrate
from memory import MAX_EXCHANGES, MAX_SUMMARY_CHARS, compact, needs_compaction
from guardrails import llm_guardrail
from starlette.concurrency import run_in_threadpool
from transcription import transcribe

migrate()
app = FastAPI(title="Voxacare API")
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voxacare")

class DictationIn(BaseModel):
    dictation:str

class EntriesIn(BaseModel):
    dictation: str
    events: list[ExtractedEvent]
    author: str
    profession: Profession
    dictation_date: Optional[str] = None

class Exchange(BaseModel):
    question: str = Field(max_length=1000)
    answer: str = Field(max_length=2000)

class QuestionIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    history: list[Exchange] = Field(default_factory=list, max_length=MAX_EXCHANGES)
    summary: str | None = Field(None, max_length=MAX_SUMMARY_CHARS)

def get_patient_or_404(patient_id) ->  PatientFile:
    try:
        return load_patient(patient_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown patient: {patient_id}")

LLM_ERRORS = (httpx.HTTPStatusError, httpx.RequestError, ValidationError, OutputParserException)

def llm_http_error(err: Exception) -> HTTPException:
    "Turns an error from an LLM call into an HTTP error the front can show."
    if isinstance(err, httpx.HTTPStatusError):
        status = err.response.status_code
        logger.error("Mistral HTTP %s: %s", status, err.response.text[:300])
        if status == 429:
            return HTTPException(503, "Trop de demandes au service d'analyse. Réessayez dans un instant.")
        return HTTPException(502, "Le service d'analyse est indisponible. Réessayez plus tard.")
    if isinstance(err, httpx.RequestError):
        logger.error("Mistral unreachable %s", err)
        return HTTPException(504, "Le service d'analyse ne répond pas. Réessayez plus tard.")
    logger.error("Invalid LLM output: %s", err)
    return HTTPException(502, "La réponse du modèle était invalide. Réessayez.")

def call_llm(fn, *args):
    "Synchronous LLM step (extraction)."
    try:
        return fn(*args)
    except LLM_ERRORS as err:
        raise llm_http_error(err) from err
    
async def call_llm_async(fn, *args):
    "Asynchronous LLM step (agent): the errors happen while awaiting, so the await is inside the try."
    try:
        return await fn(*args)
    except LLM_ERRORS as err:
        raise llm_http_error(err) from err

@app.get("/")
def health() -> dict:
    return {"status": "ok", "docs": "/docs"}

@app.get("/patients")
def list_patients() -> list[dict]:
    patients = [load_patient(pid) for pid in list_patient_ids()]
    return [{"patient_id": p.patient_id, "pseudonym": p.pseudonym, "ward": p.ward, "room": p.room}
            for p in patients]

@app.get("/patients/{patient_id}")
def get_patient(patient_id: str) -> PatientFile:
    return get_patient_or_404(patient_id)

@app.get("/patients/{patient_id}/dictations/{dictation_id}")
def get_dictation(patient_id: str, dictation_id: str) -> dict:
    get_patient_or_404(patient_id)
    try:
        return load_dictation(patient_id, int(dictation_id.removeprefix("D")))
    except (KeyError, ValueError):
        raise HTTPException(404, f"Unknown dictation: {dictation_id}")

@app.post("/patients/{patient_id}/extract")
def extract_dictation(patient_id: str, body: DictationIn) -> list[ExtractedEvent]:
    get_patient_or_404(patient_id)
    events = call_llm(extract, body.dictation)
    return check_events(events, body.dictation)

@app.post("/transcribe")
def transcribe_audio(audio: UploadFile = File(...)) -> dict:
    result = transcribe(audio.file)
    logger.info("transcription: %.1f s of audio in %.1f s (%s)",
                result["audio_s"], result["latency_s"], result["model"])
    return result

@app.post("/patients/{patient_id}/entries")
def add_entries(patient_id: str, body: EntriesIn) -> list[Entry]:
    get_patient_or_404(patient_id)
    return save_entries(patient_id, body.dictation, body.events, body.author, body.profession, body.dictation_date)

@app.post("/patients/{patient_id}/ask")
async def ask_question(patient_id: str, body: QuestionIn) -> dict:
    patient = get_patient_or_404(patient_id)
    guard = await run_in_threadpool(llm_guardrail, body.question, patient.patient_id, patient.pseudonym,)
    if guard["technical_error"]:
        logger.warning("Safety guardrail unavailable")
        raise HTTPException(status_code=503, detail="Le service de vérification est indisponible. Réessayez plus tard.")
    if guard["decision"] == "block":
        logger.info("Request blocked by safety guardrail")
        raise HTTPException(status_code=403, detail="Cette demande dépasse le périmètre autorisé de Voxacare.")
    exchanges = [e.model_dump() for e in body.history]
    summary, folded = body.summary, 0
    if needs_compaction(exchanges):
        summary, folded = await call_llm_async(compact, summary, exchanges)
        exchanges = exchanges[folded:]
    result = await call_llm_async(answer, patient_id, body.question, qa_history(exchanges), summary)
    result.pop("messages", None)
    result.pop("excerpts", None)
    return {**result, "summary": summary, "compacted": folded}

ROOT = Path(__file__).parent.parent
app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")
app.mount("/app", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")