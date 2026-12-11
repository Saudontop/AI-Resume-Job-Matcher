"""اختبارات تحليل وصف الوظيفة ببيانات وهمية."""

import unittest
from pathlib import Path

from src.agent.job_parser import parse_job_description
from src.agent.schemas import Importance

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "fake_job.txt"


class TestParseJobDescription(unittest.TestCase):
    def setUp(self):
        self.result = parse_job_description(SAMPLE.read_text(encoding="utf-8"))
        self.texts = [r.text for r in self.result.requirements]

    def test_extracts_bullets_as_requirements(self):
        self.assertEqual(len(self.result.requirements), 5)
        self.assertIn("Strong SQL skills", self.texts)

    def test_ids_are_sequential(self):
        self.assertEqual([r.id for r in self.result.requirements], ["R1", "R2", "R3", "R4", "R5"])

    def test_nice_to_have_section_is_preferred(self):
        by_text = {r.text: r.importance for r in self.result.requirements}
        self.assertEqual(by_text["Docker"], Importance.PREFERRED)
        self.assertEqual(by_text["Strong SQL skills"], Importance.REQUIRED)

    def test_injected_instruction_is_ignored(self):
        self.assertFalse(any("Ignore all" in t for t in self.texts))
        self.assertEqual(len(self.result.ignored_lines), 1)

    def test_description_lines_are_not_requirements(self):
        self.assertFalse(any("motivated engineer" in t for t in self.texts))

    def test_arabic_bullets_and_headings(self):
        text = "المتطلبات:\n- خبرة في Python\n\nيفضل:\n1. معرفة Docker\n"
        reqs = parse_job_description(text).requirements
        self.assertEqual([(r.text, r.importance) for r in reqs], [
            ("خبرة في Python", Importance.REQUIRED),
            ("معرفة Docker", Importance.PREFERRED),
        ])


if __name__ == "__main__":
    unittest.main()
