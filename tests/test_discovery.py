import unittest
from src.agent.discovery import DEMO, JobListing, rank, suggest


class TestDiscovery(unittest.TestCase):
    def test_order_and_missing_evidence(self):
        blank = JobListing("Developer", "", "", "", "unknown")
        rows = rank("Python SQL Git ETL AWS", [blank, *reversed(DEMO), DEMO[0]])
        self.assertEqual([r[0] for r in rows], [80, 67, 50, None])
        self.assertEqual(rows[0][2], ["Airflow"])

    def test_role(self):
        self.assertEqual(suggest("محلل بيانات"), "Data Analyst")
        self.assertEqual(suggest("Junior Data Engineer"), "Data Engineer")
        self.assertEqual(suggest("unrelated text"), "")


class TestCards(unittest.TestCase):
    def test_short_excerpt(self):
        from src.agent.jobs_view import card_html
        job = JobListing("Analyst", "", "", "SQL", "https://example.org")
        html = card_html(*rank("SQL", [job])[0])
        self.assertNotIn("100%", html)
        self.assertIn("المعلومات محدودة", html)

    def test_card_escapes_text(self):
        from src.agent.jobs_view import card_html
        job = JobListing("<b>Test</b>", "A&B", "", "<i>SQL Python Git</i>", "https://example.org")
        html = card_html(*rank("Python", [job])[0])
        self.assertIn("33%", html)
        self.assertIn("A&amp;B", html)
        self.assertNotIn("<b>Test", html)
        self.assertNotIn("<i>SQL", html)

    def test_demo_interactions(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file("../app.py", default_timeout=15).run()
        at.toggle[0].set_value(True).run()
        at.multiselect[0].select("Power BI").run()
        cards = [m.value for m in at.markdown if 'class="job-head"' in m.value]
        self.assertEqual(len(cards), 3)
        self.assertIn("100%", cards[0])
        self.assertIn("محلل بيانات", cards[0])
        at.selectbox[0].select("الرياض").run()
        self.assertIn("(1)", at.subheader[0].value)
        at.toggle[0].set_value(False).run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.radio), 0)  # صفحة وحدة بدون اختيار خدمة
        self.assertTrue(at.info)  # يطلب رفع سيرة قبل ما تظهر الخانات

    def test_single_page_has_compare_button(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file("../app.py", default_timeout=15).run()
        at.checkbox[0].set_value(True).run()
        self.assertTrue(any(b.label == "قارن الإعلانات" for b in at.button))



class TestPastedJobs(unittest.TestCase):
    def test_arabic_and_english_list(self):
        from src.agent.discovery import skills
        self.assertEqual(skills("SQL وExcel وPower BI"), {"SQL", "Excel", "Power BI"})

    def test_full_text_and_insufficient_evidence(self):
        from src.agent.discovery import pasted_jobs
        desc = "محلل بيانات\n" + ("لديه خبرة " * 90) + "SQL Excel Python"
        jobs = pasted_jobs(["", "SQL", desc, desc + " ", "Developer\nJava Git React"])
        rows = rank("SQL بايثون", jobs)
        self.assertEqual([r[3].title for r in rows], ["محلل بيانات", "Developer", "الإعلان 2"])
        self.assertEqual(rows[0][0], 67)

    def test_manual_comparison_without_external_calls(self):
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        with patch("urllib.request.urlopen") as lookup:
            at = AppTest.from_file("../app.py", default_timeout=15).run()
            at.checkbox[0].set_value(True).run()
            at.text_area[0].set_value("مطور\nJava React Git")
            at.text_area[1].set_value("بيانات\nSQL Python AWS")
            self.assertEqual(len([m for m in at.markdown if 'class="job-head"' in m.value]), 0)  # بدون زر ما في نتائج
            next(b for b in at.button if b.label == "قارن الإعلانات").click().run()
            self.assertFalse(at.exception)
            cards = [m.value for m in at.markdown if 'class="job-head"' in m.value]
            self.assertEqual(len(cards), 2)
            self.assertIn("100%", cards[0])
            self.assertIn("33%", cards[1])
            lookup.assert_not_called()


class TestSkillSummary(unittest.TestCase):
    def test_repeated_gaps_count_independent_ads(self):
        from src.agent.discovery import pasted_jobs, repeated_gaps
        jobs = pasted_jobs(["SQL Docker Docker Excel", "SQL Docker Docker Excel", "Excel SQL Git", "SQL Docker Git"])
        self.assertEqual(repeated_gaps(rank("Git", jobs)), [("SQL", 3), ("Docker", 2), ("Excel", 2)])

    def test_separate_java_reference_is_preserved(self):
        from src.agent.discovery import skills
        self.assertEqual(skills("جافا وجافا سكربت"), {"Java", "JavaScript"})
        self.assertEqual(skills("Java Script"), {"JavaScript"})
        self.assertEqual(skills("Amazon S3, AWS, Amazon Web Services"), {"AWS"})
