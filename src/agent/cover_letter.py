"""Bilingual application letters based only on applicant-confirmed evidence."""


def build_letter(name: str, role: str, company: str | None, evidence: str,
                 language: str = "ar") -> str:
    """Keep the applicant's example verbatim, with no guessed credentials."""
    for field, value in (("name", name), ("role", role), ("evidence", evidence)):
        if not value or not value.strip():
            raise ValueError(f"{field} must not be empty")
    if language not in ("ar", "en"):
        raise ValueError("language must be ar or en")
    name, role, company = name.strip(), role.strip(), (company or "").strip()
    if language == "ar":
        at_company = f" لدى {company}" if company else ""
        lines = [
            "السلام عليكم ورحمة الله وبركاته،",
            f"أتقدم لشغل وظيفة {role}{at_company}. أود أن أشارككم مثالًا من خبرتي يرتبط بمتطلبات هذه الوظيفة.",
            evidence,
            "يسعدني أن أناقش معكم كيف أستطيع توظيف هذه الخبرة لخدمة فريقكم. شكرًا لوقتكم واهتمامكم.",
            "مع خالص التحية،\n" + name,
        ]
    else:
        at_company = f" at {company}" if company else ""
        lines = [
            "Dear Hiring Manager,",
            f"I am applying for the {role} position{at_company}. One example from my experience illustrates what I could bring to your team.",
            evidence,
            "I would welcome the opportunity to discuss how this experience could support your team’s goals. Thank you for considering my application.",
            "Sincerely,\n" + name,
        ]
    return "\n\n".join(lines)
