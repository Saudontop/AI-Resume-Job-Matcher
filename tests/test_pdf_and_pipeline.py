"""اختبارات قراءة PDF وتشغيل الوكيل كاملًا. كل الملفات تُنشأ مؤقتًا."""

import tempfile
import unittest
from pathlib import Path

import pymupdf

from samples.make_fake_pdf import make_pdf
from src.agent.pdf_reader import PdfReadError, extract_text
from src.agent.pipeline import run_agent

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class TestPdfReader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_extracts_text_from_path_and_bytes(self):
        pdf = make_pdf("Skills: Python, SQL", self.dir / "cv.pdf")
        self.assertIn("Python, SQL", extract_text(pdf))
        self.assertIn("Python, SQL", extract_text(pdf.read_bytes()))

    def test_missing_file_gives_clear_error(self):
        with self.assertRaises(PdfReadError):
            extract_text(self.dir / "not_here.pdf")

    def test_empty_pdf_gives_clear_error(self):
        empty = self.dir / "empty.pdf"
        with pymupdf.open() as doc:
            doc.new_page()
            doc.save(empty)
        with self.assertRaises(PdfReadError):
            extract_text(empty)

    def test_full_agent_from_pdf(self):
        resume_txt = (SAMPLES / "fake_resume.txt").read_text(encoding="utf-8")
        pdf = make_pdf(resume_txt, self.dir / "cv.pdf")
        result = run_agent(extract_text(pdf), (SAMPLES / "fake_job.txt").read_text(encoding="utf-8"))
        self.assertTrue(result.is_valid, result.validation_errors)
        self.assertEqual(len(result.report.matches), 5)
        self.assertEqual(len(result.ignored_job_lines), 1)



class TestPdfLimits(unittest.TestCase):
    def test_too_many_pages(self):
        from src.agent import pdf_reader
        with pymupdf.open() as doc:
            for _ in range(pdf_reader.MAX_PAGES + 1):
                doc.new_page().insert_text((50, 60), "Python")
            data = doc.tobytes()
        with self.assertRaises(PdfReadError):
            extract_text(data)

    def test_too_large(self):
        from src.agent import pdf_reader
        with self.assertRaises(PdfReadError):
            extract_text(b"%PDF" + b"0" * (pdf_reader.MAX_FILE_BYTES + 1))


if __name__ == "__main__":
    unittest.main()
