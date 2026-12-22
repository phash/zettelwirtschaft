"""Art einer KI-Rueckfrage bestimmen: Ja/Nein-Frage oder freie Antwort (#23).

Fragen des Sprachmodells sind reiner Text ("Ist der Absender 'X' korrekt?").
Die Art wird beim Lesen aus dem Wortlaut abgeleitet statt gespeichert — so gilt
sie auch fuer Fragen, die schon in der Datenbank stehen, und fuer jedes Modell.
Im Zweifel ist es eine Text-Frage.
"""

import re
from dataclasses import dataclass

# Freie Antwort (ggf. mit Vorschlaegen).
ANSWER_TEXT = "text"
# "Ja" bestaetigt; "Nein" braucht die richtige Angabe.
ANSWER_CONFIRM = "confirm"
# "Ja"/"Nein" ist selbst der Wert (steuerrelevant).
ANSWER_BOOLEAN = "boolean"

_QUOTED = re.compile(r"„[^“”\"]*[“”\"]|\"[^\"]*\"|'[^']*'(?!\w)|‚[^‘’]*[‘’]")
_YES_NO_START = re.compile(
    r"^(ist|sind|war|waren|wurde|wurden|wird|werden|hat|haben|handelt|stimmt|stimmen|soll|sollen|"
    r"gehört|gehören|liegt|liegen|gibt|gilt|bezieht|beziehen|betrifft|enthält|besteht|"
    r"darf|dürfen|muss|müssen|trifft|treffen|passt|passen)\b",
    re.IGNORECASE,
)
_CONFIRM_REQUEST = re.compile(r"^(können|könnten|kannst)\b.*\bbestätigen\b", re.IGNORECASE)
_CORRECTNESS = re.compile(r"\b(korrekt|richtig|stimmt|stimmen|zutreffend|trifft)\b", re.IGNORECASE)
_NEGATION = re.compile(r"\b(nicht|kein|keine|keinen|keiner)\b", re.IGNORECASE)
_FIELD_PATTERNS = {
    "issuer": r"\b(absender|aussteller)\b",
    "recipient": r"\bempfänger\b",
    "amount": r"\b(gesamt|rechnungs|end)?(betrag|summe)\b",
    "document_date": r"\b(rechnungs|beleg|dokument|dokumenten|ausstellungs)?datum\b",
    "reference_number": r"\b(rechnungsnummer|referenznummer|aktenzeichen)\b",
    "document_type": r"\b(dokumenttyp|dokumentart|dokumententyp)\b",
    "title": r"\btitel\b",
}
_FIELD_REGEX = {name: re.compile(pattern, re.IGNORECASE) for name, pattern in _FIELD_PATTERNS.items()}
_TAX_RELEVANT = re.compile(r"\bsteuerrelevant\b", re.IGNORECASE)


@dataclass(frozen=True)
class QuestionKind:
    answer_mode: str
    # Feld, auf das die Antwort wirkt (gespeichert oder aus dem Text abgeleitet)
    field: str | None


def is_yes_no_text(question: str) -> bool:
    """True, wenn sich die Frage (der letzte Satz) mit Ja/Nein beantworten laesst."""
    text = _QUOTED.sub("X", question).strip()
    if not text.endswith("?"):
        return False
    last = re.split(r"(?<=[.!?:])\s+", text)[-1]
    if re.search(r"\boder\b", last, re.IGNORECASE):  # "Ist es A oder B?"
        return False
    return bool(_YES_NO_START.match(last) or _CONFIRM_REQUEST.match(last))


def _infer_field(question: str) -> str | None:
    """Zielfeld einer Freitext-Frage — nur wenn genau eines gemeint sein kann."""
    text = _QUOTED.sub("X", question)
    if _NEGATION.search(text):
        return None
    if _TAX_RELEVANT.search(text):
        return "tax_relevant"
    if not _CORRECTNESS.search(text):
        return None
    hits = [name for name, regex in _FIELD_REGEX.items() if regex.search(text)]
    return hits[0] if len(hits) == 1 else None


def describe_question(question: str, field_affected: str | None, suggested_answers: str | None) -> QuestionKind:
    options = [o.strip() for o in (suggested_answers or "").split("|") if o.strip()]
    # Auswahl konkreter Werte. Ausnahme: "NEU: <Bereich>" steht neben der Ja/Nein-Frage,
    # ob der vorgeschlagene Bereich angelegt werden soll.
    choices = [o for o in options if o.lower() not in ("ja", "nein")]
    proposes_scope = field_affected == "filing_scope" and any(o.upper().startswith("NEU:") for o in options)

    if field_affected == "tax_relevant":
        return QuestionKind(ANSWER_BOOLEAN, field_affected)
    if not is_yes_no_text(question) or (choices and not proposes_scope):
        return QuestionKind(ANSWER_TEXT, field_affected)
    if field_affected == "filing_scope" and not proposes_scope:
        return QuestionKind(ANSWER_TEXT, field_affected)
    field = field_affected or _infer_field(question)
    return QuestionKind(ANSWER_BOOLEAN if field == "tax_relevant" else ANSWER_CONFIRM, field)
