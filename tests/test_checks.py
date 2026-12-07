import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from extraction import ExtractedEvent, check_events, routes_said

# routes_said: what counts as a route said in the dictation
assert routes_said("5 mg de morphine en sous-cutané à 14h") == {"SC"}
assert routes_said("Diazépam en intraveineuse, sur prescription") == {"IV"}
assert routes_said("Passé par voie veineuse") == {"IV"}
assert routes_said("Temesta per os") == {"oral"}
assert routes_said("Une ampoule en IM") == {"IM"}
assert routes_said("Je lui ai donné du Dafalgan à 14h") == set()
assert routes_said("Son moral est bas ce matin") == set()   # 'oral' inside 'moral'
assert routes_said("Bon suivi, disque rangé") == set()  # 'iv' and 'sc' inside words

# check_events: route not said is removed, route said is kept
def event(**fields):
    base = {"content": "x", "type": "observation", "domain": "physical_health", "status": "done"}
    return ExtractedEvent(**(base | fields))

[e] = check_events([event(type="medication", route="oral")], "Je lui ai donné du Dafalgan")
assert e.route is None
[e] = check_events([event(type="medication", route="IV")], "Diazépam en intraveineuse")
assert e.route == "IV"

# fixed rules of the guide
[e] = check_events([event(type="refusal", status="not_done")], "Il a refusé son traitement")
assert e.status == "done"
[e] = check_events([event(type="instruction", status="done")], "Surveiller la nuit")
assert e.status == "planned"

# drug: must be said, then mapped to its active substance
[e] = check_events([event(type="medication", drug="Xanax")], "Je lui ai donné du Xanax ce soir")
assert e.drug == "alprazolam"
[e] = check_events([event(type="medication", drug="traitement")], "Il a pris son traitement")
assert e.drug is None                                   # said, but not a drug
[e] = check_events([event(type="medication", drug="Haldol")], "Je lui ai donné du Xanax")
assert e.drug is None                                   # not said: invented

print("all checks passed")