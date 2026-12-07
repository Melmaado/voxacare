import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
import extraction
from extraction import Extraction, ExtractedEvent

def fake_run(answers):
    "Replaces the LLM call: returns the given results in order and records the inputs it received."
    calls = []
    def run(chain, inputs, prompt_version=None):
        calls.append(inputs)
        return answers[len(calls) - 1]
    return run, calls

ok = {"parsed": Extraction(events=[ExtractedEvent(content="x", type="observation", domain="sleep", status="done")]),
      "parsing_error": None}
bad = {"parsed": None, "parsing_error": ValueError("type: input_value='not_done' is not allowed")}

# invalid, then valid: two calls, and the error is sent back on the second
extraction.run, calls = fake_run([bad, ok])
events = extraction.extract("Il a bien dormi cette nuit", prompt_version="extract-v3.2")
assert len(events) == 1 and len(calls) == 2
assert calls[0]["feedback"] == ""
assert "not_done" in calls[1]["feedback"]

# invalid twice: no third call, the error is raised
extraction.run, calls = fake_run([bad, bad])
try:
    extraction.extract("Il a bien dormi cette nuit", prompt_version="extract-v3.2")
    raise AssertionError("extract should have raised")
except ValueError:
    assert len(calls) == 2

print("retry tests passed")