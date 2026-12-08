import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from datetime import date
from agent import normalize_citation, split_entries, stems, window_for, NOT_RECORDED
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

def test_stems():
    assert stems("habillage") == ["habil"]
    assert "habil" in stems("S'habille seule si les vêtements sont posés dans l'ordre")
    assert stems("psychologue")[0] == stems("psychologist")[0] == "psych"

def test_window_for():
    small = [entry(f"E{i}", "2026-12-01") for i in range(3)]
    assert window_for(small, 14, 4000) is None      # fits the budget: everything shown
    assert window_for(small, 14, 0) == 14           # forced split (ablation)
    assert window_for(small, None, 0) is None       # "all" stays "all"

def test_not_recorded():
    assert NOT_RECORDED.search("Aucune mention d'un refus n'est enregistrée dans le dossier.")
    assert NOT_RECORDED.search("L'habillage n'est pas mentionné dans le dossier actuel.")
    assert NOT_RECORDED.search("Il n'est pas enregistré que la patiente ait parlé de quelqu'un.")
    assert not NOT_RECORDED.search("Le patient pèse 82 kg selon l'entrée du 7 décembre.")
    assert NOT_RECORDED.search("Le fichier ne mentionne pas de refus de l'enoxaparine.")
    assert NOT_RECORDED.search("Le dossier ne fait pas mention d'une visite.")
    assert NOT_RECORDED.search("Le dossier ne contient aucune pesée.")
    assert not NOT_RECORDED.search("Elle a refusé l'apixaban ce matin.")

if __name__ == "__main__":
    test_split()
    test_citation_id()
    test_stems()
    test_window_for()
    test_not_recorded()
    print("archive tests: all checks passed")