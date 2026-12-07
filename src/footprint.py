import sys
import tracker

COLUMNS = ["prompt_tokens", "completion_tokens", "latency_s", "cost_eur", "energy_Wh", "gwp_gCO2e", "water_mL"]

def summary(since: str | None = None):
    "Per step and prompt version: number of calls, then mean tokens, latency, cost and footprint per call."
    log = tracker.load_log()
    if since:
        log = log[log["timestamp"] >= since]
    groups = log.groupby(["tag", "prompt_version"])
    table = groups[COLUMNS].mean().round(5)
    table.insert(0, "calls", groups.size())
    return table

def log_size() -> int:
    "Number of calls logged so far: take it before a request, then pass it to usage_since."
    return len(tracker.load_log()) if tracker.LOG_FILE.exists() else 0

def usage_since(start: int) -> dict:
    "Totals of the calls logged after position start: what one request (one or more calls) used."
    rows = tracker.load_log().iloc[start:]
    return {"calls": len(rows), **{c: round(float(rows[c].sum()),6 ) for c in COLUMNS if c!= "latency_s"}}

if __name__ == "__main__":
    # Usage: python src/footprint.py [since, e.g. 2026-12-07]
    print(summary(sys.argv[1] if len(sys.argv) > 1 else None).to_string())