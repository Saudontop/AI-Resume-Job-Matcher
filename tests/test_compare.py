"""اختبارات مقارنة عدة وظائف ببيانات وهمية."""

import unittest
from pathlib import Path

from src.agent.compare import compare_jobs, job_title

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class TestCompareJobs(unittest.TestCase):
    def setUp(self):
        self.resume = (SAMPLES / "fake_resume.txt").read_text(encoding="utf-8")
        self.job1 = (SAMPLES / "fake_job.txt").read_text(encoding="utf-8")
        self.job2 = (SAMPLES / "fake_job_2.txt").read_text(encoding="utf-8")

    def test_sorted_best_first(self):
        rows = compare_jobs(self.resume, [self.job1, self.job2])
        self.assertEqual(len(rows), 2)
        self.assertGreaterEqual(rows[0].score, rows[1].score)

    def test_counts_add_up(self):
        row = compare_jobs(self.resume, [self.job1])[0]
        self.assertEqual(row.matched + row.partial + row.missing, 5)
        self.assertEqual(row.score, 44)

    def test_job_without_requirements_goes_last(self):
        rows = compare_jobs(self.resume, ["Just a title, no bullets", self.job1])
        self.assertIsNone(rows[-1].score)

    def test_title(self):
        self.assertEqual(job_title("\n\n  Data Engineer \n- Python"), "Data Engineer")
        self.assertTrue(job_title("x" * 100).endswith("…"))


if __name__ == "__main__":
    unittest.main()
