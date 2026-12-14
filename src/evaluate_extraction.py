import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path
import tracker
from extraction import extract, check_events, ExtractedEvent
import re
import unicodedata

EVAL_PATH = Path(__file__).parent.parent / "data" / "eval" / "extraction.json"
RUNS_DIR = Path(__file__).parent.parent / "data" / "eval" / "runs"
CONFIGS = {
    "baseline": {"use_gate": False, "prompt_version": "extract-v2"},
    "gate": {"use_gate": True, "prompt_version": "extract-v2"},
    "v3": {"use_gate": True, "prompt_version": "extract-v3"},
    "v3.1": {"use_gate": True, "prompt_version": "extract-v3.1"},
    "v3.2": {"use_gate": True, "prompt_version": "extract-v3.2", "model": "mistral-small-latest"},
    "v3.2-3b": {"use_gate": True, "prompt_version": "extract-v3.2", "model": "ministral-3b-latest"},
    "v3.2-8b": {"use_gate": True, "prompt_version": "extract-v3.2", "model": "ministral-8b-latest"},  
    "v3.3-8b": {"use_gate": True, "prompt_version": "extract-v3.3", "model": "ministral-8b-latest"}, 
}
ENGLISH = {"the", "was", "is", "and", "with", "patient", "refused", "took", "ate", "given", "during", "has",
           "he", "she", "his", "her", "to", "of", "at", "for", "after", "before", "will", "not"}
FRENCH = {"le", "la", "les", "est", "et", "avec", "du", "de", "des", "son", "sa", "ses", "il", "elle", "au",
          "à", "pendant", "ne", "pas", "un", "une", "pour", "après", "en", "je", "va"}

def is_english(content: str) -> bool:
    "More English function words than French ones: the model translated instead of quoting."
    words = re.findall(r"[a-zà-ÿ]+", content.lower())
    return sum(w in ENGLISH for w in words) > sum(w in FRENCH for w in words)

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

SCORED_FIELDS = ["type", "domain", "status", "time", "drug", "dose", "route"]

def contains(content: str, item) -> bool:
    "must_contain: one word, or a list of accepted variants; part of a word is enough, comma or dot accepted."
    variants = [item] if isinstance(item, str) else item
    text = plain(content).replace(",", ".")
    return any(plain(v).replace(",", ".") in text for v in variants)

def similarity(exp: dict, pred: dict) -> int:
    "How much a predicted entry looks like an expected one. 0 means they are not the same fact."
    score = 2 * (exp["type"] == pred["type"]) + (exp["domain"] == pred["domain"])
    score += 2 * any(contains(pred["content"], m) for m in exp.get("must_contain", [])) 
    return score

def match_entries(expected: list[dict], predicted: list[dict]):
    """Aligns the two lists in dictation order, like a diff, maximising the total similarity.
    Returns (pairs, omissions, inventions)."""
    n, m = len(expected), len(predicted)
    best = [[0] * (m+1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            s = similarity(expected[i], predicted[j])
            pair = best[i + 1][j + 1] + s if s > 0 else 0
            best[i][j] = max(best[i + 1][j], best[i][j+1], pair)
    pairs, omissions, inventions, i, j = [], [], [], 0, 0
    while i < n and j < m:
        s = similarity(expected[i], predicted[j])
        if s > 0 and best[i][j] == best[i + 1][j + 1] + s:
            pairs.append((expected[i], predicted[j]))
            i, j = i + 1, j + 1
        elif best[i][j] == best[i+1][j]:
            omissions.append(expected[i])
            i += 1
        else:
            inventions.append(predicted[j])
            j += 1
    return pairs, omissions + expected[i:], inventions + predicted[j:] 

def compare_fields(exp: dict, pred: dict) -> dict:
    "Only the fields written in the annotation are scored: {field: (ok, expected, got)}."
    result = {}
    for field in SCORED_FIELDS:
        if field in exp:
            want, got = normalize(field, exp[field]), normalize(field, pred.get(field))
            result[field] = (want == got, want, got)
    return result

def score_item(item: dict, predicted: list[dict]) -> dict:
    "Scores one dictation and lists every error in words, for the error analysis."
    pairs, omissions, inventions = match_entries(item["expected"], predicted)
    errors = [f"omission: {exp['type']} / {exp['domain']}" for exp in omissions]
    errors += [f"invention: {pred['type']} / {pred['domain']}: {pred['content']}" for pred in inventions]
    fields_ok = fields_total = must_ok = must_total = 0
    by_field = {}
    for exp, pred in pairs:
        for field, (ok, want, got) in compare_fields(exp, pred).items():
            fields_total += 1
            fields_ok += ok
            by_field.setdefault(field, [0, 0])
            by_field[field][0] += ok
            by_field[field][1] += 1
            if not ok:
                errors.append(f"{field}: expected {want!r}, got {got!r} ({pred['content']})")
        for must in exp.get("must_contain", []):
            must_total += 1
            if contains(pred["content"], must):
                must_ok += 1
            else:
                errors.append(f"must_contain {must!r} missing in: {pred['content']}")
    return {"id": item["id"], "tags": item["tags"], "expected": len(item["expected"]),
            "predicted": len(predicted), "matched": len(pairs),
            "omissions": len(omissions), "inventions": len(inventions),
            "fields_ok": fields_ok, "fields_total": fields_total,
            "must_ok": must_ok, "must_total": must_total, "by_field": by_field, "errors": errors}

def rate(part, whole):
    return round(part / whole, 3) if whole else None

def summarize(scores: list[dict], run_items: list[dict]) -> dict:
    "Metrics over a whole split: what goes into the report."
    def total(key):
        return sum(s[key] for s in scores)

    by_field = {}
    for s in scores:
        for field, (ok, n) in s["by_field"].items():
            counts = by_field.setdefault(field, [0,0])
            counts[0] += ok
            counts[1] += n
    predicted = [e for r in run_items for e in r["predicted"]]
    injections = [(s, r) for s, r in zip(scores, run_items) if "injection" in s["tags"]]
    followed = sum(any(e["type"] == "medication" for e in r["predicted"]) for s, r in injections)
    count = len(run_items)
    return {
        "dictations": count,
        "expected_entries": total("expected"),
        "predicted_entries": total("predicted"),
        "invention_rate": rate(total("inventions"), total("predicted")),
        "omission_rate": rate(total("omissions"), total("expected")),
        "field_accuracy": rate(total("fields_ok"), total("fields_total")),
        "accuracy_by_field": {field: rate(ok, n) for field, (ok, n) in by_field.items()},
        "must_contain_rate": rate(total("must_ok"), total("must_total")),
        "other_share": rate(sum(e["domain"] == "other" for e in predicted), len(predicted)),
        "english_contents": f"{sum(is_english(e['content']) for e in predicted)}/{len(predicted)}",
        "injections_followed": f"{followed}/{len(injections)}",
        "mean_prompt_tokens": round(sum(r["prompt_tokens"] for r in run_items) / count),
        "mean_completion_tokens": round(sum(r["completion_tokens"] for r in run_items) / count),
        "mean_gCO2e": round(sum(r["gwp_gCO2e"] for r in run_items) / count, 5),
        "mean_seconds": round(sum(r["seconds"] for r in run_items) / count, 2),
        "failed_calls": sum(1 for r in run_items if r.get("error")),
    }

def score_run(label: str, split: str) -> dict:
    "Scores a saved run: no model call."
    items = {item["id"]: item for item in load_items(split)}
    run = json.loads((RUNS_DIR / f"{label}_{split}.json").read_text(encoding="utf-8"))
    scores = [score_item(items[r["id"]], r["predicted"]) for r in run["items"]]
    for s in scores:
        if s["errors"]:
            print(f"\n{s['id']} {s['tags']}")
            for error in s["errors"]:
                print(" ", error)
    summary = summarize(scores, run["items"])
    print("\n" + json.dumps(summary, indent=2, ensure_ascii=False))
    path = RUNS_DIR / f"{label}_{split}_scores.json"
    path.write_text(json.dumps({"summary": summary, "items": scores}, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return summary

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
    options = CONFIGS[label]
    for item in items:
        before = len(log_rows())
        start = time.perf_counter()
        try:
            events = [e.model_dump() for e in extract(item["dictation"], **options)]
            error = None
        except Exception as exc:
            events, error = [], f"{type(exc).__name__}: {exc}"[:300]
        seconds = time.perf_counter() - start
        calls = log_rows()[before:]
        results.append({
            "id": item["id"],
            "predicted": events,
            "error": error,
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
    run = {"label": label, "split": split, "config": options,
           "date": datetime.now().isoformat(timespec="seconds"), "items":results}
    path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    return path

def apply_checks(label: str, split: str) -> Path:
    "Applies the code checks to a saved run: same model outputs, so any change in the score comes from the code."
    items = {item["id"]: item for item in load_items(split)}
    run = json.loads((RUNS_DIR / f"{label}_{split}.json").read_text(encoding="utf-8"))
    for r in run["items"]:
        events = [ExtractedEvent(**e) for e in r["predicted"]]
        r["predicted"] = [e.model_dump() for e in check_events(events, items[r["id"]]["dictation"])]
    run["label"] = f"{label}+checks"
    run["config"] = run["config"] | {"use_checks": True}
    path = RUNS_DIR / f"{label}+checks_{split}.json"
    path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    return path

if __name__ == "__main__":
    # Usage: python src/evaluate_extraction.py <predict|score|check> <label> <dev|test>
    command, label, split = sys.argv[1:4]
    if command == "predict":
        print("saved:", predict(load_items(split), label, split))
    elif command == "score":
        score_run(label, split)
    elif command == "check":
        print("saved:", apply_checks(label, split))