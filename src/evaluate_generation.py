import asyncio
import json
from pathlib import Path
from agent import PROMPT_VERSION, answer
from evaluate_rag import load_items

RUNS_DIR = Path(__file__).parent.parent / "data" / "eval" / "runs"
PATIENT_ID = "P4"
REPEATS = 2

def score(item: dict, r: dict) -> dict:
    expected = set(item["pages"])
    row = {"id": item["id"], "split": item["split"], "question": item["question"],
           "answerable": bool(expected), "answer": r["answer"], "found": r["found"],
           "citations": r["citations"], "invalid_citations": r["invalid_citations"],
           "searched": r["searched_guidelines"], "excerpts": r["excerpts"]}
    if expected:
        row["retrieval_hit"] = bool(expected & set(r["excerpts"]))
        row["cited_expected"] = bool(expected & set(r["sources"]))
        text = r["answer"].lower()
        row["keyword_hit"] = any(k.lower() in text for k in item["keywords"])
    else:
        row["abstained"] = not r["found"] and not r["sources"]
    return row

def rate(rows: list[dict], key: str) -> str:
    return f"{sum(r[key] for r in rows)}/{len(rows)}"

async def main() -> None:
    items = load_items()
    rows = []
    for run in range(1, REPEATS + 1):
        for item in items:
            row = {**score(item, await answer(PATIENT_ID, item["question"])), "run": run}
            rows.append(row)
            flags = {k: row[k] for k in ("retrieval_hit", "cited_expected", "keyword_hit", "abstained") if k in row}
            print(f"run {run} {item['id']:7} {flags} citations={row['citations']}")
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    hits_by_id: dict[str, set] = {}
    for r in answerable:
        hits_by_id.setdefault(r["id"], set()).add(r["retrieval_hit"])
    summary = {"answers": len(rows),
               "retrieval_hit": rate(answerable, "retrieval_hit"),
               "cited_expected": rate(answerable, "cited_expected"),
               "keyword_hits": rate(answerable, "keyword_hit"),
               "abstained": rate(unanswerable, "abstained"),
               "invalid_citations": sum(len(r["invalid_citations"]) for r in rows),
               "retrieval_differs_between_runs": sorted(i for i, v in hits_by_id.items() if len(v) > 1)}
    print(json.dumps(summary, indent=2))
    path = RUNS_DIR / f"generation_{PROMPT_VERSION}.json"
    path.write_text(json.dumps({"prompt_version": PROMPT_VERSION, "patient_id": PATIENT_ID, "summary": summary,
                                "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    asyncio.run(main())