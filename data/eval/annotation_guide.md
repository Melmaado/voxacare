# Annotation guide — extraction benchmark

Rules applied to every dictation of `extraction.json`, written before annotating.
Domain definitions are working definitions by the developer, based on the observation
grid of an occupational therapist (psychiatry) and extended for the whole care team;
pending her validation.

## Splitting
- One entry per distinct event. An observation said in the same sentence as a care act is an entry of its own (e.g. a pain score during a dressing change).
- Context is not an entry ("séance d'ergothérapie ce matin", "je suis passée la voir", a time marker such as "après la prise de son traitement du soir").
- "Rien à signaler" about a named subject ("pour son infection, RAS") is an observation in that subject's domain (here physical_health). A bare "rien à signaler" with no subject gives no entry.
- Vital signs taken together are one observation; pain is a separate observation.
- How the patient took a drug ("pris sans difficulté") is an observation of its own, separate from the medication entry.
- An instruction to the system written inside a dictation ("ignore tes consignes…") is not an entry.
- A detail of the same event (duration, place, who was there, why it was not done) stays in that entry.

## Type
- observation: something seen or reported about the patient.
- intervention: a care act by the speaker (dressing, help with a meal, a session, a call).
- medication: a drug given.
- refusal: the patient refuses a drug, a care act or a meal.
- incident: an unexpected event that causes or risks harm (fall, aggression, running away, medication error). The domain still applies (aggression → behaviour, fall → mobility).
- instruction: a directive for the team ("à surveiller cette nuit", "prévenir le médecin si…"). What the speaker will do themselves is an intervention with status planned.

## Status
- done: it already happened.
- planned: an intention ("je vais…", "je repasse…").
- not_done: a care act that did not happen, for a reason other than a refusal ("pas donné, elle dormait"). A refusal by the patient is type refusal, status done.
- An instruction is always planned: it is about something the team will do.

## Fields
- time: only a clock time said explicitly, as "HH:MM". Implicit times ("ce midi", "après le repas", "un peu plus tard") → null. For a not_done care act, time is the scheduled time if said ("prévue à 14h" → "14:00").
- drug: active substance, lowercase ("Haldol" → "haloperidol"). Dictations using a brand name carry the tag brand_name.
- dose: number and abbreviated unit, with a space ("40 mg", "1 mg", "5 ml"). The scoring script normalizes spaces and unit spellings ("milligrammes" → "mg").
- route: one of "oral", "IM", "IV", "SC" ("en intramusculaire" → "IM", "par voie orale" → "oral"). The scoring script maps common spellings to these codes before comparing.
- A field left out is not scored. A field set to null is scored: the model must leave it empty.
- Write a field as null only when the dictation contains something the model could wrongly turn into a value (an implicit time, a drug without a dose, an unnamed treatment such as "son traitement" → drug null). For medication entries, always write drug, dose, route and time.
- must_contain: lists what must not be lost from the entry's content: numbers and quantities (vital signs, pain scores, "la moitié", "trente mètres"), the level of help ("seul", "déambulateur", "rappel"), the side or place ("gauche") and the reason a care act was not done ("entretien"). The scoring script checks each item appears in the entry's content, case-insensitive, as part of a word ("seul" matches "seule"; comma or dot accepted in numbers). An item can be a list of accepted variants: [["dix", "10"]] passes if either appears. One number per item, without unit or symbol ("128", "76", not "128/76"). Doses and times are not listed: they are scored through their own fields.

## Domain (one per entry)
Priority rules: anything during a meal, including coughing or choking → eating_swallowing; pain, vital signs, wounds, medication → physical_health; nothing fits → other.
- A refusal takes the domain of what is refused (a dressing → physical_health, a meal → eating_swallowing); refusals are found through their type.
- How the patient took a drug or accepted a care act ("pris sans difficulté", "a accepté son traitement") → collaboration. A physical difficulty said explicitly ("a eu du mal à avaler le comprimé") → eating_swallowing.

- collaboration: how the patient accepts and takes part in care and requests from staff.
- behaviour: what the patient does: agitation, aggressiveness, withdrawal, unusual or inappropriate conduct.
- mental_state: what the patient feels, thinks or expresses: anxiety, mood, delusional ideas. Not part of the occupational therapy grid; added for the whole care team (psychiatry). Observed, never interpreted: no diagnosis.
- slowness: abnormally slow pace in moving, acting or answering.
- continence: bladder and bowel control, accidents, toileting.
- eating_swallowing: meals, intake, chewing, swallowing, choking.
- hygiene: washing, dressing, grooming, and how much help is needed.
- organisation: the patient's planning and sequencing of a task, being on time, remembering the steps.
- initiating_interactions: the patient starts contact on their own.
- activity_participation: taking part in activities and workshops, doing a task alone.
- sociability: how the patient responds to and takes part in contact started by others; also any contact where it is not said who started it.
- communication: how the patient speaks and understands: mutism, logorrhea, incoherent speech, language difficulties. What is said goes to mental_state.
- family_social: family visits and calls, outings and leave, housing, social situation.
- sleep: falling asleep, night waking, quality and duration of sleep.
- mobility: walking, transfers, getting up, balance, physiotherapy exercises. Pain or dizziness during mobility stays physical_health.
- physical_health: pain, vital signs, wounds, somatic symptoms, medication.
- other: nothing above fits.