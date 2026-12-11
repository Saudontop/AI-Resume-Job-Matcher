"""التحقق من نتيجة الوكيل (الحاجز / guardrail).

لا نثق بما يقوله الوكيل، بل نتحقق منه. الدالة ترجع قائمة أخطاء:
قائمة فارغة تعني أن النتيجة سليمة.
"""

import re

from .schemas import MatchReport, MatchStatus

MAX_QUOTE_LENGTH = 200  # الاقتباس يجب أن يكون قصيرًا


def _normalize(text: str) -> str:
    """توحيد المسافات وحالة الأحرف.

    نص PDF المستخرج فيه أسطر جديدة ومسافات مكررة في أماكن عشوائية،
    فنحوّل أي مجموعة مسافات إلى مسافة واحدة قبل المقارنة.
    """
    return re.sub(r"\s+", " ", text).strip().casefold()


def validate_report(report: MatchReport, resume_text: str) -> list[str]:
    errors: list[str] = []
    resume_normalized = _normalize(resume_text)

    # 1) معرّفات المتطلبات يجب ألا تتكرر
    requirement_ids = [req.id for req in report.requirements]
    duplicates = {rid for rid in requirement_ids if requirement_ids.count(rid) > 1}
    for rid in sorted(duplicates):
        errors.append(f"معرّف متطلب مكرر: {rid}")

    # 2) كل متطلب له نتيجة واحدة بالضبط، ولا توجد نتيجة لمتطلب غير معروف
    match_ids = [m.requirement_id for m in report.matches]
    for rid in set(requirement_ids):
        count = match_ids.count(rid)
        if count == 0:
            errors.append(f"{rid}: لا توجد له نتيجة")
        elif count > 1:
            errors.append(f"{rid}: له {count} نتائج بدل نتيجة واحدة")
    for rid in set(match_ids) - set(requirement_ids):
        errors.append(f"{rid}: نتيجة لمتطلب غير موجود في القائمة")

    # 3) قواعد كل نتيجة حسب حالتها
    for m in report.matches:
        rid = m.requirement_id

        if not isinstance(m.status, MatchStatus):
            errors.append(f"{rid}: حالة غير مسموحة: {m.status!r}")
            continue

        quote = (m.evidence_quote or "").strip()

        if m.status in (MatchStatus.MATCHED, MatchStatus.PARTIAL) and not quote:
            errors.append(f"{rid}: الحالة {m.status.value} تحتاج اقتباسًا من السيرة")
        if m.status is MatchStatus.PARTIAL and not m.reason.strip():
            errors.append(f"{rid}: المطابقة الجزئية تحتاج سببًا")
        if m.status is MatchStatus.MISSING and quote:
            errors.append(f"{rid}: الحالة missing يجب ألا يكون معها اقتباس")

        if quote:
            if len(quote) > MAX_QUOTE_LENGTH:
                errors.append(f"{rid}: الاقتباس أطول من {MAX_QUOTE_LENGTH} حرفًا")
            # أهم قاعدة: منع اختراع الخبرات
            if _normalize(quote) not in resume_normalized:
                errors.append(f"{rid}: الاقتباس غير موجود في السيرة: {quote!r}")

    # 4) إذا كانت هناك فجوات فلا بد من أسئلة متابعة
    has_gaps = any(
        m.status in (MatchStatus.PARTIAL, MatchStatus.MISSING) for m in report.matches
    )
    if has_gaps and not report.follow_up_questions:
        errors.append("توجد متطلبات جزئية أو ناقصة بدون أسئلة متابعة")

    return errors
