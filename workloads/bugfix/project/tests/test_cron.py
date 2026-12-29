import unittest
from datetime import datetime
from tinyq import Cron


def nxt(expression, *when):
    return Cron(expression).next_after(datetime(*when))


class CronTest(unittest.TestCase):
    def test_every_15_minutes(self):
        self.assertEqual(nxt("*/15 * * * *", 2026, 3, 4, 10, 46), datetime(2026, 3, 4, 11, 0))

    def test_range_includes_both_ends(self):
        self.assertEqual(nxt("0 9-17 * * *", 2026, 3, 4, 16, 30), datetime(2026, 3, 4, 17, 0))

    def test_range_with_step(self):
        self.assertEqual(nxt("10-40/10 * * * *", 2026, 3, 4, 8, 31), datetime(2026, 3, 4, 8, 40))

    def test_strictly_after(self):
        self.assertEqual(nxt("30 6 * * *", 2026, 3, 4, 6, 30), datetime(2026, 3, 5, 6, 30))

    def test_later_today(self):
        self.assertEqual(nxt("5 9 * * *", 2026, 3, 4, 7, 40), datetime(2026, 3, 4, 9, 5))

    def test_monday(self):
        self.assertEqual(nxt("0 8 * * 1", 2026, 3, 4, 12, 0), datetime(2026, 3, 9, 8, 0))

    def test_zero_and_seven_are_sunday(self):
        for day in "07":
            self.assertEqual(nxt(f"0 8 * * {day}", 2026, 3, 4, 12, 0), datetime(2026, 3, 8, 8, 0))

    def test_day_of_month_or_weekday(self):
        self.assertEqual(nxt("0 0 13 * 5", 2026, 3, 4, 12, 0), datetime(2026, 3, 6, 0, 0))

    def test_year_rollover(self):
        self.assertEqual(nxt("0 0 1 1 *", 2026, 12, 31, 23, 59), datetime(2027, 1, 1, 0, 0))

    def test_rejects_bad_fields(self):
        for bad in ("60 * * * *", "* * *", "* 5-2 * * *"):
            with self.assertRaises(ValueError):
                Cron(bad)
