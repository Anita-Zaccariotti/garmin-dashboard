"""Build the visual dashboard (dashboard.html) from garmin.db and open it in your browser.

Usage:
    .venv/bin/python build_dashboard.py              # build from your data and open it
    .venv/bin/python build_dashboard.py --demo       # try it with simulated data (no Garmin needed)
    .venv/bin/python build_dashboard.py --lang es --theme ocean   # override config.json for one build

Personalize it in config.json (copy config.example.json): language, theme, colors, fonts,
which views to show, and whether to include the menstrual cycle view.
"""

import argparse
import json
import sqlite3
import webbrowser
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import db

HERE = Path(__file__).parent
DB_PATH = HERE / "garmin.db"
TEMPLATE = HERE / "dashboard" / "template.html"
I18N_DIR = HERE / "dashboard" / "i18n"
OUTPUT = HERE / "dashboard.html"

DEFAULTS = {
    "language": "en",
    "sex": "female",
    "cycle_view": True,
    "cycle_note": "regular",
    "theme": "matcha",
    "colors": {},
    "fonts": {"display": "Fraunces", "body": "DM Sans"},
    "views": ["summary", "discoveries", "running", "year", "cycle"],
    "default_period": 30,
    "title": None,
}

# Each theme: page colors, a main color (primary), a contrast color (accent), a warm color (gold)
# and two 5-step ramps (light -> dark) for heatmaps and heart-rate zones.
THEMES = {
    "matcha": {
        "dark": False, "bg": "#F6F0E4", "bg2": "#FBF7EF", "surface": "#FFFDF8", "ink": "#36322C", "ink2": "#7B7468",
        "ink3": "#A9A194", "line": "#ECE4D6", "grid": "#F1EBDF",
        "primary": "#6B8A4C", "primaryDark": "#4E6A35", "primaryLight": "#E3EBD5", "primaryLight2": "#C5D4AE",
        "accent": "#D45470", "accentLight": "#F8DDE3", "accentDark": "#9C3550", "accentText": "#B23E5B", "accentSoft": "#E9A3B3",
        "gold": "#D99B3A", "goldDark": "#B07A26", "goldLight": "#ECC88E", "neutral": "#B8AA98",
        "seq": ["#EEF2E6", "#CFDDB9", "#A6BF85", "#7C9B58", "#55713A"],
        "accentRamp": ["#F6D5DC", "#EDA9B7", "#E07D93", "#C85570", "#9C3550"],
    },
    "ocean": {
        "dark": False, "bg": "#EAF1F2", "bg2": "#F3F7F8", "surface": "#FCFEFE", "ink": "#1F2D33", "ink2": "#5D6E75",
        "ink3": "#93A3A9", "line": "#DAE5E7", "grid": "#E6EEEF",
        "primary": "#2A7F86", "primaryDark": "#1C5C62", "primaryLight": "#D6ECEE", "primaryLight2": "#A6D3D7",
        "accent": "#E4694F", "accentLight": "#FADBD3", "accentDark": "#A8412D", "accentText": "#B84A33", "accentSoft": "#F2AE9F",
        "gold": "#E0A43A", "goldDark": "#B07D22", "goldLight": "#F0D08E", "neutral": "#A9B4B8",
        "seq": ["#E3F1F2", "#B5DCDF", "#7DBFC4", "#3F969D", "#1C5C62"],
        "accentRamp": ["#FBDCD4", "#F4B09F", "#EB846A", "#D35E44", "#A8412D"],
    },
    "graphite": {
        "dark": False, "bg": "#F0F0EE", "bg2": "#F7F7F5", "surface": "#FFFFFF", "ink": "#222326", "ink2": "#66686E",
        "ink3": "#9A9CA1", "line": "#E3E3E0", "grid": "#ECECEA",
        "primary": "#3D5A80", "primaryDark": "#283C57", "primaryLight": "#DDE5F0", "primaryLight2": "#AFC1D9",
        "accent": "#E07A3F", "accentLight": "#F9DFCF", "accentDark": "#A9531F", "accentText": "#B5591F", "accentSoft": "#F0B896",
        "gold": "#C9A227", "goldDark": "#9C7C14", "goldLight": "#E6D28A", "neutral": "#B0B2B6",
        "seq": ["#E6ECF4", "#BCCBE0", "#8BA6C8", "#5B7EA8", "#283C57"],
        "accentRamp": ["#FAE0D0", "#F3BB98", "#EA9563", "#D3703A", "#A9531F"],
    },
    "mono": {
        "dark": False, "bg": "#F2F2F2", "bg2": "#F7F7F7", "surface": "#FFFFFF", "ink": "#111111", "ink2": "#5E5E5E",
        "ink3": "#999999", "line": "#E2E2E2", "grid": "#EBEBEB",
        "primary": "#1A1A1A", "primaryDark": "#000000", "primaryLight": "#E8E8E8", "primaryLight2": "#BDBDBD",
        "accent": "#6E6E6E", "accentLight": "#ECECEC", "accentDark": "#2E2E2E", "accentText": "#555555", "accentSoft": "#BFBFBF",
        "gold": "#8C8C8C", "goldDark": "#3A3A3A", "goldLight": "#D2D2D2", "neutral": "#CCCCCC",
        "seq": ["#EEEEEE", "#C9C9C9", "#999999", "#5C5C5C", "#1A1A1A"],
        "accentRamp": ["#E6E6E6", "#C2C2C2", "#949494", "#5E5E5E", "#262626"],
    },
    "night": {
        "dark": True, "bg": "#15171C", "bg2": "#1A1D23", "surface": "#1F2228", "ink": "#ECEAE6", "ink2": "#A6A39D",
        "ink3": "#77756F", "line": "#2C3038", "grid": "#2A2D34",
        "primary": "#8DBF6A", "primaryDark": "#A9D68A", "primaryLight": "#2B3A25", "primaryLight2": "#4E6B3D",
        "accent": "#F27C98", "accentLight": "#4A2531", "accentDark": "#F6A3B7", "accentText": "#F6A3B7", "accentSoft": "#8A4458",
        "gold": "#E8B35A", "goldDark": "#F1C77F", "goldLight": "#6B5228", "neutral": "#5E5B56",
        "seq": ["#263024", "#3A5230", "#557A43", "#7AA85E", "#A9D68A"],
        "accentRamp": ["#4A2531", "#7A3247", "#B04764", "#E06A88", "#F6A3B7"],
    },
}


def load_config(path=HERE / "config.json"):
    cfg = json.loads(json.dumps(DEFAULTS))
    if path.exists():
        user = json.loads(path.read_text(encoding="utf-8"))
        cfg.update({k: v for k, v in user.items() if not k.startswith("_")})
    return cfg


def cycle_enabled(cfg):
    return cfg.get("sex") == "female" and cfg.get("cycle_view", True) and "cycle" in cfg.get("views", [])


def local_hour(ms):
    """Garmin 'Local' timestamps are local wall-clock time stored as if it were UTC."""
    if not ms:
        return None
    t = datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc)
    return round(t.hour + t.minute / 60, 2)


def collect(con):
    stats, sleep_raw, hrv_raw = db.load_raw(con, "stats"), db.load_raw(con, "sleep"), db.load_raw(con, "hrv")
    days = []
    for day in sorted(stats):
        s = stats[day] or {}
        wear = db.wear_hours(s)
        no_watch = wear < 12  # under 12 measured hours: watch not worn or day incomplete
        d = {
            "day": day, "wearH": wear, "noWatch": no_watch,
            "steps": None if no_watch else s.get("totalSteps"), "stepGoal": s.get("dailyStepGoal"),
            "restingHr": s.get("restingHeartRate"),
            "stress": s.get("averageStressLevel") if (s.get("averageStressLevel") or 0) > 0 else None,
            "bbMax": s.get("bodyBatteryHighestValue"), "bbMin": s.get("bodyBatteryLowestValue"),
            "bbWake": s.get("bodyBatteryAtWakeTime"),
            "intensity": (s.get("moderateIntensityMinutes") or 0) + 2 * (s.get("vigorousIntensityMinutes") or 0),
        }
        dto = (sleep_raw.get(day) or {}).get("dailySleepDTO") or {}
        if dto.get("sleepTimeSeconds"):
            h = lambda k: round((dto.get(k) or 0) / 3600, 2)
            d.update({
                "sleepH": h("sleepTimeSeconds"), "deep": h("deepSleepSeconds"), "light": h("lightSleepSeconds"),
                "rem": h("remSleepSeconds"), "awake": h("awakeSleepSeconds"),
                "sleepScore": ((dto.get("sleepScores") or {}).get("overall") or {}).get("value"),
                "bedtime": local_hour(dto.get("sleepStartTimestampLocal")),
                "wakeup": local_hour(dto.get("sleepEndTimestampLocal")),
            })
        summ = (hrv_raw.get(day) or {}).get("hrvSummary") or {}
        if summ:
            base = summ.get("baseline") or {}
            d.update({"hrv": summ.get("lastNightAvg"), "hrvLow": base.get("balancedLow"), "hrvHigh": base.get("balancedUpper")})
        days.append(d)

    acts = []
    for a in db.load_raw(con, "activity").values():
        km = (a.get("distance") or 0) / 1000
        mins = (a.get("duration") or 0) / 60
        speed, hr = a.get("averageSpeed"), a.get("averageHR")
        f1k, f5k = a.get("fastestSplit_1000"), a.get("fastestSplit_5000")
        start = a.get("startTimeLocal") or ""
        acts.append({
            "day": start[:10], "start": start, "hour": int(start[11:13] or 0) if len(start) >= 13 else 0,
            "type": (a.get("activityType") or {}).get("typeKey"), "name": a.get("activityName"),
            "min": round(mins, 2), "km": round(km, 3), "hr": hr,
            "pace": round(mins / km, 3) if km > 0.1 else None,
            "vo2": a.get("vO2MaxValue"), "cad": a.get("averageRunningCadenceInStepsPerMinute"),
            "eff": round(speed * 60 / hr, 4) if speed and hr else None,
            "f1k": f1k if f1k and f1k > 150 else None, "f5k": f5k if f5k and f5k > 900 else None,
            "zones": [a.get(f"hrTimeInZone_{z}") or 0 for z in range(1, 6)],
            "label": a.get("trainingEffectLabel"), "load": a.get("activityTrainingLoad"),
        })
    acts.sort(key=lambda a: a["start"])
    return days, acts


def collect_cycles(con, last_day, use_local=True):
    found = []
    for c in db.load_raw(con, "cycle").values():
        start = date.fromisoformat(c["startDate"])
        found.append({"start": start, "end": start + timedelta(days=(c.get("periodLength") or 5) - 1)})
    # cycle_log.json (optional, local): dates that take priority over Garmin's when they overlap
    extra = HERE / "cycle_log.json"
    if use_local and extra.exists():
        own = []
        for m in json.loads(extra.read_text(encoding="utf-8")).get("periods", []):
            own.append({"start": date.fromisoformat(m["start"]), "end": date.fromisoformat(m["end"]) if m.get("end") else None})
        found = own + [g for g in found if all(abs((g["start"] - o["start"]).days) > 10 for o in own)]
    last = date.fromisoformat(last_day) if last_day else date.today()
    out = []
    for c in sorted(found, key=lambda c: c["start"]):
        ongoing = c["end"] is None or c["end"] >= last
        out.append({"start": c["start"].isoformat(), "end": min(c["end"] or last, last).isoformat(), "ongoing": ongoing})
    return out


def load_i18n(lang):
    base = json.loads((I18N_DIR / "en.json").read_text(encoding="utf-8"))
    f = I18N_DIR / f"{lang}.json"
    if lang != "en" and f.exists():
        base.update(json.loads(f.read_text(encoding="utf-8")))
    elif lang != "en":
        print(f"No translation for '{lang}', using English. Available: {', '.join(available_languages())}")
    return base


def available_languages():
    return sorted(p.stem for p in I18N_DIR.glob("*.json"))


def build(open_browser=True, demo=False, lang=None, theme=None, sex=None, output=None):
    cfg = load_config()
    if lang:
        cfg["language"] = lang
    if theme:
        cfg["theme"] = theme
    if sex:
        cfg["sex"] = sex
    theme_vals = dict(THEMES.get(cfg["theme"], THEMES["matcha"]))
    theme_vals.update(cfg.get("colors") or {})

    if demo:
        import demo_data
        db_path = HERE / "demo.db"
        demo_data.generate(db_path, with_cycle=cycle_enabled(cfg))
        output = output or HERE / "dashboard-demo.html"
    else:
        db_path = DB_PATH
        if not db_path.exists():
            raise SystemExit("garmin.db not found. Run sync.py first, or try: build_dashboard.py --demo")
    con = db.connect(db_path)
    days, acts = collect(con)
    cycles = collect_cycles(con, days[-1]["day"] if days else None, use_local=not demo) if cycle_enabled(cfg) else []
    con.close()

    views = [v for v in cfg["views"] if v != "cycle" or cycle_enabled(cfg)]
    settings = {
        "lang": cfg["language"], "sex": cfg["sex"], "cycleNote": cfg.get("cycle_note", "regular"),
        "views": views, "period": cfg.get("default_period", 30), "title": cfg.get("title"),
        "theme": theme_vals, "demo": demo, "builtAt": datetime.now().isoformat(timespec="minutes"),
    }
    fonts = cfg.get("fonts") or DEFAULTS["fonts"]
    font_url = "https://fonts.googleapis.com/css2?" + "&".join(
        f"family={f.replace(' ', '+')}:wght@400;500;600&display=swap" for f in [fonts["display"], fonts["body"]]
    )
    html = (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("/*__DATA__*/null", json.dumps({"days": days, "activities": acts, "cycles": cycles}, ensure_ascii=False))
        .replace("/*__SETTINGS__*/null", json.dumps(settings, ensure_ascii=False))
        .replace("/*__I18N__*/null", json.dumps(load_i18n(cfg["language"]), ensure_ascii=False))
        .replace("__FONT_URL__", font_url)
        .replace("__FONT_DISPLAY__", fonts["display"])
        .replace("__FONT_BODY__", fonts["body"])
        .replace("__LANG__", cfg["language"])
    )
    out = Path(output or OUTPUT)
    out.write_text(html, encoding="utf-8")
    print(f"Dashboard built: {out}")
    if open_browser:
        webbrowser.open(out.resolve().as_uri())
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--demo", action="store_true", help="use simulated data instead of garmin.db")
    p.add_argument("--lang", help=f"language ({', '.join(available_languages())})")
    p.add_argument("--theme", choices=sorted(THEMES), help="color theme")
    p.add_argument("--sex", choices=["female", "male"], help="override config.json")
    p.add_argument("--output", help="output file")
    p.add_argument("--no-open", action="store_true", help="do not open the browser")
    a = p.parse_args()
    build(open_browser=not a.no_open, demo=a.demo, lang=a.lang, theme=a.theme, sex=a.sex, output=a.output)
