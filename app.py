"""واجهة Streamlit: صفحة وحدة لمقارنة الإعلانات وتخصيص السيرة.

التشغيل:
    .\\.venv\\Scripts\\python.exe -m streamlit run app.py

الواجهة ما فيها أي منطق تحليل: كل الشغل في src/agent/،
والواجهة بس تستقبل الملفات وتعرض النتيجة.
"""

from pathlib import Path

import streamlit as st

from src.agent.gemini_matcher import get_api_key
from src.agent.jobs_view import show_jobs
from src.agent.quota import DailyQuota

SAMPLES = Path(__file__).resolve().parent / "samples"

st.set_page_config(page_title="AI Resume & Job Matcher", page_icon="📄", layout="wide")

# ---------- التنسيق ----------
st.markdown(
    """
<style>
:root {
    --bg: #0B0F1A; --panel: #131A2B; --panel-2: #0F1524; --border: rgba(148,163,184,.12);
    --text: #D4D8E0; --muted: #8B95A7; --accent: #8B5CF6; --accent-2: #22D3EE;
}
.stApp {
    background:
        radial-gradient(1000px 500px at 100% -10%, rgba(139,92,246,.08), transparent 60%),
        radial-gradient(800px 400px at -10% 10%, rgba(34,211,238,.04), transparent 60%),
        var(--bg);
    font-family: "Segoe UI", Tahoma, system-ui, sans-serif;
}
.block-container {max-width: 1120px; padding-top: 2rem;}
/* إخفاء عناصر Streamlit الافتراضية اللي مالها داعي للزوار */
[data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], footer {display: none !important;}
header[data-testid="stHeader"] {background: transparent;}
.stApp [data-testid="stMarkdownContainer"], .stTextArea, .stTextInput, .stAlert, [data-testid="stSidebar"] {
    direction: rtl; text-align: right;
}
[data-testid="stSidebar"] {background: var(--panel-2); border-left: 1px solid var(--border);}

[data-testid="stRadio"] [role="radiogroup"] {direction:rtl;flex-wrap:wrap}
.stTextArea textarea {unicode-bidi:plaintext;text-align:start}
.stTextInput input[placeholder="https://..."] {direction:ltr;text-align:left}
/* الرأس */
.hero {
    position: relative; overflow: hidden; direction: rtl;
    background: linear-gradient(135deg, #3E2F7F 0%, #2F3B85 55%, #1D5568 100%);
    color: #EEF0F6; padding: 2rem 2.2rem; border-radius: 22px; margin-bottom: 1.6rem;
    box-shadow: 0 16px 40px -24px rgba(0,0,0,.7);
}
.hero h1 {color: #F1F2F7; font-size: 2rem; font-weight: 800; margin: 0 0 .4rem 0; padding: 0;}
.hero p {margin: 0; opacity: .8; font-size: 1.02rem;}
.badges {margin-top: 1rem;}
.badge {display: inline-block; background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.14);
        padding: .25rem .7rem; border-radius: 99px; font-size: .82rem; margin-left: .4rem; backdrop-filter: blur(6px);}

/* الأزرار والحقول */
.stButton > button, .stDownloadButton > button {border-radius: 12px; font-weight: 700; transition: all .15s ease;}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6D4FD6, #4F52C9); border: none;
    box-shadow: 0 8px 20px -12px rgba(0,0,0,.6);
}
.stButton > button:hover {transform: translateY(-1px);}
.stTextArea textarea, .stTextInput input {border-radius: 12px !important;}
[data-testid="stFileUploaderDropzone"] {border-radius: 14px; border: 1.5px dashed rgba(139,92,246,.45); background: rgba(139,92,246,.05);}

/* النتيجة */
.panel, .score-box, .stat, .card {
    background: linear-gradient(180deg, rgba(255,255,255,.03), rgba(255,255,255,.01)), var(--panel);
    border: 1px solid var(--border); box-shadow: 0 10px 30px -15px rgba(0,0,0,.6);
}
.score-box {border-radius: 20px; padding: 1.4rem; text-align: center; direction: rtl;}
.score-num {font-size: 3.2rem; font-weight: 800; line-height: 1; letter-spacing: -1px;}
.score-label {color: var(--muted); margin-top: .35rem;}
.bar {height: 10px; background: rgba(148,163,184,.15); border-radius: 99px; margin-top: .9rem; overflow: hidden;}
.bar > div {height: 100%; border-radius: 99px; opacity: .85;}
.stat {border-radius: 16px; padding: 1rem; text-align: center; color: var(--muted);}
.stat b {display: block; font-size: 1.9rem; font-weight: 800;}
.card {
    border-radius: 16px; padding: 1rem 1.2rem; margin-bottom: .8rem; direction: rtl;
    border-right: 4px solid var(--c); transition: transform .15s ease, border-color .15s ease;
}
.card:hover {transform: translateX(-2px); border-color: rgba(139,92,246,.35);}
.card .title {font-weight: 700; margin-bottom: .35rem; color: var(--text);}
.tag {font-size: .72rem; padding: .12rem .55rem; border-radius: 99px; margin-right: .4rem;
      background: rgba(139,92,246,.12); color: #A99BE0; font-weight: 700;}
.tag.opt {background: rgba(148,163,184,.14); color: var(--muted);}
.quote {background: rgba(2,6,23,.6); border: 1px solid var(--border); border-radius: 10px; padding: .5rem .8rem; margin: .45rem 0;
        direction: ltr; text-align: left; font-family: Consolas, "Cascadia Code", monospace; font-size: .88rem; color: #B4BDCB;}
.reason {color: var(--muted); font-size: .92rem;}
.chip {display: inline-block; padding: .3rem .8rem; margin: .2rem; border-radius: 99px; font-size: .88rem; font-weight: 700;}
.chip.ok {background: rgba(16,185,129,.10); color: #6CC9A1; border: 1px solid rgba(16,185,129,.2);}
.chip.miss {background: rgba(239,68,68,.09); color: #E08A8A; border: 1px solid rgba(239,68,68,.2);}

/* التبويبات */
.stTabs [data-baseweb="tab-list"] {gap: .3rem; border-bottom: 1px solid var(--border);}
.stTabs [data-baseweb="tab"] {border-radius: 10px 10px 0 0; padding: .5rem 1rem;}
</style>
""",
    unsafe_allow_html=True,
)


def gemini_key() -> str | None:
    """المفتاح من .streamlit/secrets.toml محليًا، أو من Secrets في Streamlit Cloud، أو من متغير البيئة."""
    try:
        secret = st.secrets.get("GEMINI_API_KEY")
    except Exception:  # ما فيه ملف secrets أصلًا
        secret = None
    return get_api_key(secret)


GEMINI_LIMIT_PER_SESSION = 5  # حماية الحد المجاني من الاستهلاك


def secret(name: str, default):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


@st.cache_resource
def gemini_daily_quota() -> DailyQuota:
    """عداد واحد مشترك لكل الزوار (cache_resource = نسخة وحدة للسيرفر كله)."""
    return DailyQuota(int(secret("GEMINI_DAILY_LIMIT", 50)))


show_jobs(SAMPLES / "fake_resume.pdf", gemini_key(), gemini_daily_quota, GEMINI_LIMIT_PER_SESSION)
