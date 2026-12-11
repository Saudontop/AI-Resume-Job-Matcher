"""الوكيل كاملًا: يربط المراحل الأربع بالترتيب.

    1. extract_text           PDF  ->  نص السيرة
    2. parse_job_description  نص الوظيفة  ->  قائمة متطلبات
    3. match_requirements     متطلبات + سيرة  ->  MatchReport
    4. validate_report        نتأكد أن النتيجة سليمة وما فيها اختراع

التشغيل من الطرفية:
    python -m src.agent.pipeline samples/fake_resume.pdf samples/fake_job.txt
    python -m src.agent.pipeline --llm     (المطابقة عبر Ollama المحلي)
    python -m src.agent.pipeline --gemini  (المطابقة عبر Gemini، يحتاج GEMINI_API_KEY)
"""

import sys
from dataclasses import dataclass, field
from pathlib import Path

from .job_parser import parse_job_description
from .matcher import match_requirements
from .pdf_reader import extract_text
from .schemas import MatchReport, MatchStatus
from .validation import validate_report


@dataclass
class AgentResult:
    report: MatchReport
    validation_errors: list[str] = field(default_factory=list)
    ignored_job_lines: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.validation_errors


def run_agent(
    resume_text: str, job_text: str, use_llm: bool = False,
    engine: str | None = None, gemini_api_key: str | None = None,
) -> AgentResult:
    """engine: "keywords" أو "ollama" أو "gemini". (use_llm=True تعني ollama)"""
    engine = engine or ("ollama" if use_llm else "keywords")
    parsed = parse_job_description(job_text)                     # المرحلة 2
    notes: list[str] = []
    if engine == "ollama":                                       # المرحلة 3
        from .llm_matcher import smart_match
        report, notes = smart_match(parsed.requirements, resume_text)
    elif engine == "gemini":
        from .gemini_matcher import gemini_match
        report, notes = gemini_match(parsed.requirements, resume_text, gemini_api_key)
    else:
        report = match_requirements(parsed.requirements, resume_text)
    errors = validate_report(report, resume_text)                # المرحلة 4
    return AgentResult(report, errors, parsed.ignored_lines, notes)


def load_resume(path: Path) -> str:
    """المرحلة 1: PDF عبر PyMuPDF، أو ملف نصي للتجربة السريعة."""
    if path.suffix.lower() == ".pdf":
        return extract_text(path)
    return path.read_text(encoding="utf-8")


def print_result(result: AgentResult) -> None:
    labels = {
        MatchStatus.MATCHED: "✅ مطابق",
        MatchStatus.PARTIAL: "🟡 جزئي",
        MatchStatus.MISSING: "❌ غير موجود",
    }
    report = result.report
    by_id = {r.id: r for r in report.requirements}
    for m in report.matches:
        print(f"\n{labels[m.status]}  {m.requirement_id}: {by_id[m.requirement_id].text}")
        if m.evidence_quote:
            print(f"   اقتباس: \"{m.evidence_quote}\"")
        print(f"   السبب: {m.reason}")

    if report.follow_up_questions:
        print("\nأسئلة متابعة:")
        for q in report.follow_up_questions:
            print(f"  - {q}")

    if result.ignored_job_lines:
        print("\nأسطر في وصف الوظيفة تم تجاهلها لأنها تبدو تعليمات للوكيل:")
        for line in result.ignored_job_lines:
            print(f"  ! {line}")

    if result.notes:
        print("\nملاحظات:")
        for note in result.notes:
            print(f"  * {note}")

    print("\nالتحقق:", "✔ النتيجة سليمة" if result.is_valid else result.validation_errors)


if __name__ == "__main__":
    from .pdf_reader import PdfReadError

    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if a not in ("--llm", "--gemini")]
    engine = "gemini" if "--gemini" in sys.argv else "ollama" if "--llm" in sys.argv else "keywords"
    resume_path = Path(args[0] if len(args) > 0 else "samples/fake_resume.pdf")
    job_path = Path(args[1] if len(args) > 1 else "samples/fake_job.txt")

    try:
        resume_text = load_resume(resume_path)
    except (PdfReadError, OSError) as exc:
        print(f"خطأ: {exc}")
        sys.exit(1)

    mode = {"ollama": "Ollama", "gemini": "Gemini", "keywords": "كلمات مفتاحية"}[engine]
    print(f"السيرة: {resume_path}  |  الوظيفة: {job_path}  |  {mode}")
    print_result(run_agent(resume_text, job_path.read_text(encoding="utf-8"), engine=engine))
