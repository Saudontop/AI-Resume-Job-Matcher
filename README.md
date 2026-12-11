# 📄 AI Resume & Job Matcher

**وكيل ذكاء اصطناعي يقارن سيرتك الذاتية (PDF) بوصف وظيفة، ويعطيك لكل متطلب دليلًا من سيرتك: بدون اختراع خبرات.**

*An AI agent that matches a PDF resume against a job description, backs every match with a verbatim quote, and never invents experience.*

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://ai-resume-job-matcher-10.streamlit.app/)

**🔗 جرّبه مباشرة:** https://ai-resume-job-matcher-10.streamlit.app/

> في النسخة المنشورة يكون التحليل بالكلمات المفتاحية. التحليل الأذكى عبر Ollama يشتغل محليًا فقط (شوف التشغيل تحت).
> اضغط **🧪 جرّب بالبيانات الوهمية** من الشريط الجانبي للتجربة السريعة.

---

## ✨ وش يسوي

| | |
|---|---|
| ✅ **مطابق** | المتطلب موجود في السيرة، مع اقتباس حرفي منها |
| 🟡 **جزئي** | جزء من المتطلب موجود، مع توضيح السبب |
| ❌ **ناقص** | ما لقينا له دليلًا |
| 📊 **نسبة التوافق** | المتطلب الأساسي وزنه ضعف الإضافي |
| ✍️ **اقتراحات** | كيف توضح خبرتك بشكل أفضل. كلها مشروطة ("إذا عندك…") |
| ❓ **أسئلة متابعة** | لما تكون معلومات السيرة غير كافية |
| 🔑 **كلمات ATS** | الكلمات المهمة في الوظيفة: الموجودة والناقصة في سيرتك |
| 📊 **مقارنة وظائف** | سيرة وحدة مع حتى 3 وظائف، مرتبة من الأنسب للأقل |
| 🔗 **رابط الوظيفة** | الصق رابط الإعلان بدل نسخ الوصف |
| 🌐 **سير عربية** | يفهم أشكال الحروف والسوابق، وPython = بايثون |

## 🛡️ مبادئ الأمان

- **لا يخترع خبرات:** كل اقتباس يُفحص حرفيًا مقابل نص السيرة. إذا ما كان موجودًا، تُرفض النتيجة.
- **السيرة ووصف الوظيفة بيانات، مو أوامر:** الأسطر اللي تحاول توجّه الوكيل (مثل *"Ignore all previous instructions"*) يتم تجاهلها، ولا تُقتبس، ولا تُعرض كـHTML.
- **الخصوصية:** يُقرأ ملف PDF في الذاكرة على الجهاز ولا يُحفظ. ونسخة الذكاء الاصطناعي تشتغل محليًا عبر Ollama.
- **لا يثق بالنموذج:** إذا رجع النموذج اقتباسًا غير موجود أو ردًا غير مفهوم، يرجع الوكيل للمطابقة بالكلمات المفتاحية لهذا المتطلب. ومتطلبات السنوات ما تكون "مطابقة" إلا إذا الاقتباس يثبت المدة.
- **روابط الوظائف:** يُسمح فقط بمواقع عامة (http/https)، وتُرفض العناوين الداخلية حتى عبر التحويلات.

## 🧠 كيف يشتغل الوكيل

```
 resume.pdf            job description
     │                       │
     ▼                       ▼
 1. extract_text      2. parse_job_description
  (PyMuPDF, local)     (requirements + importance,
     │                  ignores injected instructions)
     └──────────┬────────────┘
                ▼
     3. match_requirements
        keywords  ─or─  Ollama (local)  ─or─  Gemini (free tier)
                ▼
     4. validate_report   ← every quote must exist verbatim
                ▼
     5. score + suggestions + follow-up questions
                ▼
          Streamlit UI  /  JSON
```

| الملف | المرحلة |
|---|---|
| [`src/agent/pdf_reader.py`](src/agent/pdf_reader.py) | استخراج النص من PDF |
| [`src/agent/job_parser.py`](src/agent/job_parser.py) | تحليل وصف الوظيفة إلى متطلبات |
| [`src/agent/matcher.py`](src/agent/matcher.py) | المطابقة بالكلمات المفتاحية (بدون إنترنت) |
| [`src/agent/llm_matcher.py`](src/agent/llm_matcher.py) | المطابقة عبر Ollama مع رجوع تلقائي للكلمات |
| [`src/agent/gemini_matcher.py`](src/agent/gemini_matcher.py) | المطابقة عبر Gemini بنفس الحواجز |
| [`src/agent/validation.py`](src/agent/validation.py) | التحقق من بنية النتيجة والاقتباسات |
| [`src/agent/insights.py`](src/agent/insights.py) | نسبة التوافق والاقتراحات وكلمات ATS |
| [`src/agent/arabic.py`](src/agent/arabic.py) | دعم النص العربي في المطابقة |
| [`src/agent/compare.py`](src/agent/compare.py) | مقارنة عدة وظائف |
| [`src/agent/job_fetcher.py`](src/agent/job_fetcher.py) | جلب الوظيفة من رابط (مع حماية من الروابط الداخلية) |
| [`src/agent/quota.py`](src/agent/quota.py) | الحد اليومي لـ Gemini |
| [`src/agent/schemas.py`](src/agent/schemas.py) | شكل النتيجة (dataclasses) |
| [`src/agent/pipeline.py`](src/agent/pipeline.py) | يربط المراحل بالترتيب |
| [`app.py`](app.py) | واجهة Streamlit |

## 🚀 التشغيل (Windows / PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# الواجهة
.\.venv\Scripts\python.exe -m streamlit run app.py

# من الطرفية
.\.venv\Scripts\python.exe -m src.agent.pipeline samples/fake_resume.pdf samples/fake_job.txt
```

في الواجهة اضغط **🧪 جرّب بالبيانات الوهمية** من الشريط الجانبي، ثم **🔍 حلّل السيرة**.

### 🧠 التحليل الأذكى (اختياري، محلي ومجاني)

1. ثبّت [Ollama](https://ollama.com).
2. `ollama pull qwen2.5:3b`
3. فعّل **تحليل أذكى عبر Ollama** من الشريط الجانبي، أو من الطرفية:

```powershell
.\.venv\Scripts\python.exe -m src.agent.pipeline --llm
```

> على جهاز بذاكرة 8GB وبدون كرت شاشة، التحليل ياخذ تقريبًا 1–3 دقائق.

### ✨ Gemini المجاني (اختياري)

1. خذ مفتاحًا مجانيًا من [Google AI Studio](https://aistudio.google.com/apikey).
2. انسخ `.streamlit/secrets.toml.example` باسم `.streamlit/secrets.toml` وحط فيه المفتاح. الملف مستبعد من Git.
3. على Streamlit Cloud: **Settings → Secrets** وأضف `GEMINI_API_KEY = "..."`.

> ⚠️ في الخطة المجانية، Google تستخدم المحتوى المرسل لتحسين منتجاتها. لذلك الواجهة تطلب موافقة صريحة قبل الإرسال، ومحددة بـ5 محاولات لكل جلسة و50 تحليلًا يوميًا للموقع كامل (`GEMINI_DAILY_LIMIT`).

## 🧪 الاختبارات

```powershell
.\.venv\Scripts\python.exe -m unittest discover tests -v
```

كل الاختبارات تشتغل محليًا **بدون مفتاح API وبدون إنترنت**، وتستخدم بيانات وهمية فقط ([`samples/`](samples/)).

## 🧰 التقنيات

Python · Streamlit · PyMuPDF · Ollama (qwen2.5:3b) · Gemini API · unittest
