import json
import unittest
from unittest.mock import patch
import pymupdf
from src.agent.resume_editor import proposals
from src.agent.resume_pdf import resume_pdf


class ResumeEditorTests(unittest.TestCase):
    def test_only_reviewable_lines(self):
        line = "- Built 3 SQL reports."
        def fake(*args):
            return json.dumps({"edits": [
                {"before": line, "after": "- Built 30 SQL reports."},
                {"before": line, "after": "- Built 3 SQL and Python reports."},
                {"before": "not in CV", "after": "Unsupported"},
                {"before": line, "after": "- Created 3 SQL reports."}]})
        self.assertEqual(proposals(line, "SQL", fake), [(line, "- Created 3 SQL reports.")])

    def test_pdf(self):
        with pymupdf.open(stream=resume_pdf("Sara Ahmed\nExperience\n" + "SQL Reports\n" * 110), filetype="pdf") as doc:
            self.assertGreater(len(doc), 1)
            self.assertEqual(sum(p.get_text().count("SQL Reports") for p in doc), 110)

    def test_consent_and_review(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file("../app.py", default_timeout=20)
        at.secrets["GEMINI_API_KEY"] = "test-standin"
        with patch("src.agent.resume_editor.make_gemini_ask") as factory:
            at.run()
            self.assertNotIn("Jooble", str(at.radio))
            at.checkbox[0].set_value(True).run()
            at.text_area[0].set_value("Analyst\nSQL Python Excel")
            next(b for b in at.button if b.label == "قارن الإعلانات").click().run()
            self.assertFalse(at.exception)
            self.assertTrue(at.button[-1].disabled)
            self.assertTrue(at.get("download_button"))
            factory.assert_not_called()
            before, after = "- Built 3 SQL reports.", "- Created 3 SQL reports."
            factory.return_value.return_value = json.dumps({"edits":[{"before":before,"after":after}]})
            at.text_area[-1].set_value(before).run()
            next(c for c in at.checkbox if c.label.startswith("أوافق على إرسال")).check().run()
            at.button[-1].click().run()
            self.assertEqual(at.text_area[-1].value, before)
            at.button[-1].click().run()
            self.assertEqual(at.text_area[-1].value, after)
            self.assertEqual(factory.call_count, 1)
