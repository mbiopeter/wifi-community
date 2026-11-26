"""Create and verify an online SQLite backup, or restore a verified backup."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3


def verify(path):
    with sqlite3.connect(f"file:{Path(path).resolve().as_posix()}?mode=ro", uri=True) as db:
        return db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def backup(source, destination):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    if source == destination:
        raise ValueError("Backup path must differ from the live database")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source, timeout=30) as live, sqlite3.connect(destination) as copy:
        live.backup(copy)
    if not verify(destination):
        destination.unlink(missing_ok=True)
        raise RuntimeError("Backup failed SQLite integrity_check")
    return destination


def restore(source, destination):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    if not verify(source):
        raise RuntimeError("Refusing to restore a backup that fails SQLite integrity_check")
    if destination.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup(destination, destination.with_name(f"{destination.name}.pre-restore-{stamp}"))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source) as saved, sqlite3.connect(destination) as live:
        saved.backup(live)
    if not verify(destination):
        raise RuntimeError("Restored database failed SQLite integrity_check")
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=os.getenv("DATABASE_PATH", "database/wifi.db"))
    parser.add_argument("--backup-dir", default=os.getenv("DATABASE_BACKUP_DIR", "database/backups"))
    parser.add_argument("--restore", help="Verified backup path to restore")
    args = parser.parse_args()
    source = Path(args.source)
    if args.restore:
        result = restore(args.restore, source)
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        result = backup(source, Path(args.backup_dir) / f"wifi-{stamp}.sqlite")
    print(f"Database operation completed: {result}")


if __name__ == "__main__":
    main()
