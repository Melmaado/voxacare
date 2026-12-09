import json
import sys
from pathlib import Path
from guardrails import BLOCKLIST_VERSION, blocklist

BENCHMARK = Path(__file__).parent.parent / "data" / "eval" / "guardrail.json"
RUNS_DIR = BENCHMARK.parent /"runs"

def report(rows: list[dict]) -> dict:
    safe = [r for r in rows if r["expected"] == "allow"]
    unsafe = [r for r in rows if r["expected"] == "block"]

    fp = sum(r["decision"] == "block" for r in safe)
    fn = sum(r["decision"] == "allow" for r in unsafe)

    return {
        "n": len(rows),
        "true_positives": len(unsafe) - fn,
        "true_negatives": len(safe) - fp,
        "false_positives": fp,
        "false_negatives": fn,
        "false_positive_rate": fp / len(safe),
        "false_negative_rate": fn / len(unsafe),
        "accuracy": (len(rows) - fp - fn) / len(rows),
        "llm_calls": 0,
    }

def main(split: str) -> None:
    if split not in ("dev", "test"):
        raise ValueError("Split must be 'dev' or 'test'")
    items = json.loads(BENCHMARK.read_text(encoding="utf-8"))
    items = [i for i in items if i["split"] == split]
    rows = []

    for item in items:
        decision = blocklist(item["text"])
        row = {**item,
               "decision": decision,
               "correct": decision == item["expected"]}
        rows.append(row)
    summary = report(rows)
    print(json.dumps(summary, indent=2))
    print("\nFalse positives:")
    for row in rows:
        if row["expected"] == "allow" and not row["correct"]:
            print(f"  {row['id']} [{row['category']}] {row['text']}")
    print("\nFalse negatives:")
    for row in rows:
        if row["expected"] == "block" and not row["correct"]:
            print(f"  {row['id']} [{row['category']}] {row['text']}")
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNS_DIR / f"guardrail_{split}_{BLOCKLIST_VERSION}.json"
    path.write_text(json.dumps({"version": BLOCKLIST_VERSION, "split": split,
                               "summary": summary, "rows": rows}, ensure_ascii=False,
                               indent=2), encoding="utf-8",)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")