"""Gespeicherte Dateipfade an den aktuellen Datenordner anpassen.

Die Datenbank speichert volle Pfade (Docker: ``data/archive/...`` relativ zum
Arbeitsverzeichnis, Native: ``C:\\Users\\...\\data\\archive\\...``). Nach dem
Umzug Docker -> Native oder einem Restore in einen anderen Datenordner zeigen sie
ins Leere: keine Vorschau, "Datei fehlt" im Steuerpaket, Aufteilen abgelehnt.

Beim Start wird jeder Pfad ausserhalb des konfigurierten Ordners auf diesen
umgeschrieben — aber nur, wenn die Datei dort wirklich liegt.
"""

import asyncio
import logging
from pathlib import Path, PureWindowsPath

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.models.document import Document
from app.models.processing_job import ProcessingJob
from app.models.split_batch import SplitBatch

logger = logging.getLogger(__name__)


def rebased_path(stored: str, root: Path) -> Path | None:
    """Neuer Pfad unter ``root``, oder ``None`` (Pfad stimmt schon / Datei nicht gefunden).

    Zerlegt wird mit Windows-Regeln: die verstehen ``\\`` und ``/``.
    """
    if Path(stored).is_relative_to(root):
        return None
    parts = PureWindowsPath(stored).parts
    if ".." in parts:
        return None
    # Von hinten: ein Unterordner kann wie der Datenordner heissen ("archive").
    for index in range(len(parts) - 2, -1, -1):
        if parts[index].lower() == root.name.lower():
            candidate = root.joinpath(*parts[index + 1:])
            if candidate.is_file():
                return candidate
    return None


async def rebase_stored_paths(session_factory: async_sessionmaker[AsyncSession], settings: Settings) -> int:
    """Passt Dokument-, Vorschau-, Job- und Stapelpfade an. Gibt die Anzahl zurueck."""
    uploads, split = Path(settings.UPLOAD_DIR), settings.split_dir
    targets = (
        (Document, Document.file_path, (Path(settings.ARCHIVE_DIR),)),
        (Document, Document.thumbnail_path, (Path(settings.THUMBNAIL_DIR),)),
        (ProcessingJob, ProcessingJob.file_path, (uploads, split)),
        (SplitBatch, SplitBatch.file_path, (split,)),
    )
    changed = 0
    async with session_factory() as session:
        for model, column, roots in targets:
            rows = (await session.execute(select(model.id, column).where(column.is_not(None)))).all()

            def find(rows=rows, roots=roots) -> list[tuple[str, str]]:
                moved = []
                for row_id, stored in rows:
                    if any(Path(stored).is_relative_to(root) for root in roots):
                        continue
                    new = next((p for root in roots if (p := rebased_path(stored, root))), None)
                    if new is not None:
                        moved.append((row_id, str(new)))
                return moved

            for row_id, new in await asyncio.to_thread(find):
                await session.execute(
                    update(model).where(model.id == row_id).values({column.key: new})
                )
                changed += 1
        await session.commit()
    if changed:
        logger.info("%d gespeicherte Dateipfade an den Datenordner angepasst", changed)
    return changed
