"""Local, explainable coverage of recognized skills in pasted job listings."""
import re
from collections import Counter
from dataclasses import dataclass

from .arabic import normalize, term_regex, equivalents_of


@dataclass
class JobListing:
    title: str
    company: str
    location: str
    snippet: str   # نص الإعلان (نص عادي)
    link: str      # معرّف الإعلان
    salary: str = ""
    posted: str = ""

SKILLS = "SQL|Python|ETL|Pandas|Git|AWS|Docker|Azure|GCP|Spark|Airflow|Excel|Power BI|Tableau|Java|JavaScript|React|HTML|CSS|Flask|Django|REST API|SAP|ERP|CRM|SEO|Google Ads|Figma|AutoCAD|Revit|IFRS|Marketing|Accounting|Sales|Customer Service|Project Management|Machine Learning|Data Analysis|Kubernetes|Linux|C++|C#|Oracle|Payroll|Recruitment|Nursing|Logistics|Procurement|Cybersecurity".split("|")
ALIASES = {"AWS": ["Amazon Web Services", "Amazon S3", "Amazon EC2", "Amazon RDS"], "Power BI": ["PowerBI", "باور بي آي"],
           "Azure": ["Microsoft Azure", "أزور"], "GCP": ["Google Cloud Platform", "Google Cloud"],
           "SQL": ["MySQL", "PostgreSQL", "T-SQL"], "Docker": ["دوكر"],
           "JavaScript": ["جافا سكربت", "جافاسكريبت"], "Recruitment": ["توظيف"], "Payroll": ["رواتب"], "Nursing": ["تمريض"],
           "Procurement": ["مشتريات"], "Cybersecurity": ["أمن سيبراني"]}
ROLES = {
    "Data Engineer": ("مهندس بيانات", "ETL SQL Spark Airflow"),
    "Data Analyst": ("محلل بيانات", "SQL Excel Tableau Pandas"),
    "Software Engineer": ("مهندس برمجيات", "Java Python Git Django Flask"),
    "Frontend Developer": ("مطور واجهات", "React HTML CSS JavaScript"),
    "Accountant": ("محاسب", "Accounting IFRS SAP"),
    "Sales Representative": ("مندوب مبيعات", "Sales CRM"),
    "Marketing Specialist": ("أخصائي تسويق", "Marketing SEO"),
    "HR Specialist": ("أخصائي موارد بشرية", "Recruitment Payroll"),
    "Civil Engineer": ("مهندس مدني", "AutoCAD Revit"),
    "Nurse": ("ممرض", "Nursing"),
    "Customer Service": ("خدمة العملاء", ""),
    "Project Manager": ("مدير مشاريع", ""),
    "Cybersecurity Analyst": ("محلل أمن سيبراني", "Cybersecurity"),
}


def skills(text):
    text = re.sub(r"(?<!\w)و(?=[a-z])", " ", normalize(text))
    # Collapse spaced JavaScript names before checking the independent Java skill.
    text = re.sub(r"(?<!\w)(?:[وفبلك]?(?:ال)?جافا\s+سكري?بت|java\s+script)(?!\w)", "javascript", text)
    return {s for s in SKILLS if any(term_regex(t).search(text)
            for t in equivalents_of(s).union(ALIASES.get(s, [])))}


def suggest(text):
    head = normalize(text[:600])
    for title, (arabic, _) in ROLES.items():
        if any(term_regex(t).search(head) for t in (title, arabic)):
            return title
    found = skills(text)
    for skill, role in [("Customer Service", "Customer Service"), ("Project Management", "Project Manager"),
                        ("Power BI", "Data Analyst"), ("Data Analysis", "Data Analyst")]:
        if skill in found:
            return role
    scores = {title: len(found.intersection(tags.split())) for title, (_, tags) in ROLES.items()}
    return max(scores, key=scores.get) if max(scores.values()) else ""


def pasted_jobs(descriptions):
    """Use the full pasted text for scoring and keep the original order for ties."""
    jobs, seen = [], set()
    for index, value in enumerate(descriptions, 1):
        description = value.strip()
        signature = " ".join(normalize(description).split())
        if not signature or signature in seen:
            continue
        seen.add(signature)
        title, _, body = description.partition("\n")
        if len(title) > 90 or not body.strip():
            title, body = f"الإعلان {index}", description
        jobs.append(JobListing(title.strip(), "", "", body.strip(), f"manual-{index}"))
    return jobs


def repeated_gaps(rows):
    counts = Counter(skill for _, _, gaps, _ in rows for skill in set(gaps))
    return sorted(((name, count) for name, count in counts.items() if count >= 2),
                  key=lambda pair: (-pair[1], pair[0]))


def rank(text, jobs):
    found, seen, rows = skills(text), set(), []
    for job in jobs:
        if job.link in seen:
            continue
        seen.add(job.link)
        required = skills(job.title + " " + job.snippet)
        hits = sorted(required & found)
        score = round(100 * len(hits) / len(required)) if required else None
        rows.append((score, hits, sorted(required - found), job))
    def order(row):
        score, hits, gaps, _ = row
        if len(hits) + len(gaps) < 3:
            return (1, 0, 0)
        return (0, -score, -len(hits))
    return sorted(rows, key=order)


DEMO = [
    JobListing("مهندس بيانات مبتدئ", "مدار التجريبية", "الرياض", "Python · SQL · ETL · AWS · Airflow", "demo1"),
    JobListing("محلل بيانات", "روافد التجريبية", "جدة", "SQL · Python · Power BI", "demo2"),
    JobListing("مطور تطبيقات", "نواة التجريبية", "الخبر", "Python · Django · Docker · Git", "demo3"),
]
