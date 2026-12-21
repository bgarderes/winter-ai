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

## How it works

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
| `test_parser.py` | Free tests showing which bad data gets blocked |
| `sample_notes.csv` | Made-up notes, including confusing ones |

Your spreadsheet and all generated CSVs are gitignored, because this repo is public.
