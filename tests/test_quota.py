"""اختبارات الحد اليومي المشترك."""

import threading
import unittest
from datetime import date

from src.agent.quota import DailyQuota


class TestDailyQuota(unittest.TestCase):
    def test_stops_at_limit(self):
        q = DailyQuota(2)
        self.assertEqual([q.try_consume() for _ in range(3)], [True, True, False])
        self.assertEqual(q.remaining(), 0)

    def test_resets_next_day(self):
        day = [date(2026, 12, 11)]
        q = DailyQuota(1, today=lambda: day[0])
        self.assertTrue(q.try_consume())
        self.assertFalse(q.try_consume())
        day[0] = date(2026, 12, 12)
        self.assertEqual(q.remaining(), 1)
        self.assertTrue(q.try_consume())

    def test_many_visitors_at_once_never_exceed_limit(self):
        q = DailyQuota(50)
        results = []
        threads = [threading.Thread(target=lambda: results.append(q.try_consume())) for _ in range(200)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sum(results), 50)


if __name__ == "__main__":
    unittest.main()
