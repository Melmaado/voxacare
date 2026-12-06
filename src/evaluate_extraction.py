import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path
import tracker
from extraction import extract
import re
import unicodedata

EVAL_PATH = Path(__file__).parent.parent / "data" / "eval" / "extraction.json"
RUNS_DIR = Path(__file__).parent.parent / "data" / "eval" / "runs"

def plain(text: str) -> str:
    "Lowercase, no accents, single spaces: ' Diazépam ' -> 'diazepam'."
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(text.lower().split())

ROUTE_CODES = {"im": "IM", "iv": "IV", "sc": "SC", "po": "oral"}
ROUTE_KEYWORDS = [("IM", ("intramusc", "intra-musc")),
                  ("IV", ("intraveine", "intra-veine", "veineuse", "veineux")),
                  ("SC", ("sous-cut", "sous cut")),
                  ("oral", ("oral", "per os", "bouche"))]

def norm_route(value):
    if not value:
        return None
    text = plain(value)
    if text in ROUTE_CODES:
        return ROUTE_CODES[text]
    for code, keywords in ROUTE_KEYWORDS:
        if any(k in text for k in keywords):
            return code
    return text

UNITS = {"mg": "mg", "milligramme": "mg", "milligrammes": "mg",
         "g": "g", "gramme": "g", "grammes": "g",
         "ml": "ml", "millilitre": "ml", "millilitres": "ml"}

def norm_dose(value):
    if not value:
        return None
    match = re.fullmatch(r"([\d.,]+)\s*([a-z]+)", plain(value))
    if not match:
        return plain(value)
    number, unit = match.groups()
    return f"{number.replace(',','.')} {UNITS.get(unit, unit)}"

def norm_time(value):
    if not value:
        return None
    match = re.fullmatch(r"(\d{1,2})\s*[h:]\s*(\d{2})?", plain(value))
    if not match:
        return plain(value)
    hours, minutes = match.groups()
    return f"{int(hours):02d}:{minutes or '00'}"

NORMALIZERS = {"time": norm_time, "dose": norm_dose, "route": norm_route,
               "drug": lambda v: plain(v) if v else None}

def normalize(field: str, value):
    "Same writing for the annotation and the model output; type, domain, and status are compared as they are."
    return NORMALIZERS[field](value) if field in NORMALIZERS else value

def load_items(split: str) -> list[dict]:
    items = json.loads(EVAL_PATH.read_text(encoding="utf-8-sig"))
    return [item for item in items if item["split"] == split]

def log_rows() -> list[dict]:
    "Rows of the call log written by tracker.py (one row per LLM call)."
    if not tracker.LOG_FILE.exists():
        return []
    with tracker.LOG_FILE.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))

def predict(items: list[dict], label: str, split: str) -> Path:
    "Calls the system once per dictation and saves its output, tokens and footprint. No scoring here."
    results = []
    for item in items:
        before = len(log_rows())
        start = time.perf_counter()
        events = extract(item["dictation"])
        seconds = time.perf_counter() - start
        calls = log_rows()[before:]
        results.append({
            "id": item["id"],
            "predicted": [e.model_dump() for e in events],
            "seconds": round(seconds, 2),
            "llm_calls": len(calls),
            "models": sorted({c["model"] for c in calls}),
            "prompt_versions": sorted({c["prompt_version"] for c in calls}),
            "prompt_tokens": sum(int(c["prompt_tokens"]) for c in calls),
            "completion_tokens": sum(int(c["completion_tokens"]) for c in calls),
            "gwp_gCO2e": sum(float(c["gwp_gCO2e"]) for c in calls),
        })
        print(f"{item['id']}: {len(events)} entries, {seconds:.1f} s")
    RUNS_DIR.mkdir(exist_ok=True)
    path = RUNS_DIR / f"{label}_{split}.json"
    run = {"label": label, "split": split, "date": datetime.now().isoformat(timespec="seconds"), "items":results}
    path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


if __name__ == "__main__":
    command, label, split = sys.argv[1:4]
    if command == "predict":
        print("saved:", predict(load_items(split), label, split))