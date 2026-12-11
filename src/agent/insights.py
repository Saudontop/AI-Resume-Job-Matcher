"""المرحلة 5: نسبة التوافق واقتراحات تعديل السيرة.

قاعدة مهمة: الاقتراحات **مشروطة** دائمًا ("إذا عندك..."). الوكيل لا يكتب
خبرة ليست في السيرة، بل يقول لصاحبها كيف يوضح ما عنده فعلًا.
"""

from dataclasses import dataclass

from .matcher import YEARS, contains_word
from .schemas import Importance, MatchReport, MatchStatus

# وزن كل متطلب في النسبة، وقيمة كل حكم
IMPORTANCE_WEIGHT = {Importance.REQUIRED: 2, Importance.PREFERRED: 1}
STATUS_SCORE = {MatchStatus.MATCHED: 1.0, MatchStatus.PARTIAL: 0.5, MatchStatus.MISSING: 0.0}

# مصطلحات بنفس المعنى: إذا الوظيفة تستخدم واحدًا والسيرة تستخدم غيره
SYNONYM_GROUPS = [
    {"machine learning", "ml"},
    {"artificial intelligence", "ai"},
    {"deep learning", "dl"},
    {"natural language processing", "nlp"},
    {"large language models", "llm", "llms"},
    {"javascript", "js"},
    {"typescript", "ts"},
    {"kubernetes", "k8s"},
    {"postgresql", "postgres"},
    {"google cloud", "gcp"},
    {"amazon web services", "aws"},
    {"user experience", "ux"},
]


@dataclass
class Suggestion:
    requirement_id: str
    kind: str   # add | clarify | wording
    text: str


def match_score(report: MatchReport) -> int | None:
    """نسبة التوافق من 100. المتطلب الأساسي وزنه ضعف الإضافي."""
    importance = {r.id: r.importance for r in report.requirements}
    total = earned = 0.0
    for m in report.matches:
        weight = IMPORTANCE_WEIGHT[importance.get(m.requirement_id, Importance.REQUIRED)]
        total += weight
        earned += weight * STATUS_SCORE[m.status]
    return round(100 * earned / total) if total else None


def _wording_suggestion(req_id: str, req_text: str, resume_text: str) -> Suggestion | None:
    for group in SYNONYM_GROUPS:
        job_terms = [t for t in group if contains_word(req_text, t)]
        if not job_terms or any(contains_word(resume_text, t) for t in job_terms):
            continue
        resume_terms = [t for t in group if contains_word(resume_text, t)]
        if resume_terms:
            job_term, resume_term = job_terms[0], resume_terms[0]
            return Suggestion(
                req_id, "wording",
                f"الوظيفة تستخدم «{job_term}» وسيرتك تستخدم «{resume_term}». "
                f"اكتب الاثنين مثل: {job_term} ({resume_term})، لأن أنظمة الفرز الآلي (ATS) تبحث عن نفس الكلمة.",
            )
    return None


def generate_suggestions(report: MatchReport, resume_text: str) -> list[Suggestion]:
    by_id = {r.id: r for r in report.requirements}
    suggestions: list[Suggestion] = []

    for m in report.matches:
        req = by_id.get(m.requirement_id)
        if req is None or m.status is MatchStatus.MATCHED:
            continue

        # 1) اختلاف المصطلحات أهم اقتراح لأنه سهل وصادق: الخبرة موجودة بكلمة ثانية
        wording = _wording_suggestion(req.id, req.text, resume_text)
        if wording:
            suggestions.append(wording)
            continue

        optional = " (ميزة إضافية وليست شرطًا)" if req.importance is Importance.PREFERRED else ""

        if m.status is MatchStatus.MISSING:
            suggestions.append(Suggestion(
                req.id, "add",
                f"إذا عندك خبرة في «{req.text}»{optional}، أضفها في المهارات أو الخبرات "
                "مع مثال حقيقي: وش سويت، وبأي أداة، ووش كانت النتيجة.",
            ))
        elif YEARS.search(req.text):
            suggestions.append(Suggestion(
                req.id, "clarify",
                f"المتطلب «{req.text}» يحدد مدة. وضّح مدة خبرتك بالأرقام "
                "(مثل: 2023 – 2025) في كل وظيفة أو مشروع، إذا كانت أطول مما يظهر حاليًا.",
            ))
        else:
            suggestions.append(Suggestion(
                req.id, "clarify",
                f"سيرتك تغطي جزءًا من «{req.text}». إذا عندك خبرة أوسع فيه، "
                "وضّحها بمثال محدد ونتيجة قابلة للقياس.",
            ))

    return suggestions
