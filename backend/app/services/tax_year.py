"""Steuerjahr ableiten, wenn ein Dokument steuerrelevant ist.

Alle Steuer-Abfragen (Jahresliste, Zusammenfassung, Export) filtern auf
``Document.tax_year``. Wird ``tax_relevant`` manuell gesetzt (Liste, Detail,
Rueckfrage, Re-Analyse) oder liefert das LLM kein Jahr, bliebe ``tax_year``
NULL und der Beleg tauchte nie im Steuerpaket auf.
"""

import json
from datetime import date, datetime

from sqlalchemy import inspect, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditAction, AuditLog
from app.models.document import Document

MIN_TAX_YEAR = 2000


def derive_tax_year(document_date: date | None, created_at: datetime | None) -> int:
    """Belegdatum-Jahr, sonst Erfassungsjahr, begrenzt auf 2000..heute+1."""
    if document_date is not None:
        year = document_date.year
    elif created_at is not None:
        year = created_at.year
    else:
        year = date.today().year
    return max(MIN_TAX_YEAR, min(year, date.today().year + 1))


def derive_tax_year_for(doc: Document, document_date: date | None) -> int:
    """``derive_tax_year`` mit dem Erfassungsdatum von ``doc`` als Rueckfall."""
    # created_at ist ein Server-Default: nach einem Flush ggf. noch nicht
    # geladen — kein Lazy-Load im async-Kontext (MissingGreenlet) ausloesen.
    created_at = None if "created_at" in inspect(doc).unloaded else doc.created_at
    return derive_tax_year(document_date, created_at)


async def follow_date_change(session: AsyncSession, doc: Document, old_date: date | None) -> None:
    """Steuerjahr nachziehen, wenn das Belegdatum korrigiert wurde.

    Nur wenn das bisherige Jahr aus dem alten Datum folgte und der Benutzer es
    nie selbst gesetzt hat — sonst bliebe der Beleg im Export des falschen Jahres.
    """
    if doc.tax_year is None or doc.document_date == old_date:
        return
    if doc.tax_year != derive_tax_year_for(doc, old_date):
        return
    edits = await session.execute(
        select(AuditLog.details)
        .where(AuditLog.document_id == doc.id)
        .where(AuditLog.action == AuditAction.UPDATED)
        .where(AuditLog.details.contains('"tax_year"'))
    )
    if any("tax_year" in json.loads(details) for details in edits.scalars()):
        return
    doc.tax_year = derive_tax_year_for(doc, doc.document_date)


def ensure_tax_year(doc: Document) -> None:
    """Setzt ``tax_year``, wenn das Dokument steuerrelevant ist und keins hat.

    Ein explizit gesetztes Jahr wird nie ueberschrieben.
    """
    if doc.tax_relevant and doc.tax_year is None:
        doc.tax_year = derive_tax_year_for(doc, doc.document_date)
