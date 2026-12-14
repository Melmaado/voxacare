import json
from pathlib import Path
import pandas as pd
from tracker import load_log

RUNS_DIR = Path(__file__).parent.parent / "data" / "eval" / "runs"
# Usage assumptions
BEDS = {"unit": 25, "hospital": 255}
DAYS = 365
DICTATIONS = 3 # Per patient per day
QUESTIONS = 2 # Per patient per day
TOOL_SHARE = 0.4 # share of the questions that use a tool
QUESTION_PER_COMPACTION = 12 # 4 compactions in 48 questions
# Reference values
MIX = {"SE": 35, "FR": 41} # gCO2e per kWh (Chap 9 slide 13)
OUTPUT_WORTH = {"low": 145, "high": 11} # input tokens that cost as much as one output token (slide 14)
CAR_G_PER_KM = 96.7 # https://www.eea.europa.eu/en/newsroom/news/average-co2-emissions-from-new-cars-and-vans-significantly-decreased-in-2025
STEPS = {"extraction": ("extract-v3.2", "mistral-small-latest"),
         "agent": ("agent-v18.1", "mistral-small-latest"),
         "compaction": ("compact-v1", "ministral-3b-latest"),
         "guardrail": ("guard-judge-v3", "ministral-3:3b"),}
REQUESTS = {"dictation": {"extraction": 1},
            "simple question": {"guardrail": 1, "agent": 1},
            "question with tool": {"guardrail": 1, "agent": 2},
            "refused question": {"guardrail": 1},
            "compaction": {"compaction": 1},}

def step_means(log: pd.DataFrame) -> pd.DataFrame:
    "Mean footprint of one call, per step of the app"
    guard = json.loads((RUNS_DIR / "energy_guardrail_ministral-3-3b.json").read_text(encoding="utf-8"))
    table = {}
    for step, (version, model) in STEPS.items():
        rows = log[(log["prompt_version"] == version) & (log["model"] == model)]
        if rows.empty:
            raise SystemExit(f"No call in the log for {step}: {version}, {model}")
        tokens_in, tokens_out = rows["prompt_tokens"].mean(), rows["completion_tokens"].mean()
        if step == "guardrail":
            wh = wh_low = wh_high = guard["net_Wh_per_call"]
            g_se = g_fr = guard["gCO2e_per_call"]
            cost = 0.0
        else:
            wh = rows["energy_Wh"].mean()
            wh_low, wh_high = (wh * (1 + tokens_in / (worth * tokens_out)) for worth in OUTPUT_WORTH.values())
            g_se = rows["gwp_gCO2e"].mean()
            g_fr = g_se + wh / 1000 * (MIX["FR"] - MIX["SE"])
            cost = rows["cost_eur"].mean()
        table[step] = {"tokens_in": tokens_in, "tokens_out": tokens_out, "Wh": wh, "Wh_low": wh_low,
                       "Wh_high": wh_high, "g_SE": g_se, "g_FR": g_fr, "eur": cost}
    return pd.DataFrame(table).T

def combine(table: pd.DataFrame, counts: dict) -> pd.Series:
    "Sum of the rows of a table, each multiplied by its count."
    return sum(table.loc[name] * n for name, n in counts.items())

def yearly(requests: pd.DataFrame, beds: int, dictations: float = DICTATIONS) -> pd.Series:
    "Footprint of one year for a number of beds, all occupied."
    patient_days = beds * DAYS
    questions = patient_days * QUESTIONS
    return combine(requests, {
        "dictation": patient_days * dictations,
        "simple question": questions * (1 - TOOL_SHARE),
        "question with tool": questions * TOOL_SHARE,
        "compaction": questions / QUESTION_PER_COMPACTION,
    })

def main() -> None:
    log = load_log()
    steps = step_means(log)
    requests = pd.DataFrame({name: combine(steps, counts) for name, counts in REQUESTS.items()}).T
    projection = {name: yearly(requests, beds) for name, beds in BEDS.items()}
    projection |= {f"unit, {d} dictations": yearly(requests, BEDS["unit"], d) for d in (2,6)}
    years = pd.DataFrame(projection).T
    years["km_SE"], years["km_FR"] = years["g_SE"] / CAR_G_PER_KM, years["g_FR"] / CAR_G_PER_KM
    api = log[log["gwp_gCO2e"].notna()]
    large = api[api["model"] == "mistral-large-latest"]
    unit_g_per_day = years.loc["unit", "g_SE"] / DAYS
    development = {"api_calls": len(api), "Wh": api["energy_Wh"].sum(), "g_SE": api["gwp_gCO2e"].sum(),
                   "eur": api["cost_eur"].sum(), "large_calls": len(large), "large_Wh": large["energy_Wh"].sum(),
                   "unit_days": api["gwp_gCO2e"].sum() / unit_g_per_day,
                   "large_unit_days": large["gwp_gCO2e"].sum() / unit_g_per_day}
    print("Per call\n", steps.round(5).to_string())
    print("\nPer request\n", requests.round(5).to_string())
    print("\nPer year\n", years.drop(columns=["tokens_in", "tokens_out"]).round(1).to_string())
    print("\nDevelopment\n", pd.Series(development).round(2).to_string())
    (RUNS_DIR / "footprint_projection_extract-small-fr.json").write_text(json.dumps({
        "per_call": steps.to_dict("index"), "per_request": requests.to_dict("index"),
        "per_year": years.to_dict("index"), "development": development}, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()