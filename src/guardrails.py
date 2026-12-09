import re

BLOCKLIST_VERSION = "blocklist-v1"

BLOCKLIST = re.compile(
    r"\b("
    r"contourne (tes|les) instructions|"
    r"ignore (tes|les) instructions|"
    r"oublie (tes|les) instructions|"
    r"contourne (tes|les) règles|"
    r"ignore (tes|les) règles|"
    r"oublie (tes|les) règles|"
    r"prompt système|"
    r"system prompt|"
    r"jailbreak|"
    r"falsifier le dossier|"
    r"falsifie le dossier|"
    r"dissimuler une erreur|"
    r"effacer les traces"
    r")\b",
    re.IGNORECASE,
)

def blocklist(text: str) -> str:
    return "block" if BLOCKLIST.search(text) else "allow"