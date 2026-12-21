"""Free tests (no API calls): prove that bad data can't get through.
Run:  python -m unittest -v"""

import unittest
from datetime import time, timedelta

from pydantic import ValidationError

from parse_notes import find_mismatches
from schema import TrainingEntry
from sheet_to_notes import cell_text
from weekly_summary import weekly_totals

GOOD = dict(distance_mi=10, avg_pace="6:50", splits=[], run_type="easy", rpe=None,
            recovery=["Normatec"], notes="Legs heavy", ambiguities=[])


class SchemaTests(unittest.TestCase):
    def test_good_entry_passes(self):
        self.assertEqual(TrainingEntry(**GOOD).distance_mi, 10)

    def test_bad_values_are_rejected(self):
        bad_changes = [
            {"avg_pace": "3:03"},       # a 1k split
            {"avg_pace": "14:54"},      # a 5k time
            {"avg_pace": "~6:50s"},     # not cleaned up
            {"rpe": 11},
            {"distance_mi": -2},
            {"distance_mi": 100},       # a typo for 10.0
            {"run_type": "jog"},        # not in our list
            {"run_type": "off"},        # an off day with 10 miles
            {"shoes": "Pegasus"},       # a field we never asked for
        ]
        for change in bad_changes:
            with self.subTest(change), self.assertRaises(ValidationError):
                TrainingEntry(**{**GOOD, **change})


class MismatchTests(unittest.TestCase):
    NOTE = "10 mi easy ~6:50s, legs heavy, Normatec after"

    def test_true_entry_has_no_mismatch(self):
        self.assertEqual(find_mismatches(self.NOTE, TrainingEntry(**GOOD)), [])

    def test_valid_but_invented_numbers_are_flagged(self):
        invented = TrainingEntry(**{**GOOD, "distance_mi": 12, "avg_pace": "7:05", "rpe": 8})
        self.assertEqual(len(find_mismatches(self.NOTE, invented)), 3)

    def test_soreness_is_not_proof_of_rpe(self):
        entry = TrainingEntry(**{**GOOD, "avg_pace": None, "rpe": 3})
        self.assertEqual(find_mismatches("10 easy | RPE: 3", entry), [])
        self.assertEqual(len(find_mismatches("10 easy | Soreness: 3", entry)), 1)


class SheetAndSummaryTests(unittest.TestCase):
    def test_excel_times_become_paces_again(self):
        self.assertEqual(cell_text(time(7, 22)), "7:22")
        self.assertEqual(cell_text(timedelta(hours=24, minutes=30)), "24:30")

    def test_weeks_start_on_monday(self):
        row = {"distance_mi": "5.5", "rpe": "", "review": ""}
        totals = weekly_totals([{"date": d, **row} for d in ("2026-01-05", "2026-01-11", "2026-01-12")])
        self.assertEqual([(t["week_of"], t["miles"]) for t in totals], [("2026-01-05", 11.0), ("2026-01-12", 5.5)])


if __name__ == "__main__":
    unittest.main()
