import asyncio
import json
import sys
from pathlib import Path
from langchain_core.messages import AIMessage
from agent import answer, qa_history, PROMPT_VERSION
from evaluate_extraction import contains
from footprint import log_size, usage_since


DIALOGUES = Path(__file__).parent.parent / "data" / "eval" / "memory_dialogues.json"
RUNS_DIR = Path(__file__).parent.parent / "data" / "eval" / "runs"
STRATEGIES = ("none", "full", "qa")

def history_for(strategy: str, exchanges: list[dict], full_messages: list) -> list:
    "What the agent recieves before the new question: nothing (A), every message (B), or questions and answers (C)."
    if strategy == "none":
        return []
    if strategy == "full":
        return full_messages
    return qa_history(exchanges)

async def run_dialogue(dialogue: dict, strategy: str) -> dict:
    exchanges, full_messages, turns = [], [], []
    for number, turn in enumerate(dialogue["turns"], start=1):
        start = log_size()
        r = await answer(dialogue["patient_id"], turn["question"], history_for(strategy, exchanges, full_messages))
        usage = usage_since(start)
        exchanges.append({"question": turn["question"], "answer": r["answer"]})
        full_messages = [*r["messages"], AIMessage(r["answer"])]
        recalled = all(contains(r["answer"], k) for k in turn["must_contain"]) if turn["probe"] else None
        turns.append({"turn": number, "question": turn["question"], "probe": turn["probe"],
                     "recalled": recalled, "answer": r["answer"], **usage})
        mark = "" if recalled is None else ("OK" if recalled else "MISS")
        print(f"  {dialogue['id']} turn {number}: {usage['prompt_tokens']:>6.0f} input tokens {mark}")
    return {"id": dialogue["id"], "turns": turns}

def summarize(results: list[dict]) -> dict:
    turns = [t for d in results for t in d["turns"]]
    probes = [t for t in turns if t["probe"]]
    by_turn: dict[int, list] = {}
    for t in turns:
        by_turn.setdefault(t["turn"], []).append(t["prompt_tokens"])
    return {
        "probes_recalled": f"{sum(t['recalled'] for t in probes)}/{len(probes)}",
        "calls": sum(t["calls"] for t in turns),
        "input_tokens": round(sum(t["prompt_tokens"] for t in turns)),
        "output_tokens": round(sum(t["completion_tokens"] for t in turns)),
        "cost_eur": round(sum(t["cost_eur"] for t in turns), 5),
        "gCO2e": round(sum(t["gwp_gCO2e"] for t in turns), 5),
        "mean_input_tokens_by_turn": {n: round(sum(v)/len(v)) for n, v in sorted(by_turn.items())},
    }

async def main(strategies) -> None:
    dialogues = json.loads(DIALOGUES.read_text(encoding="utf-8"))
    for strategy in strategies:
        print(f"--- {strategy} ---")
        results = [await run_dialogue(d, strategy) for d in dialogues]
        summary = summarize(results)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        path = RUNS_DIR / f"memory_{strategy}_{PROMPT_VERSION}.json"
        path.write_text(json.dumps({"strategy": strategy, "summary": summary, "dialogues": results},
                                   ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    # Usage: python src/evaluate_memory.py [none full qa]  (default: all three)
    asyncio.run(main(sys.argv[1:] or STRATEGIES))