"""اختبارات دعم السير العربية ببيانات وهمية."""

import unittest

from src.agent.arabic import normalize, strip_prefix
from src.agent.job_parser import parse_job_description
from src.agent.matcher import contains_word, match_requirements
from src.agent.schemas import MatchStatus, Requirement
from src.agent.validation import validate_report

ARABIC_RESUME = """نورة سالم - محللة بيانات (بيانات وهمية)
الخبرات:
- قمتُ بتحليل البيانات باستخدام بايثون وSQL لمدة 3 سنوات.
- بناء نماذج تعلّم الآلة للتنبؤ بالمبيعات.
- إدارة المشاريع الصغيرة والعمل ضمن فريق.
المهارات: Excel، Power BI، اللغة الإنجليزية
"""


class TestNormalize(unittest.TestCase):
    def test_letter_forms_and_tashkeel(self):
        self.assertEqual(normalize("إدارة"), normalize("ادارة"))
        self.assertEqual(normalize("تعلّم الآلة"), normalize("تعلم الالة"))
        self.assertEqual(normalize("مستشفى"), normalize("مستشفي"))
        self.assertEqual(normalize("٣ سنوات"), "3 سنوات")

    def test_pdf_presentation_forms(self):
        self.assertEqual(normalize("ﺑﺎﻳﺜﻮﻥ"), normalize("بايثون"))

    def test_prefix(self):
        self.assertEqual(strip_prefix("البرمجة"), "البرمجة"[2:])
        self.assertEqual(strip_prefix("الذ"), "الذ")  # قصيرة: ما نشيل شي


class TestArabicMatching(unittest.TestCase):
    def test_prefixes_are_ignored(self):
        self.assertTrue(contains_word("قمت بتحليل البيانات", "تحليل"))
        self.assertTrue(contains_word("والبرمجة", "برمجه"))
        self.assertFalse(contains_word("تحليلات", "تحليل"))  # كلمة ثانية

    def test_english_job_arabic_resume(self):
        reqs = [Requirement("R1", "Python"), Requirement("R2", "Machine Learning"),
                Requirement("R3", "Docker")]
        report = match_requirements(reqs, ARABIC_RESUME)
        status = {m.requirement_id: m.status for m in report.matches}
        self.assertEqual(status["R1"], MatchStatus.MATCHED)  # بايثون
        self.assertEqual(status["R2"], MatchStatus.MATCHED)  # تعلّم الآلة
        self.assertEqual(status["R3"], MatchStatus.MISSING)
        self.assertEqual(validate_report(report, ARABIC_RESUME), [])  # الاقتباس حرفي من السيرة

    def test_sql_arabic_spelling(self):
        report = match_requirements([Requirement("R1", "SQL")], "اشتغلت على اس كيو ال لمدة سنتين")
        self.assertEqual(report.matches[0].status, MatchStatus.MATCHED)

    def test_arabic_job_arabic_resume(self):
        job = "المتطلبات:\n- خبرة في تحليل البيانات\n- إدارة المشاريع\n- مهارات التواصل\n\nيفضل:\n- اللغة الإنجليزية\n"
        reqs = parse_job_description(job).requirements
        report = match_requirements(reqs, ARABIC_RESUME)
        status = [m.status for m in report.matches]
        self.assertEqual(status, [MatchStatus.MATCHED, MatchStatus.MATCHED,
                                  MatchStatus.MISSING, MatchStatus.MATCHED])
        self.assertEqual(validate_report(report, ARABIC_RESUME), [])

    def test_quote_keeps_original_arabic_text(self):
        report = match_requirements([Requirement("R1", "Excel")], ARABIC_RESUME)
        self.assertIn("المهارات: Excel", report.matches[0].evidence_quote)


if __name__ == "__main__":
    unittest.main()
