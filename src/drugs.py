import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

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

FDA_URL = "https://api.fda.gov/drug/label.json"
FDA_SECTIONS = {"description": "description", "indications": "indications_and_usage",
                "contraindications": "contraindications", "warnings": "warnings_and_cautions",
                "side_effects": "adverse_reactions"}
SECTION_CHARS = 700
FRENCH_TO_INN = {"paracetamol": "acetaminophen", "acide valproique": "valproic acid",
                 "valproate de sodium": "valproic acid", "valproate": "valproic acid"}
SALT = re.compile(r"^(dichlorhydrate|chlorhydrate|bromhydrate|maleate|hemifumarate|fumarate|tartrate|"
                  r"mesilate|succinate|sulfate|acetate|citrate) d(e |')")

def english_name(substance: str) -> str:
    "French active substance -> name used by the FDA: 'chlorhydrate de sertraline' -> 'sertraline'."
    name = SALT.sub("", key(substance))
    return FRENCH_TO_INN.get(name, name)

def fda_label(said: str) -> dict:
    """Main sections of the US FDA label of a drug named as said, via openFDA.
    Only the substance name leaves the machine. found is false when unknown: never a guess."""
    substance = lookup_drug(said)
    if substance is None:
        return {"name": said, "found": False, "reason": "unknown in the Belgian SAM database"}
    query = english_name(substance)
    params = urllib.parse.urlencode({"search": f'openfda.generic_name:"{query}"', "limit": 1})
    try:
        with urllib.request.urlopen(f"{FDA_URL}?{params}", timeout=10) as response:
            label = json.load(response)["results"][0]
    except urllib.error.HTTPError as err:
        reason = "no FDA label for this substance" if err.code == 404 else f"openFDA error {err.code}"
        return {"name": said, "found": False, "substance": substance, "reason": reason}
    except (urllib.error.URLError, TimeoutError):
        return {"name": said, "found": False, "substance": substance, "reason": "openFDA unreachable"}
    sections = {key_: " ".join(label[field])[:SECTION_CHARS]
                for key_, field in FDA_SECTIONS.items() if field in label}
    return {"name": said, "found": True, "substance": substance, "searched_as": query,
            "source": "US FDA drug label (openFDA)", **sections}