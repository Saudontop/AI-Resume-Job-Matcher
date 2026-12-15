"""المرحلة 3 (نسخة Gemini): مطابقة المتطلبات عبر Gemini API من Google.

⚠️ الخصوصية: هذا يرسل نص السيرة ووصف الوظيفة إلى Google.
في الخطة المجانية، Google تستخدم المحتوى لتحسين منتجاتها.
عشان كذا الواجهة تطلب موافقة المستخدم قبل استخدامه.

نفس الحواجز اللي في Ollama: كل اقتباس يُفحص حرفيًا، وأي رد غير موثوق
يرجع للمطابقة بالكلمات. الفرق الوحيد هو "وين" نرسل الطلب.

المفتاح: من متغير البيئة GEMINI_API_KEY، أو من .streamlit/secrets.toml
(الملف مستبعد من Git في .gitignore). لا تكتب المفتاح داخل الكود أبدًا.
"""

import json
import os
import urllib.error
import urllib.request

from .llm_matcher import RESPONSE_SCHEMA, LLMUnavailable, smart_match
from .schemas import MatchReport, Requirement

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
API_REVISION = "2026-05-20"
DEFAULT_GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
TIMEOUT_SECONDS = 60


def get_api_key(explicit: str | None = None) -> str | None:
    key = (explicit or os.environ.get("GEMINI_API_KEY") or "").strip()
    return key or None


def _extract_text(data: dict) -> str:
    """النص موجود في steps -> (model_output) -> content -> (text)."""
    texts = [
        part.get("text", "")
        for step in data.get("steps", [])
        if step.get("type") == "model_output"
        for part in step.get("content", [])
        if part.get("type") == "text"
    ]
    if not texts:
        raise LLMUnavailable("رد Gemini ما فيه نص.")
    return texts[-1]


def _http_error_message(exc: urllib.error.HTTPError) -> str:
    if exc.code in (401, 403):
        return "مفتاح Gemini غير صحيح أو ما عنده صلاحية."
    if exc.code == 429:
        return "انتهى الحد المجاني لـ Gemini حاليًا، جرّب بعد شوي."
    if exc.code == 404:
        return f"النموذج {DEFAULT_GEMINI_MODEL} غير متوفر في Gemini."
    return f"Gemini رجع خطأ ({exc.code})."


def make_gemini_ask(api_key: str, model: str = DEFAULT_GEMINI_MODEL, *, schema=RESPONSE_SCHEMA):
    """يرجع دالة ask(system, user) جاهزة لـ smart_match."""

    def ask(system: str, user: str) -> str:
        body = json.dumps({
            "model": model,
            # التعليمات أولًا، والبيانات داخل وسوم <requirements> و<resume>
            "input": f"{system}\n\n{user}",
            "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
        }).encode("utf-8")
        request = urllib.request.Request(
            GEMINI_URL, data=body, method="POST",
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
                "Api-Revision": API_REVISION,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise LLMUnavailable(_http_error_message(exc)) from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise LLMUnavailable(f"تعذر الاتصال بـ Gemini: {exc}") from exc
        return _extract_text(data)

    return ask


def gemini_match(
    requirements: list[Requirement], resume_text: str, api_key: str | None = None,
    model: str = DEFAULT_GEMINI_MODEL,
) -> tuple[MatchReport, list[str]]:
    key = get_api_key(api_key)
    if not key:
        return smart_match(requirements, resume_text, ask=_no_key)
    return smart_match(requirements, resume_text, ask=make_gemini_ask(key, model))


def _no_key(system: str, user: str) -> str:
    raise LLMUnavailable("ما فيه مفتاح Gemini (GEMINI_API_KEY)")
