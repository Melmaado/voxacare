import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import tracker
from extraction import extract

EVAL_PATH = Path(__file__).parent.parent / "data" / "eval" / "extraction.json"
RUNS_DIR = Path(__file__).parent.parent / "data" / "eval" / "runs"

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