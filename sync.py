"""Download your Garmin Connect data into a local SQLite database (garmin.db), then build the dashboard.

Usage:
    .venv/bin/python sync.py             # last 30 days, or since the last sync
    .venv/bin/python sync.py --days 365  # the last year

The first time it asks for your Garmin Connect e-mail and password (and MFA code, if you use one).
Your password is never stored: only session tokens, in ~/.garminconnect (valid for about a year).
"""

import argparse
import getpass
import time
from datetime import date, timedelta
from pathlib import Path

from garminconnect import Garmin

import db

HERE = Path(__file__).parent
DB_PATH = HERE / "garmin.db"
TOKENS = Path.home() / ".garminconnect"


def login() -> Garmin:
    TOKENS.mkdir(mode=0o700, exist_ok=True)
    try:
        api = Garmin()
        api.login(str(TOKENS))
        print("Resumed saved session.")
        return api
    except Exception:
        pass
    email = input("Garmin Connect e-mail: ").strip()
    password = getpass.getpass("Password (hidden while you type): ")
    api = Garmin(email=email, password=password, prompt_mfa=lambda: input("MFA code: ").strip())
    api.login(str(TOKENS))  # logs in and stores the session tokens in that folder
    print(f"Logged in. Session saved in {TOKENS}.")
    return api


def last_synced_day(con):
    r = con.execute("SELECT MAX(key) FROM raw WHERE kind='stats'").fetchone()[0]
    return date.fromisoformat(r) if r else None


def sync_day(api, con, d: date):
    day = d.isoformat()
    db.save_raw(con, "stats", day, api.get_stats(day) or {})
    db.save_raw(con, "sleep", day, api.get_sleep_data(day) or {})
    try:
        hrv = api.get_hrv_data(day) or {}
    except Exception:
        hrv = {}
    db.save_raw(con, "hrv", day, hrv)


def sync_activities(api, con, start: date, end: date):
    acts = api.get_activities_by_date(start.isoformat(), end.isoformat()) or []
    for a in acts:
        db.save_raw(con, "activity", str(a.get("activityId")), a)
    print(f"{len(acts)} activities synced.")


def sync_cycle(api, con, days=365):
    """Menstrual cycle records (the API accepts at most 92 days per call)."""
    end = date.today()
    start = end - timedelta(days=days)
    n = 0
    while start <= end:
        stop = min(end, start + timedelta(days=90))
        try:
            r = api.get_menstrual_calendar_data(start.isoformat(), stop.isoformat()) or {}
        except Exception as e:
            print(f"Cycle: could not read {start} to {stop}: {e}")
            r = {}
        for c in r.get("cycleSummaries") or []:
            if not c.get("predictedCycle"):
                db.save_raw(con, "cycle", c["startDate"], c)
                n += 1
        start = stop + timedelta(days=1)
    print(f"Cycle: {n} records read from Garmin.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--days", type=int, default=30, help="how many days back to download")
    p.add_argument("--no-open", action="store_true", help="do not open the dashboard at the end")
    args = p.parse_args()

    import build_dashboard  # reads config.json

    cfg = build_dashboard.load_config()
    api = login()
    con = db.connect(DB_PATH)

    today = date.today()
    start = today - timedelta(days=args.days - 1)
    last = last_synced_day(con)
    if last and last > start:
        start = last  # redo the last day, it may have been incomplete

    total = (today - start).days + 1
    for i in range(total):
        d = start + timedelta(days=i)
        try:
            sync_day(api, con, d)
            con.commit()
            print(f"[{i + 1}/{total}] {d} ok")
        except Exception as e:
            print(f"[{i + 1}/{total}] {d} error: {e}")
        time.sleep(0.5)  # be gentle with Garmin's servers

    sync_activities(api, con, start, today)
    if build_dashboard.cycle_enabled(cfg):
        sync_cycle(api, con)
    db.rebuild_tables(con)
    con.close()
    print(f"Done. Data in {DB_PATH}")

    build_dashboard.build(open_browser=not args.no_open)


if __name__ == "__main__":
    main()
