"""Free tests (no Garmin or Google login needed).
Run:  python -m unittest -v"""

import unittest
from datetime import date

from fill_log import build_entry, describe_pace, format_sleep, last_training_week, plan_changes, read_tab

MILE = 1609.344
DAY = date(2026, 9, 25)


def lap(meters, seconds):
    return {"distance": meters, "duration": seconds}


def run(miles, seconds, kind="running"):
    return {"distance": miles * MILE, "duration": seconds, "activityType": {"typeKey": kind}}


WARMUP = [lap(MILE, 460), lap(MILE, 450)]
COOLDOWN = [lap(MILE, 480)]


class PaceTests(unittest.TestCase):
    def splits(self, plan, laps):
        return describe_pace([run(10, 4420)], laps, plan)

    def test_workout_keeps_only_the_reps(self):
        reps = [lap(1000, 183), lap(150, 180), lap(1000, 179), lap(0, 180), lap(1000, 181)]
        self.assertEqual(self.splits("VO2 Max - 3x1k", WARMUP + reps + COOLDOWN), "3:03, 2:59, 3:01")

    def test_short_reps_are_in_seconds_and_strides_are_ignored(self):
        strides = [lap(100, 16), lap(100, 60)] * 4
        reps = [lap(200, 33.4), lap(200, 90)] * 8
        self.assertEqual(self.splits("Repetition - 8x200", WARMUP + strides + reps), ", ".join(["33"] * 8))

    def test_auto_lap_pieces_of_a_2k_are_joined(self):
        reps = [lap(MILE, 315), lap(391, 77), lap(100, 60)] * 2
        self.assertEqual(self.splits("Threshold - 2x2k", WARMUP + reps), "6:32, 6:32")

    def test_progression_keeps_mile_splits(self):
        laps = WARMUP + [lap(MILE, 375), lap(MILE, 355), lap(MILE, 334)]
        self.assertEqual(self.splits("Aerobic Endurance - Progression", laps), "6:15, 5:55, 5:34")

    def test_race_gives_the_finish_time(self):
        laps = WARMUP + [lap(MILE, 285), lap(MILE, 290), lap(MILE, 288), lap(172, 31)] + COOLDOWN
        self.assertEqual(self.splits("Race - SDSU 5k", laps), "14:54")

    def test_easy_day_gives_average_pace(self):
        self.assertEqual(self.splits("Recovery - Easy Run", WARMUP + [lap(MILE, 375)]), "7:22")

    def test_workout_moved_to_an_easy_day_is_noticed(self):
        self.assertEqual(self.splits("Recovery - Easy Run", [lap(1000, 183), lap(200, 90)] * 3), "3:03, 3:03, 3:03")


class EntryTests(unittest.TestCase):
    def test_doubles_are_added_up(self):
        entry = build_entry(DAY, "Recovery - Easy Run", [run(3, 1500), run(8, 3520)], [], 7.6 * 3600)
        self.assertEqual(entry, {"Completed": "Yes", "Volume": 11.0, "Pace/splits": "7:36", "Sleep": 8})

    def test_days_without_a_run(self):
        self.assertEqual(build_entry(DAY, "Recovery - Easy Run", [], [], None), {"Completed": "No"})
        self.assertEqual(build_entry(DAY, "Recovery - Off", [], [], None), {})
        self.assertEqual(build_entry(date.today(), "Recovery - Easy Run", [], [], None), {})  # the day isn't over
        self.assertEqual(build_entry(DAY, "Recovery - XT", [run(20, 3600, "indoor_cycling")], [], None),
                         {"Completed": "Yes", "Volume": "Cross Training"})

    def test_sleep_matches_the_dropdown(self):
        self.assertEqual([format_sleep(h * 3600) for h in (3.2, 7.4, 7.5, 9.4, 9.6)], ["<4", 7, 8, 9, "10+"])


class FakeTab:
    title = "Week of 9/21"

    def __init__(self, monday="Mon 9/21"):
        days = [monday, "Tue 9/22", "Wed 9/23", "Thu 9/24", "Fri 9/25", "Sat 9/26", "Sun 9/27"]
        pad = [""] * 8
        self.rows = [["COACH LOG", "", "", *pad], ["DATE", "", "", *pad]]
        self.rows += [[d, "Recovery", "Easy Run", *pad] for d in days]
        self.rows += [["Mileage Target: 85", "", "", *pad], ["ATHLETE LOG", "", "", *pad], ["DATE", "", "", *pad]]
        self.rows += [[d, "Yes", "", *pad] for d in days]

    def get(self, _range, pad_values):
        return self.rows


class SheetTests(unittest.TestCase):
    def test_finds_the_right_row(self):
        days = read_tab(FakeTab(), date(2026, 9, 21), DAY, DAY)
        self.assertEqual(days[DAY]["row"], 17)
        self.assertEqual(days[DAY]["current"]["Completed"], "Yes")

    def test_sundays_are_skipped(self):
        days = read_tab(FakeTab(), date(2026, 9, 21), date(2026, 9, 21), date(2026, 9, 27))
        self.assertEqual(len(days), 6)
        self.assertNotIn(date(2026, 9, 27), days)

    def test_auto_picks_the_right_week_even_when_it_runs_late(self):
        week = (date(2026, 12, 21), date(2026, 12, 26))
        for today in (date(2026, 12, 26), date(2026, 12, 27), date(2026, 12, 28)):  # Saturday, Sunday, Monday
            self.assertEqual(last_training_week(today), week)

    def test_a_tab_from_another_year_is_skipped(self):
        tab = FakeTab(monday="Sun 9/21")
        self.assertEqual(read_tab(tab, date(2026, 9, 21), date(2026, 9, 21), date(2026, 9, 21)), {})

    def test_your_own_entries_are_safe(self):
        info = {"current": {"Completed": "Partial", "Volume": "", "Pace/splits": "", "Sleep": "8"}}
        changes, kept = plan_changes(info, {"Completed": "Yes", "Volume": 7.0, "Sleep": 8}, overwrite=False)
        self.assertEqual(changes, {"Volume": 7.0})
        self.assertEqual(len(kept), 1)

    def test_no_run_in_garmin_does_not_contradict_a_typed_volume(self):
        info = {"current": {"Completed": "", "Volume": "7", "Pace/splits": "", "Sleep": ""}}
        self.assertEqual(plan_changes(info, {"Completed": "No"}, overwrite=True), ({}, []))
        self.assertEqual(plan_changes(info, {"Volume": 7.0}, overwrite=False), ({}, []))


if __name__ == "__main__":
    unittest.main()
