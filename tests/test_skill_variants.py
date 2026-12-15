"""اختبارات skills(): الأسماء العربية والإنجليزية لنفس المهارة، وعدم المطابقة داخل كلمات أخرى."""

import unittest

from src.agent.discovery import skills


class TestSkillAliases(unittest.TestCase):
    def test_arabic_and_english_names_give_same_skill(self):
        cases = {
            "Power BI": ["Power BI", "POWER BI", "PowerBI", "باور بي آي"],
            "Python": ["Python", "python", "بايثون"],
            "Excel": ["Excel", "excel", "إكسل", "اكسل"],
            "JavaScript": ["JavaScript", "جافاسكربت", "جافا سكريبت"],
            "SQL": ["SQL", "sql"],
        }
        for skill, spellings in cases.items():
            for spelling in spellings:
                with self.subTest(skill=skill, spelling=spelling):
                    self.assertEqual(skills(spelling), {skill})

    def test_amazon_s3_means_aws(self):
        for text in ("Experience with Amazon S3 buckets", "amazon s3", "AWS S3"):
            with self.subTest(text=text):
                self.assertIn("AWS", skills(text))

    def test_arabic_prefixes_and_conjunction(self):
        self.assertEqual(skills("التوظيف والرواتب"), {"Recruitment", "Payroll"})
        self.assertEqual(skills("خبرة في الأمن السيبراني"), {"Cybersecurity"})
        self.assertEqual(skills("بايثون وإكسل"), {"Python", "Excel"})

    def test_mixed_arabic_english_list(self):
        self.assertEqual(skills("باور بي آي، SQL، بايثون"), {"Power BI", "SQL", "Python"})


class TestNoFalseSubstringMatches(unittest.TestCase):
    def test_skill_name_inside_longer_word_is_ignored(self):
        cases = {
            "Gitlab": set(),                # ليس Git
            "digital transformation": set(),  # "git" داخل digital
            "Sapphire": set(),              # ليس SAP
            "interpret the results": set(),  # "erp" داخل interpret
            "Pythonic": set(),              # ليس Python
            "Salesforce": set(),            # ليس Sales
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(skills(text), expected)

    def test_java_is_not_javascript(self):
        self.assertEqual(skills("JavaScript"), {"JavaScript"})
        self.assertEqual(skills("Java"), {"Java"})
        self.assertEqual(skills("جافاسكربت"), {"JavaScript"})
        self.assertEqual(skills("جافا"), {"Java"})

    def test_unrelated_text_gives_nothing(self):
        self.assertEqual(skills(""), set())
        self.assertEqual(skills("نبحث عن شخص متحمس ومنظم"), set())


if __name__ == "__main__":
    unittest.main()
