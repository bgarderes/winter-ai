"""Fill the training log in Google Sheets from Garmin: completed, total volume, pace/splits and hours slept.
It only fills empty cells, shows you everything first, and asks before it writes. No AI here: the rules are clear.
Sundays are off days and are always skipped.

Run:  python fill_log.py                       (the last 7 days)
      python fill_log.py --start 2026-12-14 --end 2026-12-20
      python fill_log.py --overwrite           (also replace cells that differ from Garmin)
      python fill_log.py --auto                (used by the Saturday task: Monday-Saturday, writes without asking)"""

import argparse
import os
from datetime import date, datetime, timedelta
from getpass import getpass

import gspread
from dotenv import load_dotenv
from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)

GARMIN_SESSION = "~/.garminconnect"  # your saved login, outside the repo
METERS_PER_MILE = 1609.344

# How we tell reps from warmup, rest and cooldown. Change these if a workout comes out wrong.
REP_PACE = 6 * 60 + 20   # laps faster than 6:20 per mile count as reps
MIN_REP_SECONDS = 20     # shorter fast laps are strides
MIN_WORKOUT_METERS = 1200  # less fast running than this isn't a workout (4x150m before a meet)
EASY_PLANS = ("Recovery", "Endurance", "Pre-Meet")  # how the coach's plan starts on non-workout days

CROSS_TRAINING = ("cycling", "biking", "elliptical", "swimming", "rowing")
COLUMNS = {"Completed": "B", "Volume": "C", "Pace/splits": "D", "Sleep": "F"}


# ---------- Garmin numbers -> text for the log ----------

def format_pace(seconds: float) -> str:
    """442 -> '7:22'"""
    minutes, secs = divmod(round(seconds), 60)
    return f"{minutes}:{secs:02d}"


def format_split(seconds: float) -> str:
    """Same style as the log: 33 for a 200, but 3:03 for a 1k."""
    return str(round(seconds)) if round(seconds) < 100 else format_pace(seconds)


def format_sleep(seconds: float) -> int | str:
    """The sheet's dropdown only allows <4, 4 to 9, or 10+."""
    hours = int(seconds / 3600 + 0.5)
    if hours < 4:
        return "<4"
    return "10+" if hours >= 10 else hours


def is_rep(lap: dict) -> bool:
    meters, seconds = lap.get("distance") or 0, lap.get("duration") or 0
    return seconds >= MIN_REP_SECONDS and meters > 0 and seconds / (meters / METERS_PER_MILE) < REP_PACE


def group_reps(laps: list[dict]) -> list[list[dict]]:
    """Put fast laps with no slow lap between them in one group: [[rep 1], [rep 2], ...]"""
    groups, previous_was_rep = [], False
    for lap in laps:
        if is_rep(lap):
            if previous_was_rep:
                groups[-1].append(lap)
            else:
                groups.append([lap])
        previous_was_rep = is_rep(lap)
    return groups


def total(laps: list[dict], field: str) -> float:
    return sum(lap.get(field) or 0 for lap in laps)


def rep_times(group: list[dict]) -> list[float]:
    """Auto Lap cuts a 2k rep into 1 mile + the rest, so join those pieces again.
    Longer efforts (tempo, progression) stay as mile splits."""
    cut_by_auto_lap = all(abs(lap["distance"] - METERS_PER_MILE) < 15 for lap in group[:-1])
    if cut_by_auto_lap and total(group, "distance") < 2 * METERS_PER_MILE:
        return [total(group, "duration")]
    return [lap["duration"] for lap in group]


def describe_pace(runs: list[dict], laps: list[dict], plan: str) -> str:
    """Rep splits for a workout, finish time for a race, average pace for everything else."""
    groups = group_reps(laps)
    fast_meters = sum(total(group, "distance") for group in groups)
    if plan.startswith(EASY_PLANS):
        # One fast downhill mile on an easy day isn't a workout, but 3+ separate reps mean it was moved here.
        is_workout = len(groups) >= 3 and fast_meters >= MIN_WORKOUT_METERS
    else:
        is_workout = fast_meters >= MIN_WORKOUT_METERS

    if is_workout and plan.startswith("Race"):
        race = max(groups, key=lambda group: total(group, "distance"))
        return format_pace(total(race, "duration"))
    if is_workout:
        return ", ".join(format_split(seconds) for group in groups for seconds in rep_times(group))
    miles = total(runs, "distance") / METERS_PER_MILE
    return format_pace(total(runs, "duration") / miles) if miles else ""


def build_entry(day: date, plan: str, activities: list[dict], laps: list[dict], sleep_seconds: float | None) -> dict:
    """Decide what goes in the log for one day. Columns we know nothing about are left out."""
    kinds = [(a, (a.get("activityType") or {}).get("typeKey", "")) for a in activities]
    runs = [a for a, kind in kinds if "run" in kind]
    entry = {}
    if runs:
        entry["Completed"] = "Yes"
        entry["Volume"] = round(total(runs, "distance") / METERS_PER_MILE, 2)
        entry["Pace/splits"] = describe_pace(runs, laps, plan)
    elif any(word in kind for _, kind in kinds for word in CROSS_TRAINING):
        entry["Completed"] = "Yes"
        entry["Volume"] = "Cross Training"
    elif plan and "Off" not in plan and day < date.today():
        entry["Completed"] = "No"
    if sleep_seconds:
        entry["Sleep"] = format_sleep(sleep_seconds)
    return {column: value for column, value in entry.items() if value != ""}


def last_training_week(today: date) -> tuple[date, date]:
    """Monday to Saturday of the week that just ended. If the computer was off on Saturday night and the task
    runs on Sunday or Monday instead, this is still the right week."""
    saturday = today - timedelta(days=(today.weekday() - 5) % 7)
    return saturday - timedelta(days=5), saturday


# ---------- Google Sheets ----------

def find_days(sheet, start: date, end: date) -> dict[date, dict]:
    """Find each day's row in its weekly tab: {day: {"tab", "row", "plan", "current"}}"""
    tabs = {tab.title.strip(): tab for tab in sheet.worksheets()}
    days = {}
    monday = start - timedelta(days=start.weekday())
    while monday <= end:
        name = f"Week of {monday.month}/{monday.day}"
        tab = tabs.get(name)
        if tab is None:
            print(f"No tab called '{name}': skipping that week")
        else:
            days.update(read_tab(tab, monday, start, end))
        monday += timedelta(days=7)
    return days


def read_tab(tab, monday: date, start: date, end: date) -> dict[date, dict]:
    rows = tab.get("A1:K30", pad_values=True)
    first_cells = [row[0] if row else "" for row in rows]
    if "COACH LOG" not in first_cells or "ATHLETE LOG" not in first_cells:
        print(f"'{tab.title}' has a different layout: skipping it")
        return {}
    coach_start = first_cells.index("COACH LOG") + 2  # skip the title and the header row
    athlete_start = first_cells.index("ATHLETE LOG") + 2

    days = {}
    for i in range(7):
        day = monday + timedelta(days=i)
        if not start <= day <= end or day.weekday() == 6:  # 6 = Sunday, the off day
            continue
        # "Mon 12/14" must match, weekday included, so we never write into last year's tab or the wrong row.
        # We check the coach block because some copied tabs still have old dates in the athlete block.
        expected = f"{day:%a} {day.month}/{day.day}"
        if first_cells[coach_start + i] != expected:
            print(f"'{tab.title}' says '{first_cells[coach_start + i]}' where {expected} should be: skipping that day")
            continue
        plan_row, log_row = rows[coach_start + i], rows[athlete_start + i]
        days[day] = {
            "tab": tab,
            "row": athlete_start + i + 1,  # Python counts from 0, Sheets counts from 1
            "plan": " - ".join(text for text in plan_row[1:3] if text),
            "current": {name: log_row[ord(letter) - ord("A")].strip() for name, letter in COLUMNS.items()},
        }
    return days


# ---------- Logins ----------

def connect_garmin(can_ask: bool) -> Garmin:
    """Use the saved session if there is one. Otherwise ask for the password, which is never saved."""
    try:
        garmin = Garmin()
        garmin.login(GARMIN_SESSION)
    except GarminConnectAuthenticationError:
        if not can_ask:  # nobody is there to type a password on Saturday night
            raise SystemExit("The Garmin session has expired: run 'python fill_log.py' yourself once to log in again.")
        print("Garmin login (needed once, then the session is remembered)")
        garmin = Garmin(input("  Email: "), getpass("  Password (hidden while you type): "),
                        prompt_mfa=lambda: input("  Code Garmin sent you: "))
        garmin.login(GARMIN_SESSION)
    return garmin


def open_sheet():
    load_dotenv()
    sheet_id = os.getenv("TRAINING_SHEET_ID")
    if not sheet_id:
        raise SystemExit("No sheet ID found: put TRAINING_SHEET_ID=... in the .env file at the repo root.")
    try:
        google = gspread.service_account()  # reads %APPDATA%\gspread\service_account.json
    except FileNotFoundError:
        raise SystemExit("No Google key found: see 'Google setup' in the README.")
    try:
        return google.open_by_key(sheet_id)
    except (PermissionError, gspread.SpreadsheetNotFound):
        raise SystemExit("Google refused access: share the sheet (as Editor) with the client_email in your key file, "
                         "and check that the Google Sheets API is enabled.")


# ---------- Main ----------

def fetch_entry(garmin: Garmin, day: date, plan: str, activities: list[dict]) -> dict:
    laps = []
    for activity in sorted(activities, key=lambda a: a["startTimeLocal"]):
        if "run" in (activity.get("activityType") or {}).get("typeKey", ""):
            laps += garmin.get_activity_splits(activity["activityId"]).get("lapDTOs") or []
    sleep = (garmin.get_sleep_data(day.isoformat()) or {}).get("dailySleepDTO") or {}
    return build_entry(day, plan, activities, laps, sleep.get("sleepTimeSeconds"))


def plan_changes(info: dict, entry: dict, overwrite: bool) -> tuple[dict, list[str]]:
    """Compare Garmin with the sheet. Returns (cells to write, messages about cells we leave alone)."""
    changes, kept = {}, []
    for column, value in entry.items():
        current = info["current"][column]
        if current == (f"{value:g}" if isinstance(value, float) else str(value)):  # the sheet shows 11.0 as 11
            continue
        # A "No" only means Garmin has no run. If you typed a volume yourself, you did run.
        if value == "No" and info["current"]["Volume"]:
            continue
        if not current or (overwrite and value != "No"):
            changes[column] = value
        else:
            kept.append(f"{column}: kept '{current}' (Garmin: {value})")
    return changes, kept


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill the training log from Garmin")
    parser.add_argument("--start", type=date.fromisoformat, help="first day, YYYY-MM-DD (default: 6 days before --end)")
    parser.add_argument("--end", type=date.fromisoformat, default=date.today(), help="last day (default: today)")
    parser.add_argument("--overwrite", action="store_true", help="also replace cells that differ from Garmin")
    parser.add_argument("--auto", action="store_true", help="fill the last Monday-Saturday without asking")
    args = parser.parse_args()
    if args.auto:
        start, end = last_training_week(date.today())
        print(f"\n===== {datetime.now():%Y-%m-%d %H:%M}: filling {start} to {end} =====")
    else:
        end = args.end
        start = args.start or end - timedelta(days=6)
    if start > end:
        parser.error("--start must be before --end")

    days = find_days(open_sheet(), start, end)
    if not days:
        raise SystemExit("No matching days in the sheet.")

    updates = {}  # tab title -> (tab, list of cells)
    try:
        garmin = connect_garmin(can_ask=not args.auto)
        activities = garmin.get_activities_by_date(start.isoformat(), end.isoformat())
        if args.auto and not activities:  # more likely a watch that didn't sync than six missed runs
            raise SystemExit("Garmin has no activities this week, so nothing was written. "
                             "Sync your watch, then run 'python fill_log.py' yourself.")
        for day, info in days.items():
            todays = [a for a in activities if a["startTimeLocal"][:10] == day.isoformat()]
            entry = fetch_entry(garmin, day, info["plan"], todays)
            changes, kept = plan_changes(info, entry, args.overwrite)

            print(f"\n{day:%a} {day.month}/{day.day}  ({info['plan'] or 'no plan'})")
            for column, value in changes.items():
                print(f"   {column}: {value}")
                cell = {"range": f"{COLUMNS[column]}{info['row']}", "values": [[value]]}
                updates.setdefault(info["tab"].title, (info["tab"], []))[1].append(cell)
            for message in kept:
                print(f"   {message}")
            if not changes and not kept:
                print("   nothing to add")
    except GarminConnectAuthenticationError as e:
        raise SystemExit(f"Garmin login failed: {e}")
    except GarminConnectTooManyRequestsError:
        raise SystemExit("Garmin says too many requests: wait an hour or so and try again.")
    except GarminConnectConnectionError as e:
        raise SystemExit(f"Could not reach Garmin: {e}")

    count = sum(len(cells) for _, cells in updates.values())
    if not count:
        print("\nNothing to write.")
        return
    if not args.auto and input(f"\nWrite these {count} cells to the sheet? (y/n) ").strip().lower() != "y":
        print("Nothing was written.")
        return
    for tab, cells in updates.values():
        tab.batch_update(cells, raw=True)  # raw: 7:22 stays text instead of becoming a clock time
    print(f"Wrote {count} cells.")


if __name__ == "__main__":
    main()
