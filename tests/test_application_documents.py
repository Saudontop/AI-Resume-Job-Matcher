import unittest
import pymupdf
from src.agent.cover_letter import build_letter
from src.agent.resume_pdf import THEMES, resume_pdf


class TestApplicationDocuments(unittest.TestCase):
    def test_languages_and_input(self):
        for language in ("ar", "en"):
            content = build_letter("Sara", "Analyst", None, "I built 3 reports.", language)
            self.assertIn("I built 3 reports.", content.splitlines())
            self.assertNotIn("None", content)
            self.assertTrue(content.endswith("Sara"))
        with self.assertRaises(ValueError):
            build_letter("Sara", "Analyst", "", " ")

    def test_all_templates(self):
        for theme in THEMES:
            pdf = resume_pdf("Sara Ahmed\nExperience\nI built 3 reports.", theme)
            with pymupdf.open(stream=pdf, filetype="pdf") as doc:
                self.assertIn("I built 3 reports.", doc[0].get_text())

    def test_build_letter_and_preview(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file("../app.py", default_timeout=25).run()
        at.checkbox[0].check().run()
        at.text_area[0].set_value("Data Analyst\nSQL Excel Python")
        next(b for b in at.button if b.label == "قارن الإعلانات").click().run()
        at.radio(key="pdf_theme").set_value("مختصر")
        at.toggle(key="letter_enabled").set_value(True).run()
        at.text_input[0].set_value("Sara")
        at.text_area[-1].set_value("Built SQL reports for retail sales.").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.get("download_button")), 2)
        at.radio(key="letter_lang").set_value("English").run()
        self.assertIn("Dear Hiring Manager", at.text_area[-1].value)
        for widget in at.checkbox:
            if widget.label.startswith("معاينة"):
                widget.check()
        at.run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)
        self.assertEqual(len(at.get("download_button")), 2)
