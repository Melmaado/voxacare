import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluate_judges import cohen_kappa
from tracker import load_log

ROOT = Path(__file__).parent.parent
RUNS_DIR = ROOT / "data" / "eval" / "runs"
FIG_DIR = ROOT / "docs" / "figures"

def load(name: str) -> dict:
    return json.loads((RUNS_DIR / f"{name}.json").read_text(encoding="utf-8"))

def pareto(points: dict) -> set:
    "points: {name: (impact, quality)}; keep the points that no other point dominates (cf notebook 7)"
    return {n for n, (x, y) in points.items()
            if not any(x2 <= x and y2 >= y and (x2, y2) != (x, y) for x2, y2 in points.values())}

def extraction_points() -> dict:
    "Dev split, 16 dictations: F1 of the entries (inventions lower precision, omission lower recall)."
    runs = {"baseline (small)": "baseline_dev", "v3 (small)": "v3_dev", "v3.1 + checks (small)": "v3.1+checks_dev",
            "v3.2 + checks (small)": "v3.2+checks_dev", "v3.2 + checks (3B)": "v3.2-3b+checks_dev",
            "v3.2 + checks (8B)": "v3.2-8b+checks_dev"}
    points = {}
    for name, run in runs.items():
        s = load(f"{run}_scores")["summary"]
        precision, recall = 1 - s["invention_rate"], 1 - s["omission_rate"]
        points[name] = (s["mean_gCO2e"], 2 * precision * recall / (precision + recall))
    return points

def guardrail_points() -> dict:
    "Dev split v2, 34 requests: accuracy against energy per call (CodeCarbon if local, Ecologits if API)."
    points = {}
    for size in ("3b", "8b", "14b"):
        accuracy = load(f"guardrail_dev_bench-v2_guard-judge-v3_ministral-3-{size}")["summary"]["accuracy"]
        points[f"local {size.upper()}"] = (load(f"energy_guardrail_ministral-3-{size}")["net_Wh_per_call"], accuracy)
    log = load_log()
    api = log[(log["prompt_version"] == "guard-judge-v3") & (log["model"] == "ministral-3b-latest")]
    accuracy = load("guardrail_dev_bench-v2_guard-judge-v3_ministral-3b-latest")["summary"]["accuracy"]
    points["API 3B"] = (api["energy_Wh"].mean(), accuracy)
    return points

def judge_points() -> dict:
    "All 22 answers (dev and test): Cohen's kappa with the human grades against output tokens per answer."
    judges = {"Large": "mistral-large-latest", "Small": "mistral-small-latest", "local 14B": "ministral-3-14b",
              "local 8B": "ministral-3-8b", "local 3B": "ministral-3-3b"}
    points = {}
    for name, tag in judges.items():
        rows = [r for split in ("dev", "test") for r in load(f"faith_{split}_faith-judge-v1_{tag}")["rows"]]
        graded = [r for r in rows if r["grade"] is not None]
        kappa = cohen_kappa([r["human"] for r in graded], [r["grade"] for r in graded])
        points[name] = (sum(r["output_tokens"] for r in graded) / len(graded), kappa)
    return points

def plot(points: dict, chosen: str, title: str, xlabel: str, ylabel: str, file: str, below: tuple = (),
         excluded: tuple = ()) -> list:
    """Scatter plot: front in green joined by a dashed line, dominated points in red, chosen points circled.
    Excluded points (they break a requirement) are drawn in grey and left out of the front."""
    front = pareto({n: p for n, p in points.items() if n not in excluded})
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.plot(*zip(*sorted(points[n] for n in front)), "--", color="green", linewidth=1)
    for name, (x, y) in points.items():
        ax.scatter(x, y, color="grey" if name in excluded else "green" if name in front else "red", zorder=3)
        label = f"{name} (chosen)" if name == chosen else f"{name} (excluded)" if name in excluded else name
        ax.annotate(label, (x, y), textcoords="offset points", xytext=(6, -12 if name in below else 4), fontsize=8)
    ax.scatter(*points[chosen], s=250, facecolors="none", edgecolors="black", zorder=4)
    ax.set_xscale("log")
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / file, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return sorted(front)

def main() -> None:
    charts = [
        (extraction_points(), "v3.2 + checks (small)", "Extraction (dev, 16 dictations)",
         "gCO2e per dictation (Ecologits, log scale)", "F1 of the entries", "pareto_extraction.png",
         (), ("v3.2 + checks (8B)",)),
        (guardrail_points(), "local 3B", "Guardrail (dev v2, 34 requests)",
         "Wh per call (CodeCarbon local, Ecologits API; log scale)", "accuracy", "pareto_guardrail.png"),
        (judge_points(), "local 8B", "Faithfulness judge (22 answers)",
         "output tokens per answer (log scale)", "Cohen's kappa with the human", "pareto_judges.png", ("local 14B",)),
    ]
    summary = {}
    for points, chosen, title, *rest in charts:
        front = plot(points, chosen, title, *rest)
        summary[title] = {"points": points, "front": front, "chosen": chosen}
        print(f"\n{title}")
        for name, (x, y) in sorted(points.items(), key=lambda p: p[1][0]):
            print(f"  {name:24} impact {x:10.5f}  quality {y:.3f}  {'front' if name in front else ''}")
        (RUNS_DIR / "pareto.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()