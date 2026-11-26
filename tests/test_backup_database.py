import sqlite3

import pytest

from scripts.backup_database import backup, restore, verify


def test_online_backup_is_verified_and_restorable(tmp_path):
    live = tmp_path / "live.sqlite"
    saved = tmp_path / "backups" / "saved.sqlite"
    with sqlite3.connect(live) as db:
        db.execute("CREATE TABLE records(value TEXT)")
        db.execute("INSERT INTO records VALUES('before')")
    assert backup(live, saved) == saved.resolve()
    assert verify(saved)
    with sqlite3.connect(live) as db:
        db.execute("UPDATE records SET value='after'")
    restore(saved, live)
    with sqlite3.connect(live) as db:
        assert db.execute("SELECT value FROM records").fetchone()[0] == "before"
    assert list(tmp_path.glob("live.sqlite.pre-restore-*"))


def test_backup_refuses_same_source_and_destination(tmp_path):
    database = tmp_path / "live.sqlite"
    sqlite3.connect(database).close()
    with pytest.raises(ValueError, match="must differ"):
        backup(database, database)
