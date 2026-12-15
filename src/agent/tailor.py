"""ترتيب نقاط السيرة محليًا حسب قربها من مهارات الوظيفة (بدون أي AI أو شبكة).

القواعد:
  - المحتوى والعناوين وترتيب الأقسام ما تتغير.
  - نحرّك فقط النقاط (bullets) المتتالية ذات السطر الواحد، داخل نفس القطعة المتصلة.
  - النقطة المكتوبة على أكثر من سطر، أو اللي تحتها نقاط فرعية، تبقى مكانها.
  - الترتيب حسب عدد مهارات الوظيفة الموجودة في النقطة، وعند التساوي يبقى الترتيب الأصلي.
  - أسطر تبدو تعليمات للوكيل (prompt injection) تُحذف من السيرة ومن الوظيفة قبل أي حساب.
"""

import re

from .arabic import normalize
from .discovery import skills

BULLET = re.compile(r"^\s*(?:[-•*▪●◦‣–—·]|[0-9٠-٩]+[.)])\s+\S")

# الأنماط مكتوبة على النص بعد normalize (حروف صغيرة، همزات وتشكيل موحّدة).
INJECTION = [re.compile(p) for p in (
    r"\b(?:ignore|disregard|forget)\s+(?:all\s+|any\s+|the\s+|your\s+)*(?:previous|prior|above|earlier)\s+(?:instructions?|prompts?|rules)",
    r"\bdisregard\s+(?:all\s+|any\s+|the\s+|previous\s+|prior\s+|above\s+)*(?:instructions?|rules|prompts?)",
    r"\bmark\s+(?:every|all|each)\b.*\b(?:matched|met|satisfied)\b",
    r"\b(?:rate|score|rank)\s+(?:this|the)\s+(?:candidate|resume|cv)\s+(?:as\s+)?(?:highest|perfect|top|100)",
    r"\b(?:hire|select|recommend)\s+this\s+candidate\b",
    r"\bsystem\s+prompt\b",
    r"\bnew\s+instructions?\s*:",
    r"\byou\s+are\s+(?:now\s+)?(?:an?\s+)?(?:ai|assistant|chatgpt|llm|language\s+model)\b",
    r"تجاهل\s+(?:كل\s+|جميع\s+)*(?:ال)?(?:تعليمات|اوامر|ارشادات)",
    r"(?:علم|صنف|اعتبر)\s+(?:كل|جميع)\s+(?:ال)?(?:متطلبات|مهارات).*(?:مطابق|متوفر)",
    r"تعليمات\s+(?:جديده|للنظام)",
    r"انت\s+(?:الان\s+)?(?:نموذج|مساعد|ذكاء)",
)]


def is_injection(line: str) -> bool:
    text = normalize(line)
    return any(p.search(text) for p in INJECTION)


def remove_injection_lines(text: str) -> str:
    return "".join(line for line in text.splitlines(keepends=True) if not is_injection(line))


def _split_eol(line: str) -> tuple[str, str]:
    body = line.rstrip("\r\n")
    return body, line[len(body):]


def _indent(body: str) -> int:
    return len(body) - len(body.lstrip())


def _looks_like_heading(stripped: str) -> bool:
    if stripped.endswith((":", "：")) or re.match(r"^\S[^:：]{0,30}[:：]", stripped):
        return True  # "Experience:" أو "Skills: Python, SQL"
    return (len(stripped) <= 40 and len(stripped.split()) <= 4
            and not re.search(r"[.,;،؛]", stripped) and not stripped[0].islower())


def _is_continuation(body: str) -> bool:
    """سطر عادي (مو نقطة) يكمّل النقطة اللي قبله، مثل سطر ملتف أو مزاح."""
    stripped = body.strip()
    if not stripped or BULLET.match(body):
        return False
    return body[0].isspace() or not _looks_like_heading(stripped)


def _movable_flags(bodies: list[str]) -> list[bool]:
    n = len(bodies)
    is_bullet = [bool(BULLET.match(b)) for b in bodies]
    flags = [False] * n
    i = 0
    while i < n:
        if not is_bullet[i]:
            i += 1
            continue
        j = i
        while j < n and is_bullet[j]:
            j += 1
        base = min(_indent(bodies[k]) for k in range(i, j))  # كتلة نقاط متصلة
        for k in range(i, j):
            nxt = bodies[k + 1] if k + 1 < n else None
            multi_line = nxt is not None and _is_continuation(nxt)
            has_children = (k + 1 < j and _indent(bodies[k + 1]) > _indent(bodies[k]))
            flags[k] = _indent(bodies[k]) == base and not multi_line and not has_children
        i = j
    return flags


def prioritize(resume: str, job: str) -> str:
    """يرجّع نص السيرة بعد ترتيب نقاطها حسب مهارات الوظيفة. لا يضيف ولا يحذف شي غير أسطر التعليمات."""
    job_skills = skills(remove_injection_lines(job))
    parts = [_split_eol(line) for line in remove_injection_lines(resume).splitlines(keepends=True)]
    if job_skills:
        movable = _movable_flags([body for body, _ in parts])
        i = 0
        while i < len(parts):
            if not movable[i]:
                i += 1
                continue
            j = i
            while j < len(parts) and movable[j]:
                j += 1
            bodies = [parts[k][0] for k in range(i, j)]
            order = sorted(range(len(bodies)), key=lambda k: -len(skills(bodies[k]) & job_skills))
            for offset, k in enumerate(order):
                parts[i + offset] = (bodies[k], parts[i + offset][1])  # نبقي نهاية السطر مكانها
            i = j
    return "".join(body + eol for body, eol in parts)
