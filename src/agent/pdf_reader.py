"""المرحلة 1: استخراج النص من ملف PDF على جهازك (بدون إنترنت)."""

from pathlib import Path

import pymupdf


class PdfReadError(Exception):
    """خطأ مفهوم للمستخدم عند قراءة PDF."""


def extract_text(source: str | Path | bytes) -> str:
    """يرجع نص كل الصفحات.

    يقبل مسار ملف، أو bytes (هذا اللي يعطيه Streamlit عند رفع ملف لاحقًا).
    """
    try:
        if isinstance(source, bytes):
            doc = pymupdf.open(stream=source, filetype="pdf")
        else:
            doc = pymupdf.open(Path(source))
    except Exception as exc:  # ملف غير موجود أو ليس PDF
        raise PdfReadError(f"تعذّر فتح ملف PDF: {exc}") from exc

    with doc:
        if doc.needs_pass:
            raise PdfReadError("الملف محمي بكلمة مرور.")
        text = "\n".join(page.get_text() for page in doc)

    if not text.strip():
        # غالبًا PDF مصوّر (صور بدون نص)، يحتاج OCR وهذا خارج نطاقنا الآن
        raise PdfReadError("لا يوجد نص قابل للاستخراج في الملف. قد يكون PDF مصوّرًا.")
    return text
