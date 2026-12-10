import json
import sys
from annotate_faithfulness import EVAL, RUN, key
from quality_judge import JUDGE_PROMPT_VERSION, RUBRIC_VERSION, grade_answer, make_judge

JUDGES = ("mistral-large-latest", "mistral-small-latest", "ollama:ministral-3:14b", "ollama:ministral-3:8b", "ollama:ministral-3:3b")
LABELS = (0, 1, 2)

def cohen_kappa(a: list[int], b: list[int]) -> float:
    "Agreement corrected for chance: (observed - expected) / (1 - expected)."
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b))/n
    expected = sum((a.count(l) / n) * (b.count(l) / n) for l in LABELS)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)

def main(split: str, names: list[str], posthoc: bool = False) -> None:
    if split == "test" and len(names) != 1 and not posthoc:
        raise SystemExit("The test split is run once, with the chosen judge only (use --posthoc for analysis runs).")
    human = json.loads((EVAL / "faithfulness_human.json").read_text(encoding="utf-8"))
    rows = [r for r in json.loads(RUN.read_text(encoding="utf-8"))["rows"]
            if r["answerable"] and r["split"] == split]
    for name in names:
        judge = make_judge(name)
        graded = []
        for r in rows:
            g = grade_answer(judge, r)
            graded.append({"key": key(r), "human": human[key(r)], **g})
            print(f"{name:24} {key(r):9} human={human[key(r)]} judge={g['grade']} {g['error'] or ''}")
        ok = [g for g in graded if g["grade"] is not None]
        h, j = [g["human"] for g in ok], [g["grade"] for g in ok]
        summary = {"judge": name, "split": split, "n": len(graded), "errors": len(graded) - len(ok),
                   "kappa": round(cohen_kappa(h, j), 3) if ok else None,
                   "agreement": f"{sum(x == y for x, y in zip(h,j))}/{len(ok)}",
                   "mean_human": round(sum(h) / len(h), 2) if ok else None,
                   "mean_judge": round(sum(j) / len(j), 2) if ok else None,
                   "lenient": sum(g["grade"] > g["human"] for g in ok),
                   "harsher": sum(g["grade"] < g["human"] for g in ok),
                   "input_tokens": sum(g["input_tokens"] or 0 for g in ok),
                   "output_tokens": sum(g["output_tokens"] or 0 for g in ok),
                   "latency_s": round(sum(g["latency_s"] for g in graded), 1)} 
        print(json.dumps(summary, indent=2))
        tag = name.removeprefix("ollama:").replace(":", "-")
        path = EVAL / "runs" / f"faith_{split}_{JUDGE_PROMPT_VERSION}_{tag}.json"
        path.write_text(json.dumps({"rubric": RUBRIC_VERSION, "summary": summary, "rows": graded},
                                   ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    args = [a for a in sys.argv[2:] if a != "--posthoc"]
    main(sys.argv[1] if len(sys.argv) > 1 else "dev", args or list(JUDGES), posthoc="--posthoc" in sys.argv)