"""ينشئ samples/fake_resume.pdf من samples/fake_resume.txt (بيانات وهمية للاختبار).

التشغيل:
    .\\.venv\\Scripts\\python.exe samples\\make_fake_pdf.py
"""

from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent


def make_pdf(text: str, out_path: Path) -> Path:
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((50, 60), text, fontsize=10)
        doc.save(out_path)
    return out_path


if __name__ == "__main__":
    out = make_pdf((HERE / "fake_resume.txt").read_text(encoding="utf-8"), HERE / "fake_resume.pdf")
    print(f"تم إنشاء: {out}")
