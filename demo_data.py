"""Generate a year of SIMULATED Garmin-like data, so you can try the dashboard without a Garmin account.

Usage:
    .venv/bin/python build_dashboard.py --demo

The numbers are invented (a person who starts running and slowly gets fitter). The dashboard built
from them shows a "demo data" banner.
"""

import math
import random
from datetime import date, datetime, timedelta, timezone

import db


def _ms(dt: datetime) -> int:
    """Garmin 'Local' timestamps: local wall-clock time stored as if it were UTC."""
    return int(dt.replace(tzinfo=timezone.utc).timestamp() * 1000)


def generate(path, days=365, seed=7, with_cycle=True):
    rnd = random.Random(seed)
    con = db.connect(path)
    con.execute("DELETE FROM raw")
    end = date.today()
    start = end - timedelta(days=days - 1)
    act_id = 10_000
    period_starts, d = [], start + timedelta(days=rnd.randint(3, 20))
    while d <= end:
        period_starts.append(d)
        d += timedelta(days=rnd.randint(26, 33))

    for i in range(days):
        day = start + timedelta(days=i)
        k = i / days  # 0 -> 1 over the year: fitness slowly improves
        dow = day.weekday()
        weekend = dow >= 5
        worn = rnd.random() > 0.015
        before_period = any(0 < (p - day).days <= 5 for p in period_starts)

        # ---- training plan: 3-5 sessions a week ----
        acts = []
        plan = {0: "running", 1: "strength_training", 2: "running", 3: "indoor_cycling", 5: "running", 6: "yoga"}
        kind = plan.get(dow)
        if kind and rnd.random() < (0.55 if before_period else 0.8):
            hour = rnd.choice([6, 7, 7, 8, 12, 18, 19])
            if kind == "running":
                long_run = dow == 5
                km = (8 + 10 * k + rnd.uniform(-1, 3)) if long_run else rnd.uniform(4.5, 7.5 + 2 * k)
                pace = 7.1 - 1.2 * k + rnd.uniform(-0.25, 0.35) + (0.25 if long_run else 0)  # min/km
                hr = 162 - 6 * k + rnd.uniform(-5, 5)
                mins = km * pace
                z = [0.04, 0.12, 0.30, 0.40, 0.14]
                acts.append(dict(kind="running", km=km, mins=mins, hr=hr, hour=hour, zones=z,
                                 vo2=round(43 + 6 * k + rnd.uniform(-0.6, 0.6)),
                                 cad=150 + 9 * k + rnd.uniform(-3, 3), label=rnd.choice(["AEROBIC_BASE", "TEMPO", "TEMPO", "LACTATE_THRESHOLD"]),
                                 f1k=(pace - 0.6) * 60, f5k=(pace - 0.25) * 300 if km >= 5 else None))
            else:
                mins = {"strength_training": 50, "indoor_cycling": 45, "yoga": 40}[kind] + rnd.uniform(-8, 10)
                acts.append(dict(kind=kind, km=0, mins=mins, hr=105 + rnd.uniform(-10, 15), hour=hour))
        load = sum(a["mins"] * (2.2 if a["kind"] == "running" else 1.0) for a in acts)

        # ---- body signals ----
        rhr = round(57 - 5 * k + rnd.uniform(-1.5, 1.5) + (1.2 if before_period else 0))
        hrv = round(44 + 10 * k + rnd.gauss(0, 4) - (2 if before_period else 0) - (3 if weekend else 0))
        sleep_h = max(4.5, rnd.gauss(7.5 if not weekend else 7.1, 0.6))
        score = max(35, min(97, round(60 + (sleep_h - 6) * 9 + rnd.gauss(0, 6) - (6 if weekend else 0))))
        bed = 23.2 + rnd.gauss(0, 0.5) + (0.8 if dow in (4, 5) else 0)
        bed_dt = datetime(day.year, day.month, day.day) - timedelta(days=1) + timedelta(hours=bed)
        wake_dt = bed_dt + timedelta(hours=sleep_h + 0.3)
        steps = int(max(800, rnd.gauss(6500 + 3000 * k, 2500))) + int(sum(a["km"] for a in acts) * 1350)
        bb_max = max(20, min(100, round(55 + score * 0.4 + rnd.gauss(0, 6) - (5 if before_period else 0))))
        stress = max(12, min(60, round(rnd.gauss(29 - 4 * k, 5) + (3 if before_period else 0))))

        dkey = day.isoformat()
        awake_s = (24 - sleep_h) * 3600 if worn else 0
        db.save_raw(con, "stats", dkey, {
            "calendarDate": dkey, "totalSteps": steps if worn else 0, "totalDistanceMeters": steps * 0.75 if worn else 0,
            "totalKilocalories": 1700 + load * 6, "activeKilocalories": 300 + load * 6,
            "restingHeartRate": rhr if worn else None, "minHeartRate": rhr - 3, "maxHeartRate": 120 + (40 if acts else 0),
            "averageStressLevel": stress if worn else None, "bodyBatteryHighestValue": bb_max if worn else None,
            "bodyBatteryLowestValue": max(5, bb_max - rnd.randint(35, 70)) if worn else None,
            "bodyBatteryAtWakeTime": bb_max if worn else None,
            "moderateIntensityMinutes": int(load * 0.3), "vigorousIntensityMinutes": int(load * 0.15),
            "floorsAscended": rnd.uniform(0, 12), "dailyStepGoal": 8000, "intensityMinutesGoal": 150,
            "measurableAwakeDuration": awake_s, "measurableAsleepDuration": sleep_h * 3600 if worn else 0,
        })
        if worn:
            deep, rem, awake = sleep_h * rnd.uniform(0.14, 0.22), sleep_h * rnd.uniform(0.18, 0.26), rnd.uniform(0.05, 0.5)
            db.save_raw(con, "sleep", dkey, {"dailySleepDTO": {
                "sleepTimeSeconds": sleep_h * 3600, "deepSleepSeconds": deep * 3600, "remSleepSeconds": rem * 3600,
                "lightSleepSeconds": (sleep_h - deep - rem) * 3600, "awakeSleepSeconds": awake * 3600,
                "sleepStartTimestampLocal": _ms(bed_dt), "sleepEndTimestampLocal": _ms(wake_dt),
                "sleepScores": {"overall": {"value": score}}, "averageRespirationValue": 14.5,
            }})
            db.save_raw(con, "hrv", dkey, {"hrvSummary": {
                "lastNightAvg": hrv, "weeklyAvg": round(44 + 10 * k), "status": "BALANCED",
                "baseline": {"balancedLow": round(39 + 9 * k), "balancedUpper": round(55 + 10 * k)},
            }})
        for a in acts:
            act_id += 1
            begin = datetime(day.year, day.month, day.day, a["hour"], rnd.randint(0, 59))
            sec = a["mins"] * 60
            rec = {
                "activityId": act_id, "activityName": {"running": "Run", "strength_training": "Strength",
                                                       "indoor_cycling": "Indoor cycling", "yoga": "Yoga"}[a["kind"]],
                "startTimeLocal": begin.strftime("%Y-%m-%d %H:%M:%S"), "activityType": {"typeKey": a["kind"]},
                "duration": sec, "distance": a["km"] * 1000, "averageHR": round(a["hr"]), "maxHR": round(a["hr"] + 15),
                "calories": a["mins"] * 9, "aerobicTrainingEffect": round(rnd.uniform(1.5, 4), 1),
                "activityTrainingLoad": a["mins"] * (2.2 if a["kind"] == "running" else 1.0),
            }
            if a["kind"] == "running":
                rec.update({
                    "averageSpeed": a["km"] * 1000 / sec, "vO2MaxValue": a["vo2"],
                    "averageRunningCadenceInStepsPerMinute": a["cad"], "trainingEffectLabel": a["label"],
                    "fastestSplit_1000": a["f1k"], "fastestSplit_5000": a["f5k"],
                    "elevationGain": rnd.uniform(10, 80),
                    **{f"hrTimeInZone_{z + 1}": sec * a["zones"][z] for z in range(5)},
                })
            db.save_raw(con, "activity", str(act_id), rec)

    if with_cycle:
        for p in period_starts:
            if p <= end:
                db.save_raw(con, "cycle", p.isoformat(), {"startDate": p.isoformat(), "periodLength": rnd.randint(4, 7), "predictedCycle": False})
    db.rebuild_tables(con)
    con.close()
