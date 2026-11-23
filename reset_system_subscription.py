"""Development helper: reset system access to 30 days or force it to expire."""
import argparse
import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from config import Config


def main():
    parser = argparse.ArgumentParser(description="Reset system subscription countdown for development.")
    parser.add_argument("days", type=int, choices=(0, 30), help="Set remaining access to 0 or 30 days")
    args = parser.parse_args()

    now = datetime.now(ZoneInfo(Config.TIMEZONE))
    now_text = now.isoformat(timespec="seconds")
    if args.days == 30:
        paid_until = (now + timedelta(days=30)).isoformat(timespec="seconds")
        installed_at = None
    else:
        paid_until = ""
        # Ensure the configured free period cannot keep the system unlocked.
        installed_at = (now - timedelta(days=Config.SYSTEM_FREE_DAYS + 1)).isoformat(timespec="seconds")

    with sqlite3.connect(Config.DATABASE) as db:
        db.execute("PRAGMA foreign_keys=ON")
        if args.days == 30:
            db.execute("UPDATE system_subscription SET paid_until=?,updated_at=? WHERE id=1", (paid_until, now_text))
        else:
            db.execute("UPDATE system_subscription SET installed_at=?,paid_until='',updated_at=? WHERE id=1", (installed_at, now_text))
        if db.total_changes == 0:
            parser.error(f"No system subscription row found in {Config.DATABASE}")

    print(f"System subscription reset to {args.days} days remaining.")
    print(f"Database: {Config.DATABASE}")


if __name__ == "__main__":
    main()
