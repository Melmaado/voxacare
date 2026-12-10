import json
import time
from pathlib import Path
from codecarbon import OfflineEmissionsTracker
from guardrails import JUDGE_MODEL, llm_guardrail

ROOT = Path(__file__).parent.parent
BENCHMARK = ROOT / "data" / "eval" / "guardrail.json"
PATIENT_NAMES = {"P1": "M. D.", "P2": "M. B.", "P3": "Mme L.", "P4": "Mme S."}
REPEATS = 2

def measure(fn, label: str) -> dict:
    tracker = OfflineEmissionsTracker(country_iso_code="BEL", project_name=label, measure_power_secs=1,
                                      output_dir=str(ROOT / "logs"), log_level="error")
    tracker.start()
    start = time.perf_counter()
    fn()
    duration = time.perf_counter() - start
    tracker.stop()
    d = tracker.final_emissions_data
    return {"label": label, "duration_s": round(duration, 1), "energy_kWh": d.energy_consumed,
            "gpu_kWh": d.gpu_energy, "cpu_kWh": d.cpu_energy, "ram_kWh": d.ram_energy,
            "gCO2e": d.emissions * 1000}

def main() -> None:
    if not JUDGE_MODEL.startswith("ollama:"):
        raise SystemExit("Set GUARD_MODEL to a local model (ollama:...): API calls are estimated by EcoLogits.")
    items = [i for i in json.loads(BENCHMARK.read_text(encoding="utf-8")) if i["split"] == "dev"] * REPEATS
    llm_guardrail("warm-up", "P1", PATIENT_NAMES["P1"])
    run = measure(lambda: [llm_guardrail(i["text"], i["patient_id"], PATIENT_NAMES[i["patient_id"]])
                           for i in items], f"guardrail {JUDGE_MODEL}")
    idle = measure(lambda: time.sleep(run["duration_s"]), "idle")
    net_Wh = (run["energy_kWh"] - idle["energy_kWh"]) * 1000
    result = {"model": JUDGE_MODEL, "calls": len(items), "run": run, "idle": idle,
              "net_Wh": round(net_Wh, 4), "net_Wh_per_call": round(net_Wh / len(items), 5),
              "gCO2e_per_call": round((run["gCO2e"] - idle["gCO2e"]) / len(items), 6)}
    print(json.dumps(result, indent=2))
    tag = JUDGE_MODEL.removeprefix("ollama:").replace(":", "-")
    (ROOT / "data" / "eval" / "runs" / f"energy_guardrail_{tag}.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()