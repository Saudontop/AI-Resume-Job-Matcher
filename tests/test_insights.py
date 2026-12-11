"""اختبارات نسبة التوافق والاقتراحات ببيانات وهمية."""

import unittest
from pathlib import Path

from src.agent.insights import ats_coverage, ats_keywords, generate_suggestions, match_score
from src.agent.job_parser import parse_job_description
from src.agent.matcher import match_requirements
from src.agent.schemas import Importance, MatchReport, MatchStatus, Requirement, RequirementMatch

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def report_of(*items):
    """items: (importance, status)"""
    reqs = [Requirement(f"R{i}", f"skill {i}", imp) for i, (imp, _) in enumerate(items, 1)]
    matches = [
        RequirementMatch(f"R{i}", st, "q" if st is not MatchStatus.MISSING else None, "r")
        for i, (_, st) in enumerate(items, 1)
    ]
    return MatchReport(reqs, matches, [])


class TestScore(unittest.TestCase):
    def test_all_matched_is_100(self):
        r = report_of((Importance.REQUIRED, MatchStatus.MATCHED))
        self.assertEqual(match_score(r), 100)

    def test_required_weighs_double(self):
        # أساسي مطابق (2 من 2) + إضافي ناقص (0 من 1) = 67%
        r = report_of((Importance.REQUIRED, MatchStatus.MATCHED), (Importance.PREFERRED, MatchStatus.MISSING))
        self.assertEqual(match_score(r), 67)

    def test_partial_is_half(self):
        r = report_of((Importance.REQUIRED, MatchStatus.PARTIAL))
        self.assertEqual(match_score(r), 50)

    def test_empty_report(self):
        self.assertIsNone(match_score(MatchReport([], [], [])))


class TestSuggestions(unittest.TestCase):
    def test_sample_data(self):
        resume = (SAMPLES / "fake_resume.txt").read_text(encoding="utf-8")
        job = (SAMPLES / "fake_job.txt").read_text(encoding="utf-8")
        report = match_requirements(parse_job_description(job).requirements, resume)
        suggestions = generate_suggestions(report, resume)

        by_id = {s.requirement_id: s for s in suggestions}
        self.assertNotIn("R2", by_id)                  # المطابق ما يحتاج اقتراح
        self.assertEqual(by_id["R1"].kind, "clarify")  # مدة الخبرة
        self.assertEqual(by_id["R4"].kind, "add")      # Docker ناقص
        self.assertIn("ميزة إضافية", by_id["R4"].text)

    def test_suggestions_are_conditional(self):
        report = report_of((Importance.REQUIRED, MatchStatus.MISSING))
        text = generate_suggestions(report, "nothing here")[0].text
        self.assertIn("إذا", text)  # ما يدّعي أن عندك الخبرة

    def test_wording_suggestion_for_abbreviation(self):
        req = Requirement("R1", "Experience with Machine Learning")
        report = MatchReport([req], [RequirementMatch("R1", MatchStatus.MISSING, None, "x")], [])
        s = generate_suggestions(report, "Built ML models with scikit-learn.")[0]
        self.assertEqual(s.kind, "wording")
        self.assertIn("machine learning", s.text)
        self.assertIn("ml", s.text)



class TestAtsKeywords(unittest.TestCase):
    def test_sample_data(self):
        resume = (SAMPLES / "fake_resume.txt").read_text(encoding="utf-8")
        reqs = parse_job_description((SAMPLES / "fake_job.txt").read_text(encoding="utf-8")).requirements
        kw = {k.term: k.found for k in ats_keywords(reqs, resume)}
        self.assertTrue(kw["Python"])
        self.assertFalse(kw["Docker"])
        self.assertTrue(kw["AWS / GCP"])  # يكفي واحد منهم
        self.assertEqual(ats_coverage(ats_keywords(reqs, resume)), 50)

    def test_keeps_job_spelling_and_dedupes(self):
        reqs = [Requirement("R1", "Python and SQL"), Requirement("R2", "Advanced python")]
        terms = [k.term for k in ats_keywords(reqs, "")]
        self.assertEqual(terms.count("Python"), 1)
        self.assertNotIn("python", terms)


if __name__ == "__main__":
    unittest.main()
