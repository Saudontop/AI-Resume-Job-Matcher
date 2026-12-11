"""اختبارات Gemini. نستبدل الاتصال بالإنترنت برد وهمي، فما يطلع أي شي لـ Google."""

import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from src.agent import gemini_matcher
from src.agent.gemini_matcher import _extract_text, gemini_match
from src.agent.schemas import MatchStatus, Requirement
from src.agent.validation import validate_report

RESUME = "Skills: Python, SQL\n- Built REST APIs with Flask for 3 years"
REQS = [Requirement("R1", "Python"), Requirement("R2", "Django web framework"), Requirement("R3", "Kubernetes")]


def interaction(items) -> dict:
    """شكل رد Interactions API: النص داخل steps -> model_output -> content."""
    return {
        "status": "completed",
        "steps": [{"type": "model_output", "content": [{"type": "text", "text": json.dumps({"matches": items})}]}],
    }


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_urlopen(payload: dict, captured: list | None = None):
    def _open(request, timeout=None):
        if captured is not None:
            captured.append(request)
        return FakeResponse(json.dumps(payload).encode("utf-8"))
    return patch.object(gemini_matcher.urllib.request, "urlopen", side_effect=_open)


GOOD_ITEMS = [
    {"requirement_id": "R1", "status": "matched", "evidence_quote": "Python, SQL", "reason": "مذكورة"},
    {"requirement_id": "R2", "status": "partial", "evidence_quote": "Built REST APIs with Flask", "reason": "Flask قريب من Django"},
    {"requirement_id": "R3", "status": "missing", "evidence_quote": "", "reason": "غير مذكور"},
]


class TestGeminiMatcher(unittest.TestCase):
    def test_extract_text(self):
        self.assertIn("matches", _extract_text(interaction([])))

    def test_good_reply_is_used_and_valid(self):
        captured = []
        with fake_urlopen(interaction(GOOD_ITEMS), captured):
            report, notes = gemini_match(REQS, RESUME, api_key="test-key")
        self.assertEqual([m.status for m in report.matches],
                         [MatchStatus.MATCHED, MatchStatus.PARTIAL, MatchStatus.MISSING])
        self.assertEqual(notes, [])
        self.assertEqual(validate_report(report, RESUME), [])

        request = captured[0]
        self.assertEqual(request.get_header("X-goog-api-key"), "test-key")
        body = json.loads(request.data)
        self.assertEqual(body["response_format"]["mime_type"], "application/json")
        self.assertIn("<resume>", body["input"])  # السيرة داخل وسوم البيانات

    def test_invented_quote_falls_back_to_keywords(self):
        items = [dict(GOOD_ITEMS[0], evidence_quote="10 years of Python at Google")] + GOOD_ITEMS[1:]
        with fake_urlopen(interaction(items)):
            report, notes = gemini_match(REQS, RESUME, api_key="k")
        self.assertTrue(any(n.startswith("R1") for n in notes))
        self.assertEqual(validate_report(report, RESUME), [])

    def test_no_key_uses_keywords(self):
        with patch.dict("os.environ", {}, clear=True):
            report, notes = gemini_match(REQS, RESUME, api_key=None)
        self.assertEqual(len(report.matches), 3)
        self.assertTrue(any("مفتاح" in n for n in notes))

    def test_rate_limit_uses_keywords_with_clear_note(self):
        error = urllib.error.HTTPError(gemini_matcher.GEMINI_URL, 429, "Too Many Requests", {}, None)
        with patch.object(gemini_matcher.urllib.request, "urlopen", side_effect=error):
            report, notes = gemini_match(REQS, RESUME, api_key="k")
        self.assertEqual(len(report.matches), 3)
        self.assertTrue(any("الحد المجاني" in n for n in notes))

    def test_bad_key_message(self):
        error = urllib.error.HTTPError(gemini_matcher.GEMINI_URL, 403, "Forbidden", {}, None)
        with patch.object(gemini_matcher.urllib.request, "urlopen", side_effect=error):
            _, notes = gemini_match(REQS, RESUME, api_key="wrong")
        self.assertTrue(any("المفتاح" in n or "مفتاح" in n for n in notes))


if __name__ == "__main__":
    unittest.main()
