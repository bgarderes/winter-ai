"""Turn the training log (Google Sheets > File > Download > Microsoft Excel) into notes.csv for parse_notes.py.
No AI here: plain code is better whenever the rules are clear.

Run:  python sheet_to_notes.py "Baptiste Training Log.xlsx" --start 2026-08-24 --end 2026-10-06"""

import argparse
import csv
from datetime import date, datetime, time, timedelta
from pathlib import Path

import openpyxl

NOTES_FILE = Path(__file__).parent / "notes.csv"


def cell_text(value) -> str:
    """Excel stores a pace typed as 7:22 as the clock time 7:22 AM. Turn it back into '7:22'."""
    if value is None:
        return ""
    if isinstance(value, timedelta):  # times past 24:00, such as an 8k in 24:30
        total = int(value.total_seconds())
        value = f"{total // 3600}:{total % 3600 // 60:02d}" + (f":{total % 60:02d}" if total % 60 else "")
    elif isinstance(value, time):
        value = f"{value.hour}:{value.minute:02d}" + (f":{value.second:02d}" if value.second else "")
    elif isinstance(value, float):
        value = f"{value:g}"  # 8.0 -> 8
    return " ".join(str(value).split())


def read_week(sheet) -> list[tuple[date, str]]:
    """Return (date, note) for each logged day, or [] if the tab isn't in the coach log / athlete log format."""
    rows = [list(row[:11]) for row in sheet.iter_rows(values_only=True)]
    first_cells = [row[0] for row in rows]
    if "COACH LOG" not in first_cells or "ATHLETE LOG" not in first_cells:
        return []
    coach_start = first_cells.index("COACH LOG") + 2  # skip the title and the header row
    athlete_start = first_cells.index("ATHLETE LOG") + 2

    week = []
    for i in range(7):
        plan, done = rows[coach_start + i], rows[athlete_start + i]
        # Dates come from the coach block: some tabs were copied and still have old dates in the athlete block.
        if not isinstance(plan[0], datetime):
            continue
        volume, feelings, comments = cell_text(done[2]), cell_text(done[9]), cell_text(done[10])
        if volume in ("", "0") and not feelings and not comments:
            continue  # nothing logged

        parts = {
            "Plan": " - ".join(cell_text(p) for p in plan[1:3] if p),
            "Completed": cell_text(done[1]),
            "Volume": volume,
            "Pace/splits": cell_text(done[3]),
            "RPE": cell_text(done[4]),
            "Sleep (h)": cell_text(done[5]),
            "Soreness": cell_text(done[6]),
            "Notes": feelings,
            "Comments": comments,
        }
        week.append((plan[0].date(), " | ".join(f"{name}: {text}" for name, text in parts.items() if text)))
    return week


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract daily notes from the training log spreadsheet")
    parser.add_argument("xlsx", type=Path)
    parser.add_argument("--start", type=date.fromisoformat, required=True, help="first day, YYYY-MM-DD")
    parser.add_argument("--end", type=date.fromisoformat, default=date.today(), help="last day (default: today)")
    args = parser.parse_args()

    # data_only=True reads calculated values instead of formulas
    workbook = openpyxl.load_workbook(args.xlsx, data_only=True)
    notes = sorted(
        (day, note)
        for sheet in workbook
        for day, note in read_week(sheet)
        if args.start <= day <= args.end
    )
    with NOTES_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "note"])
        writer.writerows((day.isoformat(), note) for day, note in notes)
    print(f"Wrote {len(notes)} notes to {NOTES_FILE.name}")


if __name__ == "__main__":
    main()
