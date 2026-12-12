# Garmin dashboard

**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

Download your own Garmin Connect data to your computer and explore it in a visual dashboard: sleep, recovery, running, a year in review, patterns found in your history, and (optionally) how your menstrual cycle affects your training.

Everything runs on your computer. Your data are never uploaded anywhere.

![Summary view, built from simulated data](docs/screenshots/summary.png)

> The screenshots use **simulated data** (`--demo`), not a real person's.

## What you get

| View | What it shows |
|---|---|
| **Summary** | Sleep, HRV, resting heart rate, steps and training for the last 7, 30, 90 or 365 days, with a short written reading of the period. |
| **Discoveries** | Patterns in your whole history: running efficiency, VO2 max, 5 km records, heart-rate zones, worst nights of the week, evening training and sleep, consistency, best time of day to run. |
| **Running** | Records, kilometers per month, pace, efficiency (meters per heartbeat), heart-rate zones and cadence. |
| **Your year** | Best months, a month-by-month heat table, milestones and weekly training load. |
| **Cycle** | How energy, HRV, sleep and training change before and during your period, using the cycle data from Garmin Connect. Shown only when `sex` is `female`. |

Hover over any chart to see the details. Every chart explains how to read it.

| Discoveries | Running | Cycle |
|---|---|---|
| ![](docs/screenshots/discoveries.png) | ![](docs/screenshots/running.png) | ![](docs/screenshots/cycle.png) |

## Before you start

- **Python 3.10 or newer.** Check with `python3 --version`. Download it from [python.org](https://www.python.org/downloads/) if needed.
- **A Garmin Connect account** with a watch that has been syncing to it.

> **Why not the official Garmin API?** The [Garmin Connect Developer Program](https://developer.garmin.com/gc-developer-program/) is only for approved companies. This project uses [`garminconnect`](https://github.com/cyberjunky/python-garminconnect), an unofficial library that signs in with your own account, the same way the Garmin Connect website does. It is not affiliated with or endorsed by Garmin, and it may stop working if Garmin changes its website.

## Step by step

### 1. Download the project and install it

```bash
git clone https://github.com/Anita-Zaccariotti/garmin-dashboard.git
cd garmin-dashboard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\python` instead of `.venv/bin/...` in every command.

### 2. Try it with simulated data (optional)

```bash
.venv/bin/python build_dashboard.py --demo
```

This creates `dashboard-demo.html` with a year of made-up data and opens it in your browser. No Garmin account needed.

### 3. Download your data

```bash
.venv/bin/python sync.py --days 365
```

- The first time, it asks for your Garmin Connect **e-mail**, **password** and, if you use two-step verification, the **code**. The password is typed in your terminal and never saved: only a session token is kept, in `~/.garminconnect` on your computer.
- It downloads, day by day: the daily summary (steps, heart rate, stress, Body Battery), sleep, HRV, activities and, if you use cycle tracking in Garmin Connect, your period dates.
- A full year takes a few minutes. The script waits a little between requests so that Garmin does not block it.
- Everything is saved in `garmin.db`, a SQLite file in this folder.
- At the end it builds the dashboard and opens it.

Next time, run it without `--days`. It continues from the last day downloaded:

```bash
.venv/bin/python sync.py
```

### 4. Open the dashboard

The sync opens it for you. To build it again without downloading:

```bash
.venv/bin/python build_dashboard.py
```

It creates `dashboard.html`, a single file you can open in any browser, even offline (only the fonts come from the internet).

## Personalize it

Copy `config.example.json` to `config.json` and edit it:

```bash
cp config.example.json config.json
```

| Option | Values | What it does |
|---|---|---|
| `language` | `en`, `pt-BR`, `es` | Language of the dashboard. |
| `sex` | `female`, `male` | `female` shows the Cycle view and downloads cycle data. `male` hides it, skips the cycle download and uses masculine wording in Portuguese and Spanish. |
| `cycle_view` | `true`, `false` | Turn the Cycle view off even when `sex` is `female`. |
| `cycle_note` | `regular`, `irregular` | `irregular` (for example with an IUD or other contraception) changes how the Cycle view explains its analysis. |
| `theme` | `matcha`, `ocean`, `graphite`, `mono`, `night` | Color theme. `mono` is black, white and grey; `night` is dark. |
| `colors` | `{"primary": "#2F6F4F", ...}` | Change any color of the theme. |
| `fonts` | `{"display": "Fraunces", "body": "DM Sans"}` | Any [Google Fonts](https://fonts.google.com) family. |
| `views` | `["summary", "discoveries", "running", "year", "cycle"]` | Which views appear and in what order. The first one opens by default. |
| `default_period` | `7`, `30`, `90`, `365` | Period selected when the Summary opens. |
| `title` | text or `null` | Your own title for the sidebar. |

You can also try options for a single build without editing the file:

```bash
.venv/bin/python build_dashboard.py --lang es --theme night
```

```bash
.venv/bin/python build_dashboard.py --demo --sex male --theme ocean
```

![The night theme](docs/screenshots/theme-night.png)

### The menstrual cycle view

The Cycle view uses the period dates you log in the **Garmin Connect app** (cycle tracking, under Women's health). `sync.py` downloads them together with the rest of your data. At least 3 periods are needed.

Each period is lined up by its first day. The view compares the 5 days before, the light-flow days (first and last ones) and the heavy-flow days (middle ones) with the rest of the month.

## Analyze the data yourself

All data are in `garmin.db` (SQLite). Open `notebooks/analysis.ipynb` in Jupyter or VS Code for ready-made examples with pandas:

```bash
.venv/bin/jupyter lab notebooks/analysis.ipynb
```

| Table | One row per | Main columns |
|---|---|---|
| `daily` | day | steps, distance_m, calories_active, resting_hr, stress_avg, body_battery_max, body_battery_min, moderate_minutes, vigorous_minutes, wear_hours |
| `sleep` | night | start_local, end_local, hours, deep_h, light_h, rem_h, awake_h, score |
| `hrv` | night | last_night_avg, weekly_avg, status |
| `activities` | activity | start_local, type, name, duration_min, distance_km, avg_hr, pace_min_km, vo2max, cadence, training_load |
| `raw` | day or activity | the full JSON returned by Garmin (`kind` = stats, sleep, hrv, activity, cycle) |

## How some numbers are calculated

- **Days without the watch.** A day with less than 12 hours measured by the watch counts as "not worn" and is left out of step averages. These days are grey in the calendar.
- **Running efficiency** = speed ÷ heart rate, in meters per heartbeat, outdoor runs only. It rises when the same effort takes you further.
- **Incomplete months** (the first month of the sync and the current month) are marked with `*`, and their totals are not compared with full months.
- **Discoveries** are associations in your own data, not medical advice. Each card says how many days or activities support it.

## Add a language

1. Copy `dashboard/i18n/en.json` to a new file, for example `dashboard/i18n/fr.json`.
2. Translate the values, keeping the keys and the `{placeholders}`. For words that change with gender, write `[[feminine|masculine]]`.
3. Set `"language": "fr"` in `config.json`.

Pull requests with new languages are welcome.

## Project files

```
sync.py              downloads your data from Garmin Connect into garmin.db
build_dashboard.py   builds dashboard.html from garmin.db
db.py                database tables
demo_data.py         simulated data for --demo
config.example.json  personalization options (copy it to config.json)
dashboard/
  template.html      the dashboard (HTML, CSS and charts in plain JavaScript)
  i18n/              translations
notebooks/
  analysis.ipynb     examples to analyze the data with pandas
```

Your personal files (`garmin.db`, `dashboard.html`, `config.json`) are in `.gitignore`, so they are never committed by accident.

## Troubleshooting

- **"Login failed" or "429 Too Many Requests".** Garmin limits sign-ins. Wait an hour and try again. If it keeps failing, delete the `~/.garminconnect` folder and sign in again.
- **The download is slow.** That is expected: one request per day and per data type, with a short pause between them.
- **Some charts are empty.** Your watch may not record that metric (for example HRV or Body Battery on older models).

## License

[MIT](LICENSE). Garmin, Garmin Connect and Body Battery are trademarks of Garmin Ltd. This project is not affiliated with Garmin.
