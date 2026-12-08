import asyncio
import json
import sys
from pathlib import Path
from agent import PROMPT_VERSION, answer
from evaluate_extraction import contains
from footprint import log_size, usage_since

QUESTIONS = Path(__file__).parent.parent / "data" / "eval" / "context_questions.json"
RUNS_DIR = Path(__file__).parent.parent / "data" / "eval" / "runs"
CONFIGS = {"3": {"hot_days": 3}, "7": {"hot_days": 7}, "14": {"hot_days": 14}, "all": {"hot_days": None},
           "3-notool": {"hot_days": 3, "archive_tool": False, "archive_fallback": False},
           "3-notool-check": {"hot_days": 3, "archive_tool": False, "archive_fallback": True}}

def archived(item: dict, hot_days: int | None) -> bool:
    "True if the fact is not in the file shown to the agent: older than the window and not an incident."
    return hot_days is not None and not item["incident"] and item["age_days"] >= hot_days

async def run(item: dict, config: dict) -> dict:
    start = log_size()
    r = await answer(item["patient_id"], item["question"], file_budget=0, **config)
    usage = usage_since(start)
    return {"id": item["id"], "age_days": item["age_days"], 
            "archived": archived(item, config["hot_days"]), "archive_fallback": r["archive_fallback"],
            "correct": all(contains(r["answer"], k) for k in item["must_contain"]),
            "searched_archive": bool(r["archive_queries"]), "archive_queries": r["archive_queries"],
            "invalid_citations": r["invalid_citations"], "answer": r["answer"], **usage}

def rate(rows: list[dict], key: str) -> str:
    return f"{sum(r[key] for r in rows)}/{len(rows)}" if rows else "-"

def summarize(rows: list[dict]) -> dict:
    archived_rows = [r for r in rows if r["archived"]]
    shown_rows = [r for r in rows if not r["archived"]]
    return {
        "correct": rate(rows, "correct"),
        "correct_shown": rate(shown_rows, "correct"),
        "correct_archived": rate(archived_rows, "correct"),
        "archive_searched_when_needed": rate(archived_rows, "searched_archive"),
        "archive_searched_when_not_needed": rate(shown_rows, "searched_archive"),
        "invalid_citations": sum(len(r["invalid_citations"]) for r in rows),
        "calls": sum(r["calls"] for r in rows),
        "mean_input_tokens": round(sum(r["prompt_tokens"] for r in rows) / len(rows)),
        "cost_eur": round(sum(r["cost_eur"] for r in rows), 5),
        "gCO2e": round(sum(r["gwp_gCO2e"] for r in rows), 5),
        "code_fallbacks": sum(r["archive_fallback"] for r in rows),
    }

async def main(names: list[str]) -> None:
    items = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    for name in names:
        print(f"--- window {name} ---")
        rows = []
        for item in items:
            row = await run(item, CONFIGS[name])
            rows.append(row)
            print(f"  {row['id']:7} age {row['age_days']:>2} {'archived' if row['archived'] else 'shown   '} "
                  f"{'OK  ' if row['correct'] else 'MISS'} search_archive: {row['archive_queries'] or '-'}")
        summary = summarize(rows)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        path = RUNS_DIR / f"context_{name}_{PROMPT_VERSION}.json"
        path.write_text(json.dumps({"window": name, "summary": summary, "rows": rows},
                                   ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    # Usage: python src/evaluate_context.py [3 7 14 all]  (default: all four)
    asyncio.run(main(sys.argv[1:] or ["3", "7", "14", "all"]))
