"""Local SQLite storage.

Everything downloaded from Garmin is kept as raw JSON in the `raw` table, so no field is ever lost.
The tidy tables (daily, sleep, hrv, activities) are rebuilt from it and are handy for your own analysis
(see notebooks/analysis.ipynb).
"""

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS raw (
    kind TEXT, key TEXT, json TEXT, PRIMARY KEY (kind, key)
);
CREATE TABLE IF NOT EXISTS daily (
    day TEXT PRIMARY KEY,
    steps INTEGER, distance_m REAL, calories_total REAL, calories_active REAL,
    resting_hr INTEGER, min_hr INTEGER, max_hr INTEGER,
    stress_avg INTEGER, body_battery_max INTEGER, body_battery_min INTEGER,
    moderate_minutes INTEGER, vigorous_minutes INTEGER, floors_climbed REAL,
    wear_hours REAL
);
CREATE TABLE IF NOT EXISTS sleep (
    day TEXT PRIMARY KEY,
    start_local INTEGER, end_local INTEGER, hours REAL,
    deep_h REAL, light_h REAL, rem_h REAL, awake_h REAL,
    score INTEGER, respiration_avg REAL, spo2_avg REAL
);
CREATE TABLE IF NOT EXISTS hrv (
    day TEXT PRIMARY KEY, last_night_avg REAL, weekly_avg REAL, status TEXT
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY,
    day TEXT, start_local TEXT, type TEXT, name TEXT,
    duration_min REAL, distance_km REAL, calories REAL,
    avg_hr REAL, max_hr REAL, pace_min_km REAL,
    elevation_gain_m REAL, aerobic_te REAL, anaerobic_te REAL,
    vo2max REAL, cadence REAL, training_load REAL
);
"""

# Older Portuguese version of this project -> current names
_OLD_KINDS = {"stats": "stats", "sono": "sleep", "hrv": "hrv", "atividade": "activity", "ciclo": "cycle"}
_OLD_TABLES = ["bruto", "diario", "sono", "atividades"]


def connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    _migrate(con)
    con.executescript(SCHEMA)
    return con


def _migrate(con):
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "bruto" not in tables:
        return
    print("Upgrading database to the new format (one time only)...")
    con.executescript(SCHEMA)
    for kind, key, js in con.execute("SELECT tipo, chave, json FROM bruto").fetchall():
        con.execute("INSERT OR REPLACE INTO raw VALUES (?,?,?)", (_OLD_KINDS.get(kind, kind), key, js))
    hrv_cols = {r[1] for r in con.execute("PRAGMA table_info(hrv)")}
    drop = _OLD_TABLES + (["hrv"] if "media_noite" in hrv_cols else [])
    for t in drop:
        con.execute(f"DROP TABLE IF EXISTS {t}")
    con.executescript(SCHEMA)
    rebuild_tables(con)
    con.commit()


def save_raw(con, kind, key, data):
    con.execute("INSERT OR REPLACE INTO raw VALUES (?,?,?)", (kind, key, json.dumps(data, ensure_ascii=False)))


def load_raw(con, kind):
    return {k: json.loads(j) for k, j in con.execute("SELECT key, json FROM raw WHERE kind=?", (kind,))}


def _h(seconds):
    return round(seconds / 3600, 2) if seconds else None


def wear_hours(stats):
    """Hours the watch actually measured you (awake + asleep)."""
    return round(((stats.get("measurableAwakeDuration") or 0) + (stats.get("measurableAsleepDuration") or 0)) / 3600, 1)


def rebuild_tables(con):
    """Recreate the tidy tables from the raw JSON."""
    for t in ("daily", "sleep", "hrv", "activities"):
        con.execute(f"DELETE FROM {t}")
    for day, s in load_raw(con, "stats").items():
        con.execute(
            "INSERT INTO daily VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                day, s.get("totalSteps"), s.get("totalDistanceMeters"), s.get("totalKilocalories"),
                s.get("activeKilocalories"), s.get("restingHeartRate"), s.get("minHeartRate"),
                s.get("maxHeartRate"), s.get("averageStressLevel"), s.get("bodyBatteryHighestValue"),
                s.get("bodyBatteryLowestValue"), s.get("moderateIntensityMinutes"),
                s.get("vigorousIntensityMinutes"), s.get("floorsAscended"), wear_hours(s),
            ),
        )
    for day, sl in load_raw(con, "sleep").items():
        d = sl.get("dailySleepDTO") or {}
        if not d.get("sleepTimeSeconds"):
            continue
        score = ((d.get("sleepScores") or {}).get("overall") or {}).get("value")
        con.execute(
            "INSERT INTO sleep VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                day, d.get("sleepStartTimestampLocal"), d.get("sleepEndTimestampLocal"),
                _h(d.get("sleepTimeSeconds")), _h(d.get("deepSleepSeconds")), _h(d.get("lightSleepSeconds")),
                _h(d.get("remSleepSeconds")), _h(d.get("awakeSleepSeconds")), score,
                d.get("averageRespirationValue"), d.get("averageSpO2Value"),
            ),
        )
    for day, h in load_raw(con, "hrv").items():
        s = (h or {}).get("hrvSummary") or {}
        if s:
            con.execute("INSERT INTO hrv VALUES (?,?,?,?)", (day, s.get("lastNightAvg"), s.get("weeklyAvg"), s.get("status")))
    for key, a in load_raw(con, "activity").items():
        km = (a.get("distance") or 0) / 1000
        mins = (a.get("duration") or 0) / 60
        con.execute(
            "INSERT OR REPLACE INTO activities VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                a.get("activityId"), (a.get("startTimeLocal") or "")[:10], a.get("startTimeLocal"),
                (a.get("activityType") or {}).get("typeKey"), a.get("activityName"),
                round(mins, 2), round(km, 3), a.get("calories"), a.get("averageHR"), a.get("maxHR"),
                round(mins / km, 2) if km > 0.1 else None, a.get("elevationGain"),
                a.get("aerobicTrainingEffect"), a.get("anaerobicTrainingEffect"),
                a.get("vO2MaxValue"), a.get("averageRunningCadenceInStepsPerMinute"), a.get("activityTrainingLoad"),
            ),
        )
    con.commit()
