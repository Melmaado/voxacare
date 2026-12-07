import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from drugs import lookup_drug

# brand names, with or without dose, any case
assert lookup_drug("Xanax") == "alprazolam"
assert lookup_drug("haldol 5 mg/ml") == "halopéridol"
assert lookup_drug("Stilnoct") == "zolpidem"            # salt removed (hémitartrate)
assert lookup_drug("Seroquel") == "quétiapine"

# molecules, with or without accents
assert lookup_drug("morphine") == "morphine"           # salt removed (chlorhydrate / sulfate)
assert lookup_drug("lithium") == "lithium"             # salt removed (carbonate)
assert lookup_drug("halopéridol") == "halopéridol"

# nothing to find, or more than one answer: None, never a guess
assert lookup_drug("traitement") is None
assert lookup_drug("acide") is None                    # ambiguous first word
assert lookup_drug("") is None
assert lookup_drug(None) is None

print("all drug lookups passed")