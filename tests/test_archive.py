import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from datetime import date
from agent import normalize_citation, split_entries
from schemas import Entry

TODAY = date(2026, 12, 7)

def test_citation_id():
    assert normalize_citation("[E5] 2026-12-03 22:00 | medication | done | nurse") == "E5"
    assert normalize_citation("- [I9] Replace risperidone (Dr. X, 2026-12-05)") == "I9"
    assert normalize_citation("[E138]") == "E138"
    assert normalize_citation("has_saed_2019:p1") == "has_saed_2019:p1"
    assert normalize_citation("SAM v2 full export, sam_full_xsd6_v12780") == "SAM v2 full export, sam_full_xsd6_v12780"

def entry(id: str, day: str | None, kind: str = "observation") -> Entry:
    return Entry(id=id, date=day, author="Nurse A", type=kind, content="x", source_dictation="D1")

def test_split():
    entries = [entry("E1", "2026-11-23"), entry("E2", "2026-11-24"),
               entry("E3", "2026-10-01", "incident"), entry("E4", None)]
    hot, archived = split_entries(entries, 14, TODAY)
    assert [e.id for e in hot] == ["E2", "E3", "E4"]
    assert [e.id for e in archived] == ["E1"]
    hot, archived = split_entries(entries, None, TODAY)
    assert len(hot) == 4 and archived == []

if __name__ == "__main__":
    test_split()
    test_citation_id()
    print("archive tests: all checks passed")