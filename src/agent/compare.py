"""مقارنة سيرة وحدة مع أكثر من وظيفة، وترتيبها من الأنسب للأقل.

نستخدم المطابقة بالكلمات المفتاحية لكل الوظائف عشان تكون المقارنة عادلة
(نفس الطريقة للكل)، وسريعة، وما تستهلك حد Gemini ولا ترسل شي للإنترنت.
"""

from dataclasses import dataclass

from .insights import ats_coverage, ats_keywords, match_score
from .job_parser import parse_job_description
from .matcher import match_requirements
from .schemas import MatchStatus


@dataclass
class JobComparison:
    title: str
    score: int | None
    matched: int
    partial: int
    missing: int
    ats: int | None


def job_title(job_text: str, max_len: int = 60) -> str:
    """أول سطر غير فاضي في الوصف = عنوان الوظيفة."""
    first = next((line.strip() for line in job_text.splitlines() if line.strip()), "وظيفة بدون عنوان")
    return first if len(first) <= max_len else first[: max_len - 1] + "…"


def compare_jobs(resume_text: str, jobs: list[str]) -> list[JobComparison]:
    rows = []
    for job_text in jobs:
        requirements = parse_job_description(job_text).requirements
        report = match_requirements(requirements, resume_text)
        count = lambda s: sum(m.status is s for m in report.matches)  # noqa: E731
        rows.append(JobComparison(
            title=job_title(job_text),
            score=match_score(report),
            matched=count(MatchStatus.MATCHED),
            partial=count(MatchStatus.PARTIAL),
            missing=count(MatchStatus.MISSING),
            ats=ats_coverage(ats_keywords(requirements, resume_text)),
        ))
    # الأعلى نسبة أولًا، والوظيفة اللي ما فيها متطلبات في الآخر
    return sorted(rows, key=lambda r: -1 if r.score is None else r.score, reverse=True)
