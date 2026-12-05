# Annotation guide — extraction benchmark

Rules applied to every dictation of `extraction.jsonl`, written before annotating.
Domain definitions are working definitions by the developer, based on the observation
grid of an occupational therapist (psychiatry); pending her validation.

## Splitting
- One entry per distinct event. An observation said in the same sentence as a care act
  is an entry of its own (e.g. a pain score during a dressing change).
- Context is not an entry ("séance d'ergothérapie ce matin", "je suis passée la voir").
- Vital signs taken together are one observation; pain is a separate observation.
- How the patient took a drug ("pris sans difficulté") is an observation of its own,
  separate from the medication entry.

## Type
- observation: something seen or reported about the patient (pain score, behaviour, intake).
- intervention: a care act by the speaker (dressing, help with a meal, a session).
- medication: a drug given.
- refusal: the patient refuses a drug, a care act or a meal.
- instruction: a directive for the team ("à surveiller cette nuit", "prévenir le médecin si…").
  What the speaker will do themselves is an intervention with status planned
  ("je repasse à 14h").

## Status
- done: it already happened. planned: an intention ("je vais…", "je repasse…").

## Fields
- time: only a clock time said explicitly, as "HH:MM". Implicit times ("ce midi",
  "après le repas") → null.
- drug: active substance, lowercase ("Haldol" → "haloperidol"). Dictations using a brand
  name carry the tag brand_name.
- dose, route: only if said explicitly, otherwise null.
- A field set to null means the model must not fill it. A field left out is not scored.
- Write a field as null only when the dictation contains something the model could
  wrongly turn into a value (an implicit time, a drug without a dose). For medication
  entries, always write drug, dose, route and time.

## Domain (one per entry)
Priority rules: anything during a meal, including coughing or choking → eating_swallowing;
pain, vital signs, wounds, medication → physical_health; nothing fits → other.
- A refusal takes the domain of what is refused (a dressing → physical_health,
  a meal → eating_swallowing); refusals are found through their type.

- collaboration: how the patient accepts and takes part in care and requests from staff.
- behaviour: agitation, aggressiveness, unusual or inappropriate conduct.
- slowness: abnormally slow pace in moving, acting or answering.
- continence: bladder and bowel control, accidents, toileting.
- eating_swallowing: meals, intake, chewing, swallowing, choking.
- hygiene: washing, dressing, grooming, and how much help is needed.
- organisation: planning and sequencing a task, being on time, remembering the steps.
- initiating_interactions: the patient starts contact on their own.
- activity_participation: taking part in activities and workshops, doing a task alone.
- sociability: how the patient responds to and takes part in contact started by others;
  also any contact where it is not said who started it.
- physical_health: pain, vital signs, wounds, somatic symptoms, medication.
- other: nothing above fits.