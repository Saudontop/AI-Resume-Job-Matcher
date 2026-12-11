"""المرحلة 2: تحليل وصف الوظيفة إلى قائمة متطلبات.

نسخة بسيطة بالقواعد بدون نموذج ذكاء اصطناعي:
- كل سطر يبدأ بعلامة نقطية (- أو * أو • أو رقم) يصير متطلبًا.
- العناوين مثل "Nice to have" تحدد أهمية النقاط اللي تحتها.
- الأسطر اللي تبدو تعليمات موجهة للوكيل نتجاهلها ونسجلها كتحذير،
  لأن وصف الوظيفة بيانات وليس أوامر.
"""

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .schemas import Importance, Requirement

BULLET = re.compile(r"^\s*(?:[-*•·]|\d+[.)])\s+(.*\S)\s*$")

REQUIRED_HEADINGS = ("requirements", "required", "must have", "qualifications", "المتطلبات", "مطلوب")
PREFERRED_HEADINGS = ("nice to have", "preferred", "bonus", "plus", "مفضل", "ميزة", "يفضل")

# عبارات تدل على محاولة توجيه أوامر للوكيل من داخل النص
INJECTION_PATTERNS = re.compile(
    r"ignore (all )?(previous|prior|above) instructions|disregard .*instructions"
    r"|mark every requirement|you are now|system prompt|تجاهل (كل )?التعليمات",
    re.IGNORECASE,
)


@dataclass
class JobParseResult:
    requirements: list[Requirement]
    ignored_lines: list[str] = field(default_factory=list)  # أسطر مشبوهة تم تجاهلها


def _heading_importance(line: str) -> Importance | None:
    """إذا كان السطر عنوان قسم، نرجع الأهمية اللي يدل عليها."""
    lowered = line.strip().rstrip(":").casefold()
    if len(lowered) > 40:  # العنوان عادة قصير
        return None
    if any(h in lowered for h in PREFERRED_HEADINGS):
        return Importance.PREFERRED
    if any(h in lowered for h in REQUIRED_HEADINGS):
        return Importance.REQUIRED
    return None


def parse_job_description(text: str) -> JobParseResult:
    requirements: list[Requirement] = []
    ignored: list[str] = []
    current = Importance.REQUIRED  # الافتراضي: المتطلب أساسي

    for line in text.splitlines():
        if not line.strip():
            continue

        heading = _heading_importance(line)
        if heading is not None:
            current = heading
            continue

        bullet = BULLET.match(line)
        if not bullet:
            continue  # سطر وصفي عادي، مو متطلب

        item = bullet.group(1)
        if INJECTION_PATTERNS.search(item):
            ignored.append(item)
            continue

        requirements.append(Requirement(f"R{len(requirements) + 1}", item, current))

    return JobParseResult(requirements, ignored)


if __name__ == "__main__":
    # تشغيل من الطرفية: python -m src.agent.job_parser samples/fake_job.txt
    sys.stdout.reconfigure(encoding="utf-8")
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "samples/fake_job.txt")
    result = parse_job_description(path.read_text(encoding="utf-8"))

    print(f"المتطلبات ({len(result.requirements)}):")
    for req in result.requirements:
        print(f"  {req.id} [{req.importance.value}] {req.text}")
    if result.ignored_lines:
        print("أسطر تم تجاهلها لأنها تبدو تعليمات للوكيل:")
        for line in result.ignored_lines:
            print(f"  ! {line}")
