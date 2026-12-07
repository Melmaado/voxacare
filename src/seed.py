from migrate import migrate
from storage import get_connection, medicine_id, staff_id
from datetime import date, datetime, timedelta
from seed_data import PATIENTS, STAFF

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