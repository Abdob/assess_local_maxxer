import unittest
from tinyq import delay


class BackoffTest(unittest.TestCase):
    def test_first_retry_waits_base(self):
        self.assertEqual(delay(1, base=2), 2)

    def test_grows_by_factor(self):
        self.assertEqual([delay(n, base=1, factor=3) for n in (1, 2, 3)], [1, 3, 9])

    def test_capped(self):
        self.assertEqual(delay(50), 300)
