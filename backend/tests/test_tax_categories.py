"""Steuerkategorien (#20): Zuordnung, Summen, Migration 020, Drift Backend/Prompts/Frontend."""

import json
import re
import sqlite3
from decimal import Decimal
from pathlib import Path

import pytest

from app.core.normalize import VALID_TAX_CATEGORIES, tax_category_for
from app.models.document import DocumentType, TaxCategory
from app.services.tax_export_service import TAX_CATEGORY_LABELS, get_tax_summary
from tests.factories import make_document
from tests.test_migration_reanalysis import _alembic, _create_all

_BACKEND = Path(__file__).resolve().parents[1]
_FRONTEND_LABELS = _BACKEND.parent / "frontend" / "src" / "constants" / "taxCategories.js"


@pytest.mark.parametrize("category, doc_type, relevant, expected", [
    ("Werbungskosten", "LOHNABRECHNUNG", True, "Einkuenfte"),
    ("Keine", DocumentType.LOHNABRECHNUNG, True, "Einkuenfte"),
    (None, "LOHNABRECHNUNG", True, "Einkuenfte"),
    (None, "LOHNABRECHNUNG", False, None),
    ("Vorsorgeaufwendungen", "LOHNABRECHNUNG", True, "Vorsorgeaufwendungen"),
    ("Werbungskosten", "RECHNUNG", True, "Werbungskosten"),
    ("Spenden | Keine", "SONSTIGES", True, "Spenden"),
    ("Unsinn", "RECHNUNG", True, None),
])
def test_tax_category_for(category, doc_type, relevant, expected):
    assert tax_category_for(category, doc_type, relevant) == expected


async def test_income_is_listed_but_not_summed(db_session):
    common = dict(tax_relevant=True, tax_year=2025, currency="EUR")
    await make_document(db_session, amount=Decimal("4200"), tax_category="Einkuenfte", **common)
    await make_document(db_session, amount=Decimal("80"), tax_category="Kapitalertraege", **common)
    await make_document(db_session, amount=Decimal("50"), tax_category="Spenden", **common)
    summary = await get_tax_summary(db_session, 2025)
    assert summary["total_amount"] == Decimal("50.00")
    assert summary["total_documents"] == 3
    assert {c["category"]: (c["total_amount"], c["in_total"]) for c in summary["categories"]} == {
        "Einkuenfte": (Decimal("4200.00"), False),
        "Kapitalertraege": (Decimal("80.00"), False),
        "Spenden": (Decimal("50.00"), True),
    }


def test_every_category_has_a_label():
    assert set(TAX_CATEGORY_LABELS) == set(TaxCategory)


@pytest.mark.parametrize("prompt", ["analyze_document.txt", "assess_tax_relevance.txt"])
def test_prompts_name_every_category(prompt):
    text = (_BACKEND / "app" / "prompts" / prompt).read_text(encoding="utf-8")
    listed = re.search(r'"tax_category": "([\w |]+?)(?: \(|")', text).group(1)
    assert {c.strip() for c in listed.split("|")} == VALID_TAX_CATEGORIES
    assert all(f"- {category}:" in text for category in VALID_TAX_CATEGORIES)


@pytest.mark.skipif(not _FRONTEND_LABELS.exists(), reason="Frontend nicht vorhanden")
def test_frontend_labels_match_backend():
    found = dict(re.findall(r"value: '([^']+)', label: '([^']+)'", _FRONTEND_LABELS.read_text(encoding="utf-8")))
    assert found == {c.value: label for c, label in TAX_CATEGORY_LABELS.items()}


def _categories(db: Path) -> dict:
    conn = sqlite3.connect(db)
    try:
        return dict(conn.execute("SELECT id, tax_category FROM documents").fetchall())
    finally:
        conn.close()


def test_migration_moves_payslips_but_keeps_user_edits(tmp_path: Path):
    db = tmp_path / "db.sqlite"
    _create_all(db)
    conn = sqlite3.connect(db)
    columns = conn.execute("PRAGMA table_info(documents)").fetchall()

    def add(doc_id: str, doc_type: str, category: str) -> None:
        values = {}
        for _, name, col_type, not_null, default, _ in columns:
            if not_null and default is None:
                values[name] = 0 if re.match(r"INT|BOOL|FLOAT|NUM", col_type) else f"{doc_id}-{name}"
        values.update(id=doc_id, document_type=doc_type, tax_category=category,
                      status="ACTIVE", review_status="OK")
        names = ", ".join(values)
        conn.execute(f"INSERT INTO documents ({names}) VALUES ({', '.join('?' * len(values))})", list(values.values()))

    add("lohn", "LOHNABRECHNUNG", "Werbungskosten")
    add("lohn-user", "LOHNABRECHNUNG", "Werbungskosten")
    add("buch", "RECHNUNG", "Werbungskosten")
    add("spende", "SONSTIGES", "Spenden")
    conn.execute(
        "INSERT INTO audit_log (document_id, action, details) VALUES ('lohn-user', 'UPDATED', ?)",
        (json.dumps({"tax_category": {"old": "Keine", "new": "Werbungskosten"}}),),
    )
    conn.commit()
    conn.close()
    _alembic(db, "stamp", "019_reanalysis")
    _alembic(db, "upgrade", "head")
    expected = {"lohn": "Einkuenfte", "lohn-user": "Werbungskosten", "buch": "Werbungskosten", "spende": "Spenden"}
    assert _categories(db) == expected
    _alembic(db, "downgrade", "019_reanalysis")
    assert _categories(db) == {**expected, "lohn": "Werbungskosten", "spende": "Keine"}
