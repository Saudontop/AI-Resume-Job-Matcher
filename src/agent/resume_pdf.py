"""Typeset editable resume text in memory, without loading external assets."""
from html import escape
from io import BytesIO
import re
import pymupdf as pdf

SECTIONS = {"الخبرات", "الخبرة العملية", "الخبرات العملية", "التعليم", "المؤهلات", "المهارات",
            "المهارات التقنية", "النبذة المهنية", "الملخص المهني", "المشاريع", "الشهادات",
            "اللغات", "الدورات", "التدريب", "experience", "work experience", "professional experience",
            "education", "skills", "technical skills", "summary", "profile", "professional summary",
            "projects", "certifications", "languages", "training", "awards"}


def resume_pdf(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines or len(text) > 50000:
        raise ValueError("راجع نص السيرة قبل التصدير. الحد الأقصى ٥٠ ألف حرف.")
    blocks = []
    for i, line in enumerate(lines):
        section = line.rstrip(":").casefold() in SECTIONS
        tag = "h1" if not i and len(line) <= 85 and not section else "h2" if section else "p"
        rtl = bool(re.search(r"[ء-ي]", line))
        align, direction = ("left", "rtl") if rtl else ("left", "ltr")
        content = escape(re.sub(r"([^\s]{62})(?=\S)", r"\1 ", line))
        blocks.append(f'<{tag} dir="{direction}" style="text-align:{align}">{content}</{tag}>')
    css = """
    body {font-family:sans-serif;color:#23344c;margin:0;font-size:11pt}
    h1 {color:#172c4c;font-size:21pt;margin:0 0 12pt;padding-bottom:7pt;border-bottom:2pt solid #167777}
    h2 {color:#126667;font-size:14pt;margin:12pt 0 5pt;page-break-after:avoid}
    p {margin:0 0 5pt;line-height:1.5}
    """
    story = pdf.Story(html="".join(blocks), user_css=css)
    buf = BytesIO()
    writer = pdf.DocumentWriter(buf)
    paper = pdf.paper_rect("a4")
    area = paper + (45, 45, -45, -47)
    for _ in range(30):
        device = writer.begin_page(paper)
        more, _ = story.place(area)
        story.draw(device)
        writer.end_page()
        if not more:
            break
    writer.close()
    if more:
        raise ValueError("تعذّر تنسيق النص في ٣٠ صفحة. اختصره وحاول مجددًا.")
    with pdf.open(stream=buf.getvalue(), filetype="pdf") as doc:
        for page in doc:
            page.insert_text((45, 818), f"{page.number+1} / {len(doc)}", fontsize=9, color=(.3,.4,.5))
        return doc.tobytes(garbage=4, deflate=True)
