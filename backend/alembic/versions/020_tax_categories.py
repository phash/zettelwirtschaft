"""Lohnabrechnungen sind Einkuenfte, keine Werbungskosten (#20, keine Schemaaenderung).

Die KI ordnete Lohnabrechnungen bisher den Werbungskosten zu — das Bruttogehalt
zaehlte damit als Ausgabe in der Steueruebersicht. Vom Benutzer gesetzte
Steuerkategorien (AuditLog UPDATED) bleiben unveraendert. Idempotent.

Revision ID: 020_tax_categories
Revises: 019_reanalysis
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa

revision = "020_tax_categories"
down_revision = "019_reanalysis"
branch_labels = None
depends_on = None

_NEW_CATEGORIES = (
    "Kapitalertraege", "Betriebsausgaben", "Vermietung", "Spenden", "Kinderbetreuung", "Energetische_Sanierung",
)


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("documents"):
        return
    sql = (
        "UPDATE documents SET tax_category = 'Einkuenfte' "
        "WHERE document_type = 'LOHNABRECHNUNG' AND tax_category = 'Werbungskosten'"
    )
    if insp.has_table("audit_log"):
        sql += (
            " AND id NOT IN (SELECT document_id FROM audit_log WHERE document_id IS NOT NULL "
            "AND action = 'UPDATED' AND details LIKE '%\"tax_category\"%')"
        )
    bind.execute(sa.text(sql))


def downgrade() -> None:
    # Aeltere Versionen koennen Dokumente mit unbekannter Kategorie nicht laden.
    bind = op.get_bind()
    bind.execute(sa.text("UPDATE documents SET tax_category = 'Werbungskosten' WHERE tax_category = 'Einkuenfte'"))
    for category in _NEW_CATEGORIES:
        bind.execute(sa.text("UPDATE documents SET tax_category = 'Keine' WHERE tax_category = :c"), {"c": category})
