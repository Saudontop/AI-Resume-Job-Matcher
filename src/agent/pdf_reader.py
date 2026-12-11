"""المرحلة 1: استخراج النص من ملف PDF على جهازك (بدون إنترنت)."""

from pathlib import Path

import pymupdf


# حدود تحمي الموقع من ملفات ضخمة أو خبيثة (السيرة العادية صفحة إلى ثلاث)
MAX_FILE_BYTES = 5 * 1024 * 1024   # 5 ميجا
MAX_PAGES = 10
MAX_TEXT_CHARS = 50_000


class PdfReadError(Exception):
    """خطأ مفهوم للمستخدم عند قراءة PDF."""


def extract_text(source: str | Path | bytes) -> str:
    """يرجع نص كل الصفحات.

    يقبل مسار ملف، أو bytes (هذا اللي يعطيه Streamlit عند رفع ملف لاحقًا).
    """
    size = len(source) if isinstance(source, bytes) else (Path(source).stat().st_size if Path(source).exists() else 0)
    if size > MAX_FILE_BYTES:
        raise PdfReadError("الملف كبير جدًا. الحد الأقصى 5 ميجا.")

    try:
        if isinstance(source, bytes):
            doc = pymupdf.open(stream=source, filetype="pdf")
        else:
            doc = pymupdf.open(Path(source))
    except Exception as exc:  # ملف غير موجود أو ليس PDF
        raise PdfReadError("تعذّر فتح الملف. تأكد أنه PDF سليم.") from exc

    with doc:
        if doc.needs_pass:
            raise PdfReadError("الملف محمي بكلمة مرور.")
        if doc.page_count > MAX_PAGES:
            raise PdfReadError(f"الملف فيه {doc.page_count} صفحة. الحد الأقصى {MAX_PAGES} صفحات للسيرة.")
        text = "\n".join(page.get_text() for page in doc)[:MAX_TEXT_CHARS]

    if not text.strip():
        # غالبًا PDF مصوّر (صور بدون نص)، يحتاج OCR وهذا خارج نطاقنا الآن
        raise PdfReadError("لا يوجد نص قابل للاستخراج في الملف. قد يكون PDF مصوّرًا.")
    return text
