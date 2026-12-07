from migrate import migrate
from storage import get_connection, medicine_id, staff_id
from datetime import date, datetime, timedelta

STAFF = {"Dr. X": "doctor"}

def entry(kind: str, domain: str | None, content: str, at: str | None = None, status: str = "done",
          drug: str | None = None, dose: str | None = None, route: str | None = None) -> dict:
    "One validated entry of the seeded history, as if extracted and checked by the caregiver."
    return {"kind": kind, "domain": domain, "content": content, "at": at, "status": status,
            "drug": drug, "dose": dose, "route": route}

P4_DICTATIONS = [
    (27, "15:30", "Nurse A", "nurse",
     "Admission de Mme S. ce jour. Elle est anxieuse, répond peu aux questions. Accompagnée par sa mère.",
     [entry("observation", "mental_state", "Anxieuse à l'admission, répond peu aux questions"),
      entry("observation", "family_social", "Accompagnée par sa mère à l'admission")]),
    (25, "10:00", "SW N.", "social_worker",
     "Entretien avec la mère de Mme S. Elle viendra le dimanche après-midi.",
     [entry("observation", "family_social", "La mère viendra le dimanche après-midi")]),
    (24, "09:15", "OT L.", "occupational_therapist",
     "Douche ce matin avec guidance verbale étape par étape. Elle oublie l'ordre des étapes sans rappel.",
     [entry("intervention", "hygiene", "Douche avec guidance verbale étape par étape"),
      entry("observation", "organisation", "Oublie l'ordre des étapes de la douche sans rappel")]),
    (22, "07:30", "Nurse B", "nurse",
     "À 7h10, Mme S. a chuté dans le couloir en allant aux toilettes. Pas de blessure visible, "
     "elle se plaint un peu du genou droit. Médecin prévenu.",
     [entry("incident", "mobility", "Chute dans le couloir en allant aux toilettes, pas de blessure visible", at="07:10"),
      entry("observation", "physical_health", "Se plaint un peu du genou droit après la chute"),
      entry("intervention", None, "Médecin prévenu de la chute")]),
    (21, "11:00", "Physio P.", "physiotherapist",
     "Bilan de marche après la chute. Légère instabilité au demi-tour, pas besoin de cadre de marche. "
     "Exercices d'équilibre deux fois par semaine.",
     [entry("observation", "mobility", "Légère instabilité au demi-tour, pas besoin de cadre de marche"),
      entry("intervention", "mobility", "Exercices d'équilibre deux fois par semaine", status="planned")]),
    (20, "17:00", "Nurse A", "nurse",
     "Visite de sa mère cet après-midi, une heure. Mme S. était calme et souriante après.",
     [entry("observation", "family_social", "Visite de sa mère, une heure"),
      entry("observation", "mental_state", "Calme et souriante après la visite de sa mère")]),
    (18, "21:30", "Nurse B", "nurse",
     "Elle a refusé sa rispéridone ce soir, elle dit que ça la fatigue. Agitée dans le couloir jusqu'à 23h.",
     [entry("refusal", None, "A refusé sa rispéridone du soir, dit que ça la fatigue", drug="risperidone"),
      entry("observation", "behaviour", "Agitée dans le couloir jusqu'à 23h")]),
    (17, "10:30", "Dietitian D.", "dietitian",
     "Pesée ce matin : 71 kg. Elle mange bien mais vite.",
     [entry("observation", "physical_health", "Poids : 71 kg"),
      entry("observation", "eating_swallowing", "Mange bien mais vite")]),
    (15, "12:45", "CA M.", "care_assistant",
     "Au repas de midi, Mme S. a fait une fausse route avec la viande. Elle a beaucoup toussé, "
     "elle a récupéré seule en quelques secondes. J'ai prévenu l'infirmière.",
     [entry("incident", "eating_swallowing",
            "Fausse route avec la viande au repas de midi, forte toux, a récupéré seule en quelques secondes"),
      entry("intervention", None, "Infirmière prévenue de la fausse route")]),
    (14, "14:00", "ST C.", "speech_therapist",
     "Bilan de déglutition. Troubles de la mastication, elle avale de gros morceaux. "
     "Je recommande une texture hachée et de couper les aliments.",
     [entry("observation", "eating_swallowing", "Troubles de la mastication, avale de gros morceaux"),
      entry("intervention", "eating_swallowing", "Texture hachée recommandée, aliments à couper", status="planned")]),
    (13, "06:30", "Nurse B", "nurse",
     "Nuit agitée, réveillée trois fois, elle a demandé sa mère.",
     [entry("observation", "sleep", "Nuit agitée, réveillée trois fois"),
      entry("observation", "family_social", "A demandé sa mère pendant la nuit")]),
    (11, "16:00", "OT L.", "occupational_therapist",
     "Atelier cuisine : elle a participé trente minutes, elle a aidé à éplucher les légumes, puis elle est partie.",
     [entry("observation", "activity_participation",
            "A participé 30 minutes à l'atelier cuisine, a aidé à éplucher les légumes, puis est partie")]),
    (10, "18:20", "Nurse A", "nurse",
     "Vers 18h, agressivité verbale envers une autre patiente qui avait pris sa place. "
     "Elle s'est calmée avec la réassurance, en chambre.",
     [entry("incident", "behaviour", "Agressivité verbale envers une autre patiente qui avait pris sa place", at="18:00"),
      entry("intervention", "behaviour", "Calmée par la réassurance, en chambre")]),
    (8, "15:00", "Psy K.", "psychologist",
     "Entretien : elle parle beaucoup de sa sœur, qu'elle ne voit plus. Discours cohérent, triste en évoquant la famille.",
     [entry("observation", "communication", "Parle beaucoup de sa sœur, qu'elle ne voit plus"),
      entry("observation", "mental_state", "Discours cohérent, triste en évoquant la famille")]),
    (6, "10:15", "Dietitian D.", "dietitian",
     "Pesée : 69,5 kg. Elle laisse la moitié de la viande hachée.",
     [entry("observation", "physical_health", "Poids : 69,5 kg"),
      entry("observation", "eating_swallowing", "Laisse la moitié de la viande hachée")]),
    (5, "09:00", "OT L.", "occupational_therapist",
     "Douche seule ce matin avec un seul rappel. En progrès.",
     [entry("intervention", "hygiene", "Douche seule avec un seul rappel, en progrès")]),
    (3, "06:30", "Nurse B", "nurse",
     "Bonne nuit, dormi sans réveil.",
     [entry("observation", "sleep", "Bonne nuit, dormi sans réveil")]),
    (2, "21:15", "Nurse A", "nurse",
     "Rispéridone 1 mg donnée à 21h. Calme ce soir.",
     [entry("medication", None, "Rispéridone 1 mg donnée", at="21:00", drug="risperidone", dose="1 mg"),
      entry("observation", "behaviour", "Calme ce soir")]),
    (1, "13:00", "CA M.", "care_assistant",
     "Repas haché ce midi, elle a tout mangé, pas de toux.",
     [entry("observation", "eating_swallowing", "Repas haché mangé en entier, pas de toux")]),
    (0, "08:30", "Nurse B", "nurse",
     "Valproate 500 mg donné à 8h. Elle s'est levée seule, de bonne humeur.",
     [entry("medication", None, "Valproate 500 mg donné", at="08:00", drug="valproate", dose="500 mg"),
      entry("observation", "mental_state", "Levée seule, de bonne humeur")]),
]

PATIENTS = [
    {"patient_id": "P1", "pseudonym": "Mr. D.", "age": 67, "ward": "cardiology", "room": "12",
     "reason_for_stay": "Day 2 after cardiac surgery",
     "diagnoses": [], "history": [], "allergies": [],
     "treatments": [("morphine", "5 mg", "SC", "every 4h if needed")],
     "instructions": [], "dictations": []},
    {"patient_id": "P4", "pseudonym": "Ms. S.", "age": 34, "ward": "psychiatry", "room": "3",
     "reason_for_stay": "Behavioural disorders, medication adjustment",
     "diagnoses": ["Moderate intellectual disability", "Epilepsy"],
     "history": ["Several previous psychiatric hospitalisations"],
     "allergies": ["Penicillin"],
     "treatments": [("valproate", "500 mg", "oral", "twice a day"),
                    ("risperidone", "1 mg", "oral", "in the evening")],
     "instructions": [("Dr. X", 2, "Replace risperidone with aripiprazole 5 mg in the morning. "
                                   "Observe the effect on behaviour, hygiene and meals."),
                      ("Dr. X", 15, "Watch for choking risk during meals.")],
     "dictations":P4_DICTATIONS},
]

def seed_history(co, pid: str, dictations: list) -> None:
    "Backdated dictations and their validated entries, dated relative to today."
    today = date.today()
    for days_ago, at, author, profession, text, entries in dictations:
        recorded_at = datetime.combine(today - timedelta(days=days_ago), datetime.strptime(at, "%H:%M").time())
        author_id = staff_id(co, author, profession)
        dictation_id = co.execute(
            """INSERT INTO dictations (patient_id, author_id, recorded_at, text)
               VALUES (%s, %s, %s, %s) RETURNING dictation_id""",
            (pid, author_id, recorded_at, text)).fetchone()["dictation_id"]
        for e in entries:
            co.execute(
                """INSERT INTO entries (patient_id, dictation_id, author_id, profession, type, domain, status,
                                        event_date, event_time, content, medicine_id, dose, route, created_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (pid, dictation_id, author_id, profession, e["kind"], e["domain"], e["status"],
                 recorded_at.date(), e["at"], e["content"],
                 medicine_id(co, e["drug"]) if e["drug"] else None, e["dose"], e["route"], recorded_at))

def seed() -> None:
    migrate()
    with get_connection() as co:
        for p in PATIENTS:
            pid = p["patient_id"]
            if co.execute("SELECT 1 FROM patients WHERE patient_id = %s", (pid,)).fetchone():
                print("already here:", pid)
                continue
            co.execute("""INSERT INTO patients (patient_id, pseudonym, age, ward, room, reason_for_stay)
                          VALUES (%(patient_id)s, %(pseudonym)s, %(age)s, %(ward)s, %(room)s, %(reason_for_stay)s)""", p)
            for kind, key in (("diagnosis", "diagnoses"), ("history", "history")):
                for label in p[key]:
                    co.execute("INSERT INTO conditions (patient_id, kind, label) VALUES (%s, %s, %s)",
                               (pid, kind, label))
            for substance in p["allergies"]:
                co.execute("INSERT INTO allergies (patient_id, substance) VALUES (%s, %s)", (pid, substance))
            for drug, dose, route, frequency in p["treatments"]:
                co.execute("""INSERT INTO treatments (patient_id, medicine_id, dose, route, frequency)
                              VALUES (%s, %s, %s, %s, %s)""", (pid, medicine_id(co, drug), dose, route, frequency))
            for author, days_ago, text in p["instructions"]:
                co.execute("""INSERT INTO instructions (patient_id, author_id, given_on, text)
                              VALUES (%s, %s, %s, %s)""",
                           (pid, staff_id(co, author, STAFF[author]), date.today() - timedelta(days=days_ago), text))
            seed_history(co, pid, p["dictations"])
            print("saved:", pid, p["pseudonym"])

if __name__ == "__main__":
    seed()