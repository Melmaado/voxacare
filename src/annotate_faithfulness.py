import json
from pathlib import Path
from quality_judge import RUBRIC, RUBRIC_VERSION

EVAL = Path(__file__).parent.parent / "data" / "eval"
RUN = EVAL / "runs" / "generation_agent-v18.1.json"

def key(row: dict) -> str:
    return f"{row['id']}#{row['run']}"

def main() -> None:
    rows = [r for r in json.loads(RUN.read_text(encoding="utf-8"))["rows"] if r["answerable"]]
    lines = [f"# Faithfulness sheet ({RUBRIC_VERSION})", "", "```", RUBRIC, "```", ""]
    for r in rows:
        lines += [f"## {key(r)} ({r['split']})", f"**Question:** {r['question']}", "",
                  f"**Answer:** {r['answer']}", "", "**Excerpts the agent saw:**"]
        for ref, texts in r["excerpts"].items():
            lines += [f"- `{ref}`: {' '.join(t.split())}" for t in texts]
        lines.append("")
    (EVAL / "faithfulness_sheet.md").write_text("\n".join(lines), encoding="utf-8")
    grades = EVAL / "faithfulness_human.json"
    if not grades.exists():
        grades.write_text(json.dumps({key(r): None for r in rows}, indent = 2), encoding="utf-8")
    print(f"{len(rows)} answers -> faithfulness_sheet.md; grades to fill in faithfulness_human.json")

if __name__ == "__main__":
    main()