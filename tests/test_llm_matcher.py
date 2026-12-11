"""اختبارات المطابقة عبر النموذج. نستبدل Ollama برد وهمي، فما نحتاج تشغيله."""

import json
import unittest
from unittest.mock import patch

from src.agent import llm_matcher
from src.agent.llm_matcher import LLMUnavailable, llm_match_requirements, smart_match
from src.agent.schemas import MatchStatus, Requirement
from src.agent.validation import validate_report

RESUME = "Skills: Python, SQL\n- Built REST APIs with Flask for 3 years"
REQS = [
    Requirement("R1", "Python"),
    Requirement("R2", "Django web framework"),
    Requirement("R3", "Kubernetes"),
]


def fake_reply(items):
    return patch.object(llm_matcher, "ollama_chat", return_value=json.dumps({"matches": items}))


class TestLlmMatcher(unittest.TestCase):
    def test_good_reply_is_used_and_valid(self):
        items = [
            {"requirement_id": "R1", "status": "matched", "evidence_quote": "Python, SQL", "reason": "مذكورة"},
            {"requirement_id": "R2", "status": "partial", "evidence_quote": "Built REST APIs with Flask", "reason": "Flask قريب من Django"},
            {"requirement_id": "R3", "status": "missing", "evidence_quote": "", "reason": "غير مذكور"},
        ]
        with fake_reply(items):
            report, notes = llm_match_requirements(REQS, RESUME)
        self.assertEqual(notes, [])
        self.assertEqual([m.status for m in report.matches],
                         [MatchStatus.MATCHED, MatchStatus.PARTIAL, MatchStatus.MISSING])
        self.assertEqual(validate_report(report, RESUME), [])

    def test_invented_quote_falls_back_to_keywords(self):
        items = [
            {"requirement_id": "R1", "status": "matched", "evidence_quote": "10 years of Python at Google", "reason": "x"},
            {"requirement_id": "R2", "status": "missing", "evidence_quote": "", "reason": "x"},
            {"requirement_id": "R3", "status": "missing", "evidence_quote": "", "reason": "x"},
        ]
        with fake_reply(items):
            report, notes = llm_match_requirements(REQS, RESUME)
        self.assertEqual(len(notes), 1)
        self.assertIn("R1", notes[0])
        self.assertEqual(validate_report(report, RESUME), [])

    def test_missing_items_and_bad_status_fall_back(self):
        items = [{"requirement_id": "R1", "status": "great", "evidence_quote": "Python", "reason": ""}]
        with fake_reply(items):
            report, notes = llm_match_requirements(REQS, RESUME)
        self.assertEqual(len(notes), 3)
        self.assertEqual(validate_report(report, RESUME), [])

    def test_ollama_down_uses_keyword_matcher(self):
        with patch.object(llm_matcher, "ollama_chat", side_effect=LLMUnavailable("طافي")):
            report, notes = smart_match(REQS, RESUME)
        self.assertEqual(len(report.matches), 3)
        self.assertIn("طافي", notes[0])

    def test_non_json_reply_uses_keyword_matcher(self):
        with patch.object(llm_matcher, "ollama_chat", return_value="not json"):
            report, notes = smart_match(REQS, RESUME)
        self.assertEqual(len(report.matches), 3)
        self.assertEqual(validate_report(report, RESUME), [])



class TestYearsGuard(unittest.TestCase):
    def test_matched_without_enough_years_becomes_partial(self):
        reqs = [Requirement("R1", "2+ years of experience with Python")]
        items = [{"requirement_id": "R1", "status": "matched", "evidence_quote": "Python, SQL", "reason": "x"}]
        with fake_reply(items):
            report, _ = llm_match_requirements(reqs, RESUME)
        self.assertIs(report.matches[0].status, MatchStatus.PARTIAL)
        self.assertIn("2+", report.matches[0].reason)

    def test_matched_with_enough_years_stays(self):
        reqs = [Requirement("R1", "2+ years building REST APIs")]
        items = [{"requirement_id": "R1", "status": "matched",
                  "evidence_quote": "Built REST APIs with Flask for 3 years", "reason": "x"}]
        with fake_reply(items):
            report, _ = llm_match_requirements(reqs, RESUME)
        self.assertIs(report.matches[0].status, MatchStatus.MATCHED)


class TestMissedEvidenceGuard(unittest.TestCase):
    def test_missing_verdict_overridden_when_keywords_find_evidence(self):
        reqs = [Requirement("R1", "Strong SQL skills")]
        items = [{"requirement_id": "R1", "status": "missing", "evidence_quote": "", "reason": "x"}]
        with fake_reply(items):
            report, notes = llm_match_requirements(reqs, RESUME)
        self.assertIs(report.matches[0].status, MatchStatus.MATCHED)
        self.assertIn("SQL", report.matches[0].evidence_quote)
        self.assertTrue(any("الكلمات المفتاحية لقت" in n for n in notes))


if __name__ == "__main__":
    unittest.main()
