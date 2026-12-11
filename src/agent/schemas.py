"""شكل نتيجة الوكيل (العقد).

كل مرحلة في الوكيل، سواء كانت قواعد بسيطة أو نموذج ذكاء اصطناعي لاحقًا،
يجب أن تُخرج كائنات من هذه الأنواع. بهذا نستطيع التحقق منها وعرضها
في Streamlit بنفس الطريقة دائمًا.
"""

from dataclasses import asdict, dataclass, field
from enum import Enum


class MatchStatus(str, Enum):
    """الأحكام الثلاثة المسموحة فقط لكل متطلب."""

    MATCHED = "matched"   # يوجد دليل واضح في السيرة
    PARTIAL = "partial"   # يوجد دليل لكنه لا يغطي المتطلب كاملًا
    MISSING = "missing"   # لم نجد أي دليل


class Importance(str, Enum):
    REQUIRED = "required"    # متطلب أساسي
    PREFERRED = "preferred"  # ميزة إضافية


@dataclass
class Requirement:
    """متطلب واحد مستخرج من وصف الوظيفة."""

    id: str              # معرّف قصير مثل "R1" نربط به النتيجة
    text: str            # نص المتطلب كما فهمناه من الوصف
    importance: Importance = Importance.REQUIRED


@dataclass
class RequirementMatch:
    """حكم الوكيل على متطلب واحد."""

    requirement_id: str
    status: MatchStatus
    evidence_quote: str | None = None  # اقتباس حرفي قصير من السيرة
    reason: str = ""                   # لماذا هذا الحكم (مهم في الحالة الجزئية)


@dataclass
class MatchReport:
    """النتيجة الكاملة التي يُرجعها الوكيل."""

    requirements: list[Requirement]
    matches: list[RequirementMatch]
    follow_up_questions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """تحويل إلى قاموس جاهز لـ JSON أو للعرض في Streamlit."""
        return asdict(self)
