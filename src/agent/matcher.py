"""المرحلة 3: مطابقة كل متطلب مع دليل من السيرة.

نسخة بسيطة بالكلمات المفتاحية (بدون نموذج ذكاء اصطناعي):
1. نطلع الكلمات المهمة من نص المتطلب (Python، SQL، Docker...).
2. ندور على أفضل سطر في السيرة يحتوي هذه الكلمات.
3. نحكم: matched أو partial أو missing، والاقتباس هو السطر نفسه حرفيًا.

حدودها المعروفة: ما تفهم المعنى. مثلًا ما تعرف أن Flask قريب من Django.
هذا اللي راح يحسّنه النموذج الفعلي لاحقًا.
"""

import re

from .arabic import EQUIVALENTS, equivalents_of, is_arabic, normalize, strip_prefix, term_regex
from .job_parser import INJECTION_PATTERNS
from .schemas import MatchReport, MatchStatus, Requirement, RequirementMatch
from .validation import MAX_QUOTE_LENGTH

# كلمات عامة ما تدل على مهارة بعينها
STOPWORDS = {
    "a", "an", "and", "the", "of", "with", "in", "on", "for", "to", "or", "at",
    "experience", "experienced", "years", "year", "strong", "skills", "skill",
    "knowledge", "good", "solid", "ability", "familiarity", "framework", "web",
    "working", "proficiency", "understanding", "using",
    "خبرة", "في", "معرفة", "مهارات", "مهارة", "سنوات", "سنة", "و", "أو", "مع",
    "على", "من", "إلى", "عن", "أن", "قدرة", "إجادة", "جيدة", "ممتازة", "قوية", "عالية",
    "مستوى", "استخدام", "العمل", "عمل", "أدوات", "أداة", "لغة", "خبرات", "سنتين", "أكثر",
}
STOPWORDS = {normalize(w) for w in STOPWORDS}

WORD = re.compile(r"[^\W\d_][\w+#.]*")
YEARS = re.compile(r"(\d+)\s*\+?\s*(?:years?|سنوات|سنة)", re.IGNORECASE)
OR_PAIR = re.compile(r"([^\W\d_][\w+#.]*)\s+(?:or|أو|او)\s+([^\W\d_][\w+#.]*)", re.IGNORECASE)
LEADING_BULLET = re.compile(r"^(?:[-*•·]|\d+[.)])\s+")


def _clean(word: str) -> str:
    w = normalize(word).rstrip(".")
    return strip_prefix(w) if is_arabic(w) else w


def keyword_groups(text: str) -> list[set[str]]:
    """الكلمات المهمة في المتطلب، مجمّعة.

    كل مجموعة تكفي أي كلمة منها:
    - "AWS or GCP" تصير مجموعة واحدة {aws, gcp}.
    - "Python" تصير {python, بايثون}، و"تعلم الآلة" تصير {machine learning, تعلم اله}.
    """
    text = normalize(text)
    groups: list[set[str]] = []
    used: set[str] = set()  # كلمات دخلت في مجموعة جاهزة

    def add(group: set[str]) -> None:
        if group and group not in groups:
            groups.append(group)

    # 1) مصطلحات معروفة من كلمتين أو أكثر (Machine Learning، تحليل البيانات...)
    for group in EQUIVALENTS:
        for term in group:
            if " " in term and term_regex(term).search(text):
                add(set(group))
                used.update(_clean(w) for t in group for w in t.split())
                break

    # 2) "X or Y"
    for a, b in OR_PAIR.findall(text):
        pair = {_clean(a), _clean(b)} - STOPWORDS
        if pair and not pair & used:
            add(set().union(*(equivalents_of(t) for t in pair)))
            used |= pair

    # 3) باقي الكلمات، كل وحدة مع مرادفاتها
    for word in WORD.findall(text):
        w = _clean(word)
        if len(w) < 2 or w in STOPWORDS or w in used:
            continue
        add(equivalents_of(w))
    return groups


def contains_word(line: str, word: str) -> bool:
    """هل المصطلح موجود ككلمة كاملة؟ (يتجاهل اختلاف الإملاء العربي والسوابق)"""
    return term_regex(word).search(normalize(line)) is not None


def evidence_lines(resume_text: str) -> list[str]:
    """أسطر السيرة اللي ممكن نقتبس منها، بدون الأسطر المشبوهة."""
    lines = []
    for raw in resume_text.splitlines():
        line = LEADING_BULLET.sub("", raw.strip())
        if line and not INJECTION_PATTERNS.search(line):
            lines.append(line)
    return lines


def shorten(line: str, word: str) -> str:
    """نقص الاقتباس إذا كان طويلًا، مع إبقائه جزءًا حرفيًا من السطر."""
    if len(line) <= MAX_QUOTE_LENGTH:
        return line
    pos = max(line.lower().find(word.lower()), 0)
    start = max(0, pos - MAX_QUOTE_LENGTH // 2)
    return line[start:start + MAX_QUOTE_LENGTH].strip()


def match_requirement(req: Requirement, lines: list[str]) -> RequirementMatch:
    groups = keyword_groups(req.text)
    if not groups:
        return RequirementMatch(req.id, MatchStatus.MISSING, reason="لم نستطع استخراج كلمات مهمة من المتطلب.")

    def found_in(line: str) -> list[set[str]]:
        return [g for g in groups if any(contains_word(line, w) for w in g)]

    # أفضل سطر = اللي يغطي أكثر مجموعات (عند التعادل: الأول)
    best_line, best_found = None, []
    for line in lines:
        found = found_in(line)
        if len(found) > len(best_found):
            best_line, best_found = line, found

    if best_line is None:
        names = ", ".join(sorted(w for g in groups for w in g))
        return RequirementMatch(req.id, MatchStatus.MISSING, reason=f"لا يوجد ذكر لـ: {names}")

    first_word = next(iter(best_found[0]))
    missing = [g for g in groups if g not in best_found]

    # شرط عدد السنوات، مثل "2+ years"
    required_years = YEARS.search(req.text)
    if required_years:
        need = int(required_years.group(1))
        # ندور على سطر فيه الكلمة نفسها وعدد سنوات
        for line in lines:
            years = YEARS.search(line)
            if years and found_in(line):
                quote = shorten(line, first_word)
                if int(years.group(1)) >= need and not missing:
                    return RequirementMatch(req.id, MatchStatus.MATCHED, quote, f"السيرة تذكر {years.group(1)} سنوات أو أكثر.")
                return RequirementMatch(
                    req.id, MatchStatus.PARTIAL, quote,
                    f"المطلوب {need}+ سنوات، والسيرة تذكر {years.group(1)} فقط.",
                )
        return RequirementMatch(
            req.id, MatchStatus.PARTIAL, shorten(best_line, first_word),
            f"المهارة مذكورة، لكن السيرة لا توضح {need}+ سنوات خبرة.",
        )

    quote = shorten(best_line, first_word)
    if not missing:
        return RequirementMatch(req.id, MatchStatus.MATCHED, quote, "الكلمات المطلوبة موجودة في السيرة.")
    missing_names = ", ".join(sorted(w for g in missing for w in g))
    return RequirementMatch(req.id, MatchStatus.PARTIAL, quote, f"جزء من المتطلب مذكور، ولم نجد: {missing_names}")


def follow_up_question(req: Requirement, m: RequirementMatch) -> str | None:
    if m.status is MatchStatus.PARTIAL:
        return f"بخصوص «{req.text}»: {m.reason.rstrip('.')}. هل عندك تفاصيل إضافية؟"
    if m.status is MatchStatus.MISSING:
        return f"هل عندك خبرة في «{req.text}»؟ لم نجد لها ذكرًا في السيرة."
    return None


def match_requirements(requirements: list[Requirement], resume_text: str) -> MatchReport:
    lines = evidence_lines(resume_text)
    matches = [match_requirement(r, lines) for r in requirements]
    questions = [q for r, m in zip(requirements, matches) if (q := follow_up_question(r, m))]
    return MatchReport(requirements, matches, questions)

