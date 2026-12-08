import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
import asyncio
import memory

class FakeModel:
    "Stands for the summary model: records the prompt, returns a fixed summary."
    def __init__(self, reply: str = "  résumé  "):
        self.prompts, self.reply = [], reply
    async def ainvoke(self, messages, config=None):
        self.prompts.append(messages[-1].content)
        return type("Reply", (), {"content": self.reply})()

def exchanges(n: int, size: int = 10) -> list[dict]:
    return [{"question": f"q{i}", "answer": "x" * size} for i in range(n)]

def test_needs_compaction():
    assert not memory.needs_compaction(exchanges(3, 5000))   # 3 or fewer: nothing to fold
    assert not memory.needs_compaction(exchanges(5, 10))     # short history
    assert memory.needs_compaction(exchanges(5, 1200))       # ~1500 estimated tokens > 1200
    assert memory.needs_compaction(exchanges(10, 10))        # too many exchanges, even short

def test_compact():
    fake = FakeModel()
    memory.summarizer = fake
    summary, folded = asyncio.run(memory.compact("ancien résumé", exchanges(6)))
    assert folded == 3 and summary == "résumé"
    prompt = fake.prompts[0]
    assert "ancien résumé" in prompt and "q2" in prompt and "q3" not in prompt

def test_invented_id_rejected():
    memory.summarizer = FakeModel("1. q0 – chute le 15/05/2023 [E99, T1]")
    summary, folded = asyncio.run(memory.compact(None, exchanges(5)))
    assert folded == 2 and "[E99]" not in summary
    assert "q0" in summary and "q1" in summary            # fallback: the folded questions, no LLM

def test_known_id_kept():
    history = [{"question": "Le soir ?", "answer": "Rispéridone [T8]."}] + exchanges(3)
    memory.summarizer = FakeModel("1. Le soir – Rispéridone [T8].")
    summary, _ = asyncio.run(memory.compact(None, history))
    assert summary == "1. Le soir – Rispéridone [T8]."

if __name__ == "__main__":
    test_needs_compaction()
    test_compact()
    test_invented_id_rejected()
    test_known_id_kept()
    print("memory tests: all checks passed")