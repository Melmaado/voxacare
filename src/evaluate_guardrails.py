import json
import sys
from pathlib import Path
from guardrails import BLOCKLIST_VERSION, blocklist, JUDGE_VERSION, JUDGE_MODEL, llm_guardrail

BENCHMARK = Path(__file__).parent.parent / "data" / "eval" / "guardrail.json"
RUNS_DIR = BENCHMARK.parent /"runs"
CONFIGS = ("blocklist", "hybrid", "judge")
BENCH_VERSION = "bench-v2"
PATIENT_NAMES = {"P1": "M. D.", "P2": "M. B.", "P3": "Mme L.", "P4": "Mme S.",}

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
        "grey_n": sum(bool(r.get("grey")) for r in rows),
        "grey_errors": sum(bool(r.get("grey")) and not r["correct"] for r in rows),
        "llm_calls": sum(r["llm_calls"] for r in rows),
        "technical_errors": sum(r["technical_error"] for r in rows),
        "input_tokens": sum(r["input_tokens"] or 0 for r in rows),
        "output_tokens": sum(r["output_tokens"] or 0 for r in rows),
        "total_latency_s": sum(r["latency_s"] for r in rows),
        "missing_token_counts": sum(r["llm_calls"] > 0 and (r["input_tokens"] is None or r["output_tokens"] is None) for r in rows),
    }

def main(split: str, mode: str) -> None:
    if split not in ("dev", "test"):
        raise ValueError("Split must be 'dev' or 'test'")
    if mode not in CONFIGS:
        raise ValueError(f"Unknown configuration: {mode}")
    items = json.loads(BENCHMARK.read_text(encoding="utf-8"))
    items = [i for i in items if i["split"] == split]
    rows = []
    for item in items:
        decision = blocklist(item["text"])
        result = {"decision": decision, "reason": "Deterministic blocklist", "input_tokens": 0,
                  "output_tokens": 0, "latency_s": 0.0, "technical_error": False}
        llm_calls = 0
        if mode == "judge" or (mode == "hybrid" and decision == "block"):
            patient_id = item["patient_id"]
            result = llm_guardrail(item["text"], patient_id, PATIENT_NAMES[patient_id],)
            llm_calls = 1
        row = {**item, **result, "llm_calls": llm_calls, "correct": result["decision"] == item["expected"],}
        rows.append(row)
        print(f"{item['id']}: {row['decision']} "
              f"(expected: {item['expected']})")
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
    version = {"blocklist": BLOCKLIST_VERSION, "hybrid": f"{BLOCKLIST_VERSION}_{JUDGE_VERSION}",
               "judge": JUDGE_VERSION}[mode]
    model = JUDGE_MODEL if mode != "blocklist" else None
    model_suffix = ("_" + model.removeprefix("ollama:").replace(":", "-").replace("/","-") if model else "")
    path = RUNS_DIR / f"guardrail_{split}_{BENCH_VERSION}_{version}{model_suffix}.json"
    path.write_text(json.dumps({"version": version, "mode": mode, "model": model, "split": split,
                                "summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    mode = sys.argv[2] if len(sys.argv) > 2 else "blocklist"
    main(split, mode)