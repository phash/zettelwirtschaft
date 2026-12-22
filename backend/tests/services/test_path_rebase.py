"""Dateipfade nach Umzug Docker -> Native bzw. Restore in einen anderen Ordner."""

from pathlib import Path

import pytest

from app.models.document import Document
from app.services.path_rebase import rebase_stored_paths, rebased_path
from tests.factories import make_document


@pytest.mark.parametrize("stored", [
    "data/archive/privat/2025/a.pdf",
    "C:\\Users\\Alt\\data\\archive\\privat\\2025\\a.pdf",
    "/srv/archive/data/archive/privat/2025/a.pdf",
])
def test_rebased_path(tmp_path, stored):
    root = tmp_path / "neu" / "archive"
    target = root / "privat" / "2025" / "a.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"x")
    assert rebased_path(stored, root) == target


def test_unknown_or_traversing_path_stays(tmp_path):
    root = tmp_path / "archive"
    root.mkdir()
    (tmp_path / "geheim.pdf").write_bytes(b"x")
    assert rebased_path("data/archive/fehlt.pdf", root) is None
    assert rebased_path("data/archive/../geheim.pdf", root) is None


async def test_startup_updates_documents(db_session, test_session_factory, test_settings):
    archive = Path(test_settings.ARCHIVE_DIR)
    (archive / "privat").mkdir(parents=True, exist_ok=True)
    (archive / "privat" / "a.pdf").write_bytes(b"x")
    kept = str(archive / "privat" / "weg.pdf")
    moved = await make_document(db_session, file_path=f"C:\\alt\\{archive.name}\\privat\\a.pdf")
    same = await make_document(db_session, file_path=kept)
    await db_session.commit()
    assert await rebase_stored_paths(test_session_factory, test_settings) == 1
    assert await rebase_stored_paths(test_session_factory, test_settings) == 0
    async with test_session_factory() as session:
        assert (await session.get(Document, moved.id)).file_path == str(archive / "privat" / "a.pdf")
        assert (await session.get(Document, same.id)).file_path == kept
