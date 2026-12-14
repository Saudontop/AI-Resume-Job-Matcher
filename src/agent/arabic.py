"""دعم النص العربي في المطابقة بالكلمات المفتاحية.

ثلاث مشاكل نحلها:
1. نفس الكلمة تنكتب بأشكال مختلفة: أ/إ/آ/ا، ة/ه، ى/ي، والتشكيل والتطويل.
2. السوابق: "البرمجة" و"وبرمجة" و"بالبرمجة" كلها نفس الكلمة "برمجة".
3. وصف بالإنجليزي وسيرة بالعربي (أو العكس): Python = بايثون.

التطبيع يُستخدم للمقارنة فقط. الاقتباس اللي نعرضه يبقى نص السيرة الأصلي حرفيًا.
"""

import re
import unicodedata
from functools import lru_cache

_TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")  # تشكيل + تطويل
_ARABIC_LETTER = re.compile(r"[\u0600-\u06FF]")
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_PREFIXES = ("وال", "بال", "فال", "كال", "لل", "ال")


def normalize(text: str) -> str:
    # NFKC: يحوّل أشكال الحروف الخاصة في بعض ملفات PDF (مثل ﻻ ﺑ) إلى الحروف العادية
    text = unicodedata.normalize("NFKC", text)
    text = _TASHKEEL.sub("", text).translate(_DIGITS)
    text = re.sub("[أإآٱ]", "ا", text)
    text = text.replace("ة", "ه").replace("ى", "ي")
    return text.casefold()


def is_arabic(word: str) -> bool:
    return bool(_ARABIC_LETTER.search(word))


def strip_prefix(word: str) -> str:
    """نشيل "ال" وأخواتها من بداية الكلمة العربية (إذا بقى منها 3 حروف أو أكثر)."""
    for prefix in _PREFIXES:
        if word.startswith(prefix) and len(word) - len(prefix) >= 3:
            return word[len(prefix):]
    return word


# مصطلحات بنفس المعنى بالعربي والإنجليزي (بدون "ال"، والتطبيع يتكفل بالباقي)
EQUIVALENTS: list[set[str]] = [
    {"python", "بايثون"},
    {"javascript", "جافاسكربت", "جافا سكريبت"},
    {"java", "جافا"},
    {"excel", "اكسل"},
    {"machine learning", "تعلم اله"},
    {"deep learning", "تعلم عميق"},
    {"artificial intelligence", "ذكاء اصطناعي"},
    {"data analysis", "تحليل بيانات"},
    {"database", "databases", "قواعد بيانات", "قاعده بيانات"},
    {"project management", "اداره مشاريع"},
    {"communication", "تواصل"},
    {"teamwork", "عمل جماعي"},
    {"leadership", "قياده"},
    {"english", "انجليزيه", "انجليزي"},
    {"sql", "اس كيو ال"},
    {"arabic", "عربيه", "عربي"},
    {"customer service", "خدمه عملاء"},
    {"marketing", "تسويق"},
    {"accounting", "محاسبه"},
    {"sales", "مبيعات"},
    {"problem solving", "حل مشكلات"},
]
EQUIVALENTS = [{normalize(t) for t in group} for group in EQUIVALENTS]


def equivalents_of(term: str) -> set[str]:
    term = normalize(term)
    for group in EQUIVALENTS:
        if term in group:
            return set(group)
    return {term}


@lru_cache(maxsize=2048)
def term_regex(term: str) -> re.Pattern:
    """نمط يلقى المصطلح ككلمة كاملة، ويسمح بسوابق عربية مثل ال/و/ب قبل كل كلمة عربية."""
    parts = []
    for word in normalize(term).split():
        escaped = re.escape(word)
        parts.append(f"(?:[وفبلك]?(?:ال|ل)?){escaped}" if is_arabic(word) else escaped)
    return re.compile(r"(?<!\w)" + r"\s+".join(parts) + r"(?!\w)")
