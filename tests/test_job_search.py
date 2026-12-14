"""اختبارات البحث عن وظائف: بدون شبكة وبدون مفتاح حقيقي."""

import unittest
import urllib.error

from src.agent.job_search import JobSearchError, parse_jobs, search_jobs

SAMPLE = {"totalCount": 3, "jobs": [
    {"title": "Data <b>Analyst</b>", "company": "Acme", "location": "Riyadh",
     "snippet": "Use <b>SQL</b> &amp; Excel", "link": "https://jooble.org/desc/1",
     "salary": "", "updated": "2026-12-10T08:00:00"},
    {"title": "Bad link", "link": "javascript:alert(1)"},
    {"title": "", "link": "https://jooble.org/desc/2"},
]}


class TestParse(unittest.TestCase):
    def test_cleans_html_and_drops_bad_items(self):
        jobs = parse_jobs(SAMPLE)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].title, "Data Analyst")
        self.assertEqual(jobs[0].snippet, "Use SQL & Excel")
        self.assertEqual(jobs[0].posted, "2026-12-10")

    def test_empty_payload(self):
        self.assertEqual(parse_jobs({}), [])


class TestSearch(unittest.TestCase):
    def test_sends_only_keywords_and_location(self):
        sent = {}

        def fake_post(url, body):
            sent.update(url=url, body=body)
            return SAMPLE

        jobs = search_jobs("data analyst", "Riyadh", "KEY", post=fake_post)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(set(sent["body"]), {"keywords", "location", "page"})
        self.assertTrue(sent["url"].endswith("/KEY"))

    def test_no_key_or_empty_query(self):
        with self.assertRaises(JobSearchError):
            search_jobs("x", "", "", post=lambda u, b: SAMPLE)
        with self.assertRaises(JobSearchError):
            search_jobs("  ", "", "KEY", post=lambda u, b: SAMPLE)

    def test_errors_become_arabic_messages_without_key(self):
        def limit(url, body):
            raise urllib.error.HTTPError(url, 429, "x", {}, None)

        def down(url, body):
            raise urllib.error.URLError("boom")

        with self.assertRaises(JobSearchError) as ctx:
            search_jobs("x", "", "SECRET", post=limit)
        self.assertIn("الحد اليومي", str(ctx.exception))
        with self.assertRaises(JobSearchError) as ctx:
            search_jobs("x", "", "SECRET", post=down)
        self.assertNotIn("SECRET", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
