import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).parent.parent / "data" / "drugs" / "sam_drug_table.json"

SALT = re.compile(r"^(?:di)?(?:chlorhydrate|bromhydrate|sulfate|hydrogénosulfate|maléate|fumarate|(?:hémi|bi)?tartrate|"
                  r"citrate|acétate|phosphate|carbonate|mésilate|bésilate|décanoate|palmitate|succinate|énolate|"
                  r"lactobionate|malate|lactate|oxalate|bromure|valérate|propionate|pamoate|tosilate) (?:de |d'|d’)")
HYDRATE = re.compile(r" (?:anhydre|(?:mono|di|tri|tétra|penta|hexa|hémi|sesqui)?hydraté)$")
SALT_SUFFIX = re.compile(r" (?:di)?(?:sodique|potassique|calcique|magnésique)$")

def base(name: str) -> str:
    "Molecule without its salt or water form: 'chlorhydrate de morphine' -> 'morphine', 'décanoate d'halopéridol' -> 'halopéridol'."
    return SALT.sub("", SALT_SUFFIX.sub("", HYDRATE.sub("", name.strip().lower())))

def key(text: str) -> str:
    "Lowercase, no accents, single spaces: ' Halopéridol ' -> 'haloperidol'."
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(text.lower().split())

def current(elem):
    "The <Data> block still valid today (no 'to' date), or None."
    return next((d for d in elem.findall("{*}Data") if "to" not in d.attrib), None)

def brand_name(official_name: str) -> str:
    "'Dafalgan Forte 1 g' -> 'dafalgan forte' the name before the first digit."
    return key(re.split(r"\d", official_name, maxsplit=1)[0])

def active_substances(amp) -> list[str]:
    "French names of the current active substances of one medicine."
    names = set()
    for ingredient in amp.findall(".//{*}RealActualIngredient"):
        data = current(ingredient)
        if data is not None and data.findtext("{*}Type") == "ACTIVE_SUBSTANCE":
            name = data.findtext("{*}Substance/{*}Name/{*}Fr")
            if name:
                names.add(base(name))
    return sorted(names)

def build(folder: Path) -> dict:
    "One pass over AMP-*.xml: substances, exact names and first words -> substances."
    names: dict[str, set[str]] = {}
    first_words: dict[str, set[str]] = {}
    substances: dict[str, str] = {}
    medicines = 0
    for _, elem in ET.iterparse(next(folder.glob("AMP-*.xml"))):
        if elem.tag.split("}")[-1] != "Amp":
            continue
        data = current(elem)
        if data is not None and data.findtext("{*}MedicineType") == "ALLOPATHIC":
            found = active_substances(elem)
            if found:
                medicines += 1
                for name in found:
                    substances[key(name)] = name
                substance = " + ".join(found)
                name = brand_name(data.findtext("{*}OfficialName", ""))
                if name:
                    names.setdefault(name, set()).add(substance)
                    first_words.setdefault(name.split()[0], set()).add(substance)
        elem.clear()
    def ambiguous(d):
        return sum(len(v) > 1 for v in d.values())
    print(f"{medicines} medicines, {len(substances)}substances, "
          f"{len(names)} names {ambiguous(names)} ambiguous), "
          f"{len(first_words)} first words ({ambiguous(first_words)} ambiguous)")
    return {"source": f"SAM v2 full export, {folder.name}",
            "substances": dict(sorted(substances.items())),
            "names": {k: sorted(v) for k, v in sorted(names.items())},
            "first_words": {k: sorted(v) for k, v in sorted(first_words.items())}}


if __name__ == "__main__":
    # Usage: python src/build_drug_table.py data/raw/sam_full_xsd6_v12780
    table = build(Path(sys.argv[1]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")
    print("saved:", OUT, f"({OUT.stat().st_size / 1e6:.1f} MB)")