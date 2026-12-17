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


THEMES = {
    "بحري": ("#172c4c", "#126667", "#167777", "sans-serif", 11, 1.5),
    "كلاسيكي": ("#171717", "#222222", "#454545", "serif", 11.5, 1.45),
    "مختصر": ("#352665", "#533b91", "#8066c4", "sans-serif", 10.5, 1.3),
}


def resume_pdf(text, theme="بحري", *, letter=False):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines or len(text) > 50000:
        raise ValueError("راجع نص السيرة قبل التصدير. الحد الأقصى ٥٠ ألف حرف.")
    primary, accent, rule, font, size, leading = THEMES[theme]
    blocks = []
    if letter:
        blocks.append('<div style="height:4pt;background-color:' + rule + ';margin-bottom:28pt"></div>')
    for i, line in enumerate(lines):
        section = line.rstrip(":").casefold() in SECTIONS
        tag = "h1" if not i and len(line) <= 85 and not section else "h2" if section else "p"
        if letter:
            tag = "p"
        rtl = bool(re.search(r"[ء-ي]", line))
        align, direction = ("left", "rtl") if rtl else ("left", "ltr")
        content = escape(re.sub(r"([^\s]{62})(?=\S)", r"\1 ", line))
        blocks.append(f'<{tag} dir="{direction}" style="text-align:{align}">{content}</{tag}>')
    gap = 13 if letter else 3 if theme == "مختصر" else 5
    css = f"""
    body {{font-family:{font};color:#23344c;margin:0;font-size:{12 if letter else size}pt}}
    h1 {{color:{primary};font-size:{18 if theme=="مختصر" else 22}pt;margin:0 0 12pt;
        padding-bottom:7pt;border-bottom:2pt solid {rule}}}
    h2 {{color:{accent};font-size:14pt;margin:{8 if theme=="مختصر" else 12}pt 0 5pt;page-break-after:avoid}}
    p {{margin:0 0 {gap}pt;line-height:{1.7 if letter else leading}}}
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
            if letter and len(doc) == 1:
                break
            page.insert_text((45, 818), f"{page.number+1} / {len(doc)}", fontsize=9, color=(.3,.4,.5))
        return doc.tobytes(garbage=4, deflate=True)
