# Day 2: Training log parser

Turns messy run notes ("10 mi easy ~6:50s, legs heavy, Normatec after") into validated rows in `training_log.csv`:
distance, pace, splits, type, RPE, recovery and notes. It also reads a real training log exported from Google Sheets.

**Concepts:** structured outputs, JSON schemas, Pydantic validation, few-shot examples, handling ambiguous input.

## Setup (PowerShell, from the repo root)

```powershell
cd day02-training-log-parser
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Your API key goes in `.env` at the repo root: `ANTHROPIC_API_KEY=...` (see `.env.example`).

## Run

Free tests first (no API calls):

```powershell
python -m unittest -v
```

One note (saved under today's date, or add `--date 2026-12-20`):

```powershell
python parse_notes.py "10 mi easy ~6:50s, legs heavy, Normatec after"
```

Tricky made-up notes, to see how it handles bad input:

```powershell
python parse_notes.py --file sample_notes.csv
```

Delete the practice log before you import real notes, so fake miles don't get mixed in:

```powershell
Remove-Item training_log.csv
```

## Stretch: real notes and a weekly summary

In Google Sheets: **File > Download > Microsoft Excel (.xlsx)**, and move the file into this folder. Then:

```powershell
python sheet_to_notes.py "Baptiste Training Log.xlsx" --start 2026-08-24 --end 2026-10-06
```

```powershell
python parse_notes.py --file notes.csv
```

```powershell
python weekly_summary.py
```

Both scripts that call Claude use Haiku 5.5 by default, the cheapest model. If it misreads notes, add `--model claude-opus-5-6` to compare.

## Fill the log from Garmin

`fill_log.py` reads your runs and sleep from Garmin Connect and fills four columns of the Google Sheet: completed, total volume,
pace/splits and hours slept. It shows every change and asks before writing. It only fills empty cells unless you add `--overwrite`.

### Google setup (once)

A script can't click "Sign in with Google", so it uses a *service account*: a robot Google user with its own email and key file.

1. Go to https://console.cloud.google.com and create a project.
2. Search for **Google Sheets API** and click **Enable**.
3. Go to **IAM & Admin > Service Accounts > Create service account**. Any name works; skip the optional steps.
4. Open the new account, then **Keys > Add key > Create new key > JSON**. A file downloads. Treat it like a password.
5. Move it out of the repo, to the place the `gspread` library looks (change the first path to your file's name):

   ```powershell
   New-Item -ItemType Directory -Force "$env:APPDATA\gspread"
   ```
   ```powershell
   Move-Item "$HOME\Downloads\your-key-file.json" "$env:APPDATA\gspread\service_account.json"
   ```
6. In the Google Sheet, click **Share** and add the robot's email (`client_email` in the key file) as **Editor**.
7. Add the sheet's ID to `.env` at the repo root. It is the long part of the sheet's URL between `/d/` and `/edit`:
   `TRAINING_SHEET_ID=...`

### Run

```powershell
python fill_log.py
```

That covers the last 7 days. For other days: `python fill_log.py --start 2026-12-14 --end 2026-12-20`.
The first run asks for your Garmin email and password. The password is not saved, only a login session in `~\.garminconnect`.

### Run it every Saturday night

After you have run `fill_log.py` by hand once and logged in to Garmin, schedule it (run this in the project folder):

```powershell
.\schedule_saturday.ps1
```

Windows then runs `python fill_log.py --auto` every Saturday at 9 PM. It fills Monday to Saturday **without asking**, but still only
touches empty cells. If the computer is off or asleep, it runs when you next use it. What it did is saved in `auto_log.txt`.

Try it now without waiting for Saturday (this writes to the sheet):

```powershell
Start-ScheduledTask -TaskName "Fill training log"
```

Turn it off:

```powershell
Unregister-ScheduledTask -TaskName "Fill training log"
```

### How it decides

- **Reps** are laps faster than 6:20 per mile and at least 20 seconds long. Change `REP_PACE` at the top of the file if needed.
- **Workout days** get rep splits, **races** get the finish time, and other days get the average pace.
- **Sundays** are always skipped, because they are off days.
- **Doubles** are added together.
- **"No"** means the coach planned a run and Garmin has none. Today is never marked "No", because the day isn't over.
- **Sleep** is rounded to match the sheet's dropdown, and counts the night before that day.

`garminconnect` is an unofficial library, so it can break when Garmin changes its website.

## How the parser works

1. `schema.py` defines a valid entry. The API uses it to force the *shape* of the reply.
2. Pydantic checks our own rules, such as RPE 0-10 and a pace between 4:00 and 12:00. If they fail, Claude gets one retry with the error message.
3. A last check asks whether the distance, pace and RPE really appear in the note, because valid is not the same as true.
4. Good entries go to `training_log.csv`. Anything doubtful is explained in the `review` column. Notes that fail twice go to `rejected.csv`.

Batch runs skip dates that are already in the log, so they are safe to repeat. If you edit a day in the sheet later, delete its row from `training_log.csv` and run again.

## Files

| File | What it does |
|---|---|
| `schema.py` | The Pydantic model: fields, types and limits |
| `parse_notes.py` | Prompt, few-shot examples, API call, retry, saving |
| `sheet_to_notes.py` | Spreadsheet to `notes.csv` (no AI) |
| `weekly_summary.py` | Python adds up the miles, Claude writes the summary |
| `fill_log.py` | Garmin to Google Sheets (no AI) |
| `schedule_saturday.ps1` | Sets up the Saturday 9 PM run in Windows Task Scheduler |
| `test_parser.py`, `test_fill_log.py` | Free tests, no logins or API calls |
| `sample_notes.csv` | Made-up notes, including confusing ones |

Your spreadsheet and all generated CSVs are gitignored, because this repo is public.
