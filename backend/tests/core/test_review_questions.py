"""Art der KI-Rueckfragen aus dem Wortlaut (#23)."""

import pytest

from app.core.review_questions import describe_question


@pytest.mark.parametrize("question, mode, field", [
    ("Ist der Absender 'Firma XYZ GmbH' korrekt?", "confirm", "issuer"),
    ("Ist der Absender 'Haus oder Hof GmbH' korrekt?", "confirm", "issuer"),
    ("Der Betrag 45,90 € wurde erkannt. Stimmt der Betrag?", "confirm", "amount"),
    ("Ist das Rechnungsdatum 12.03.2025 richtig?", "confirm", "document_date"),
    ("Können Sie die Rechnungsnummer 'R-1' bestätigen? ", "confirm", None),
    ("Handelt es sich um eine private Rechnung?", "confirm", None),
    ("Sind die erkannten Daten korrekt?", "confirm", None),
    ("Sind Betrag und Datum korrekt?", "confirm", None),
    ("Ist der Betrag nicht korrekt?", "confirm", None),
    ("Ist das Dokument steuerrelevant?", "boolean", "tax_relevant"),
    ("Ist es eine Rechnung oder eine Quittung?", "text", None),
    ("Wie hoch ist der Gesamtbetrag?", "text", None),
    ("Welches Datum hat dieses Dokument?", "text", None),
    ("Können Sie den Betrag angeben?", "text", None),
    ("Bitte prüfen Sie den Betrag.", "text", None),
    ("Istanbul-Reise: Zweck?", "text", None),
])
def test_kind_from_text(question, mode, field):
    kind = describe_question(question, None, None)
    assert (kind.answer_mode, kind.field) == (mode, field)


def test_kind_uses_field_and_suggestions():
    assert describe_question("Soll dieser erstellt werden?", "filing_scope", "NEU: Verein|Privat").answer_mode == "confirm"
    assert describe_question("Ist der Bereich richtig?", "filing_scope", "Privat|Praxis").answer_mode == "text"
    assert describe_question("Ist der Typ richtig?", "document_type", "Rechnung|Quittung").answer_mode == "text"
    assert describe_question("Steuerrelevant?", "tax_relevant", "Ja|Nein").answer_mode == "boolean"
