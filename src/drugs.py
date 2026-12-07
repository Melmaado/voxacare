import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

TABLE_PATH = Path(__file__).parent.parent / "data" / "drugs" / "sam_drug_table.json"

def key(text: str) -> str:
    "Lowercase, no accents, single spaces: ' Halopéridol ' -> 'haloperidol'."
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(text.lower().split())

@lru_cache(maxsize=1)
def table() -> dict:
    "The SAM drug table, read from disk once."
    return json.loads(TABLE_PATH.read_text(encoding="utf-8"))

def lookup_drug(said: str) -> str | None:
    """Active substance for a drug name as said ('Temesta 1 mg' -> 'lorazépam').
    Order: substance, exact name, first word. None if unknown or ambiguous: never a guess."""
    name = key(re.split(r"\d", said or "", maxsplit=1)[0])
    if not name:
        return None
    t = table()
    if name in t["substances"]:
        return t["substances"][name]
    for level, k in (("names", name), ("first_words", name.split()[0])):
        found = t[level].get(k)
        if found:
            return found[0] if len(found) == 1 else None
    return None