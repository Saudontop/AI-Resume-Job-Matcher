"""البحث عن وظائف عبر Jooble (API رسمي، مفتاحه مجاني ولكل دولة مفتاح).

نرسل لـ Jooble كلمة البحث والمدينة فقط، ولا نرسل السيرة أبدًا.
الحد المجاني: 100 طلب باليوم لكل مفتاح، لذلك نحمي الموقع بـ DailyQuota في app.py.
"""

import json
import re
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from html import unescape

import certifi

API_URL = "https://jooble.org/api/{key}"
TIMEOUT_SECONDS = 15
MAX_RESULTS = 20
MAX_QUERY_LENGTH = 100


class JobSearchError(Exception):
    """رسالتها عربية وآمنة للعرض للزائر."""


@dataclass
class JobListing:
    title: str
    company: str
    location: str
    snippet: str   # مقتطف نظيف (نص عادي بدون وسوم)
    link: str      # http/https فقط
    salary: str = ""
    posted: str = ""


def _clean_text(value: object, limit: int = 300) -> str:
    text = unescape(re.sub(r"<[^>]+>", " ", str(value or "")))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def _safe_link(value: object) -> str:
    link = str(value or "").strip()
    return link if link.lower().startswith(("http://", "https://")) else ""


def parse_jobs(payload: dict) -> list[JobListing]:
    """نحوّل رد Jooble لقائمة نظيفة. نتجاهل أي وظيفة بلا عنوان أو بلا رابط سليم."""
    jobs = []
    for item in (payload.get("jobs") or [])[:MAX_RESULTS]:
        if not isinstance(item, dict):
            continue
        title, link = _clean_text(item.get("title"), 150), _safe_link(item.get("link"))
        if not title or not link:
            continue
        jobs.append(JobListing(
            title=title,
            company=_clean_text(item.get("company"), 100),
            location=_clean_text(item.get("location"), 100),
            snippet=_clean_text(item.get("snippet")),
            link=link,
            salary=_clean_text(item.get("salary"), 60),
            posted=_clean_text(item.get("updated"), 30)[:10],
        ))
    return jobs


def _post(url: str, body: dict) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS, context=context) as response:
        return json.loads(response.read().decode("utf-8"))


def search_jobs(keywords: str, location: str, api_key: str, post=_post) -> list[JobListing]:
    keywords, location = keywords.strip()[:MAX_QUERY_LENGTH], location.strip()[:MAX_QUERY_LENGTH]
    if not api_key:
        raise JobSearchError("البحث عن وظائف غير مفعّل حاليًا.")
    if not keywords:
        raise JobSearchError("اكتب كلمة للبحث، مثل مسمى وظيفي.")
    try:
        payload = post(API_URL.format(key=api_key),
                       {"keywords": keywords, "location": location, "page": "1"})
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise JobSearchError("وصل البحث للحد اليومي. جرّب بكرة.") from None
        if exc.code in (401, 403):
            raise JobSearchError("البحث عن وظائف غير متاح حاليًا.") from None
        raise JobSearchError("تعذّر البحث الآن. جرّب لاحقًا.") from None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        raise JobSearchError("تعذّر البحث الآن. جرّب لاحقًا.") from None
    if not isinstance(payload, dict):
        raise JobSearchError("رد غير متوقع من خدمة البحث.")
    return parse_jobs(payload)
