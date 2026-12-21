"""Day 2 stretch: weekly mileage summary from training_log.csv.
Python does the math and Claude writes the words, because LLMs can slip on long sums.

Run:  python weekly_summary.py                (all weeks)
      python weekly_summary.py --no-ai        (just the table, free)"""

import argparse
import csv
import json
import os
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import anthropic
from dotenv import load_dotenv

LOG_FILE = Path(__file__).parent / "training_log.csv"

SYSTEM_PROMPT = """You summarize a college distance runner's training for the runner.
You get weekly totals that are already calculated, plus the daily log.
Write 2-3 sentences per week, then one short paragraph on the overall trend (mileage, effort, how the legs felt).
Use the calculated totals exactly as given and do not add up miles yourself.
Only mention what is in the data. If a week has missing distances or few logged days, say its total may be low."""


def weekly_totals(rows: list[dict]) -> list[dict]:
    weeks = defaultdict(list)
    for row in rows:
        day = date.fromisoformat(row["date"])
        monday = day - timedelta(days=day.weekday())  # weekday() is 0 for Monday
        weeks[monday].append(row)

    totals = []
    for monday, days in sorted(weeks.items()):
        miles = [float(d["distance_mi"]) for d in days if d["distance_mi"]]
        efforts = [int(d["rpe"]) for d in days if d["rpe"]]
        totals.append({
            "week_of": monday.isoformat(),
            "miles": round(sum(miles), 1),
            "longest_day": max(miles, default=0),
            "days_logged": len({d["date"] for d in days}),
            "avg_rpe": round(sum(efforts) / len(efforts), 1) if efforts else None,
            "missing_distance": len(days) - len(miles),
            "to_check": sum(bool(d["review"]) for d in days),
        })
    return totals


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize training_log.csv by week")
    parser.add_argument("--no-ai", action="store_true", help="only print the table")
    parser.add_argument("--model", default="claude-haiku-5-5")
    args = parser.parse_args()

    if not LOG_FILE.exists():
        raise SystemExit("No training_log.csv yet: run parse_notes.py first.")
    with LOG_FILE.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    totals = weekly_totals(rows)
    print("Week of      Miles  Longest  Days  Avg RPE  No distance  To check")
    for t in totals:
        rpe = "-" if t["avg_rpe"] is None else t["avg_rpe"]
        print(f"{t['week_of']}  {t['miles']:>6}  {t['longest_day']:>7}  {t['days_logged']:>4}  "
              f"{rpe:>7}  {t['missing_distance']:>11}  {t['to_check']:>8}")
    if args.no_ai:
        return

    daily = [{k: r[k] for k in ("date", "run_type", "distance_mi", "avg_pace", "splits", "rpe", "recovery", "notes")}
             for r in rows]
    load_dotenv()
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("No API key found: put ANTHROPIC_API_KEY=... in the .env file at the repo root.")
    try:
        response = anthropic.Anthropic().messages.create(
            model=args.model,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            output_config={"effort": "medium"},
            messages=[{"role": "user", "content": f"Weekly totals:\n{json.dumps(totals)}\n\nDaily log:\n{json.dumps(daily)}"}],
        )
    except anthropic.APIError as e:
        raise SystemExit(f"API problem: {e}")
    if response.stop_reason != "end_turn":
        raise SystemExit(f"No complete summary (stop_reason={response.stop_reason})")
    print("\n" + "".join(block.text for block in response.content if block.type == "text"))


if __name__ == "__main__":
    main()
