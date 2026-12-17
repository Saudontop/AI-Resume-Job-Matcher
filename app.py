"""واجهة Streamlit للوكيل.

التشغيل:
    .\\.venv\\Scripts\\python.exe -m streamlit run app.py

الواجهة ما فيها أي منطق تحليل: كل الشغل في src/agent/،
والواجهة بس تستقبل الملفات وتعرض النتيجة.
"""

import html
import json
from pathlib import Path

import streamlit as st

from src.agent.compare import compare_jobs
from src.agent.jobs_view import show_jobs
from src.agent.gemini_matcher import DEFAULT_GEMINI_MODEL, get_api_key
from src.agent.job_fetcher import JobFetchError, fetch_job_text
from src.agent.insights import ats_coverage, ats_keywords, generate_suggestions, match_score
from src.agent.llm_matcher import DEFAULT_MODEL, is_available
from src.agent.pdf_reader import PdfReadError, extract_text
from src.agent.pipeline import run_agent
from src.agent.quota import DailyQuota
from src.agent.schemas import Importance, MatchStatus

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

COLORS = {MatchStatus.MATCHED: "#3FB68B", MatchStatus.PARTIAL: "#D9A440", MatchStatus.MISSING: "#D9605F"}
KIND_ICON = {"add": "➕", "clarify": "✏️", "wording": "🔤"}


def esc(text: str) -> str:
    """نص السيرة والوظيفة بيانات: نحوّله لنص آمن قبل عرضه داخل HTML."""
    return html.escape(text or "")


@st.cache_data(ttl=30, show_spinner=False)
def ollama_ready() -> bool:
    return is_available()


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


def load_job_from_url() -> None:
    """يُستدعى عند ضغط زر الجلب، قبل رسم خانة الوصف، فنقدر نعبّيها."""
    url = st.session_state.get("job_url", "").strip()
    st.session_state.job_url_error = None
    if not url:
        return
    try:
        st.session_state.job_text = fetch_job_text(url)
    except JobFetchError as exc:
        st.session_state.job_url_error = str(exc)


mode = st.radio("اختر الخدمة", ["قارن وخصّص سيرتك", "مطابقة مع وصف وظيفي"], horizontal=True, label_visibility="collapsed")
if mode == "قارن وخصّص سيرتك":
    show_jobs(SAMPLES / "fake_resume.pdf", gemini_key(), gemini_daily_quota, GEMINI_LIMIT_PER_SESSION)
    st.stop()

# ---------- الشريط الجانبي ----------
with st.sidebar:
    st.header("⚙️ الإعدادات")
    ready = ollama_ready()
    key = gemini_key()
    engines = {"keywords": "🔤 كلمات مفتاحية (سريع، بدون إنترنت)"}
    if ready:
        engines["ollama"] = f"🧠 Ollama على جهازك ({DEFAULT_MODEL})"
    if key:
        engines["gemini"] = f"✨ Gemini المجاني ({DEFAULT_GEMINI_MODEL})"
    engine = st.radio("طريقة التحليل", list(engines), format_func=engines.get)

    gemini_consent = False
    if engine == "gemini":
        # تنبيه الخصوصية يبقى (من حق المستخدم يعرف وين تروح بياناته)، بس بشكل هادئ
        st.caption(
            "🔒 مع Gemini يُرسل النص إلى Google، وفي الخطة المجانية قد يُستخدم لتحسين منتجاتها. "
            "لا ترفع معلومات حساسة."
        )
        gemini_consent = st.checkbox("أوافق على الإرسال إلى Google")
        used = st.session_state.get("gemini_used", 0)
        st.caption(f"المحاولات المتبقية: {GEMINI_LIMIT_PER_SESSION - used} من {GEMINI_LIMIT_PER_SESSION}")
    st.divider()
    if st.button("🧪 جرّب بالبيانات الوهمية", width="stretch"):
        st.session_state.job_text = (SAMPLES / "fake_job.txt").read_text(encoding="utf-8")
        st.session_state.job_text_2 = (SAMPLES / "fake_job_2.txt").read_text(encoding="utf-8")
        st.session_state.use_sample_resume = True
    st.divider()
    st.caption("🔒 الملف يُقرأ في الذاكرة فقط ولا يُحفظ. الوكيل لا يخترع خبرات: كل اقتباس يُفحص حرفيًا مقابل السيرة.")

# ---------- الرأس ----------
st.markdown(
    """<div class="hero"><h1>📄 مطابقة السيرة الذاتية مع الوظيفة</h1>
<p>ارفع سيرتك والصق وصف الوظيفة: نطلع لك المتطلبات المطابقة والناقصة، مع اقتراحات لتحسين سيرتك.</p>
<div class="badges"><span class="badge">🛡️ ما يخترع خبرات</span><span class="badge">🌐 عربي وإنجليزي</span>
<span class="badge">🔑 كلمات ATS</span><span class="badge">⚡ مجاني</span></div></div>""",
    unsafe_allow_html=True,
)

# ---------- المدخلات ----------
st.session_state.setdefault("job_text", "")
st.session_state.setdefault("job_text_2", "")
st.session_state.setdefault("job_text_3", "")
st.session_state.setdefault("use_sample_resume", False)

col_resume, col_job = st.columns(2, gap="large")
with col_resume:
    uploaded = st.file_uploader("📎 السيرة الذاتية (PDF)", type=["pdf"])
    if st.session_state.use_sample_resume and uploaded is None:
        st.info("سيتم استخدام السيرة الوهمية (samples/fake_resume.pdf)")
with col_job:
    url_col, btn_col = st.columns([4, 1], vertical_alignment="bottom")
    url_col.text_input("🔗 رابط الوظيفة (اختياري)", key="job_url", placeholder="https://...")
    btn_col.button("جلب", on_click=load_job_from_url, width="stretch")
    if st.session_state.get("job_url_error"):
        st.error(st.session_state.job_url_error)
    job_text = st.text_area("📝 وصف الوظيفة", key="job_text", height=200,
                            placeholder="الصق وصف الوظيفة هنا، والأفضل يكون فيه نقاط للمتطلبات...")
    with st.expander("📊 قارن مع وظائف ثانية (اختياري)"):
        st.caption("نرتّب الوظائف من الأنسب لسيرتك للأقل. المقارنة بالكلمات المفتاحية للكل عشان تكون عادلة.")
        extra_jobs = [
            st.text_area("الوظيفة 2", key="job_text_2", height=120),
            st.text_area("الوظيفة 3", key="job_text_3", height=120),
        ]

if st.button("🔍 حلّل السيرة", type="primary", width="stretch"):
    if uploaded is not None:
        pdf_source = uploaded.getvalue()
    elif st.session_state.use_sample_resume:
        pdf_source = SAMPLES / "fake_resume.pdf"
    else:
        st.error("ارفع ملف السيرة الذاتية أولًا.")
        st.stop()
    if not job_text.strip():
        st.error("الصق وصف الوظيفة أولًا.")
        st.stop()

    try:
        resume_text = extract_text(pdf_source)
    except PdfReadError as exc:
        st.error(str(exc))
        st.stop()

    if engine == "gemini":
        if not gemini_consent:
            st.error("لازم توافق على الإرسال إلى Google من الشريط الجانبي، أو اختر طريقة تحليل ثانية.")
            st.stop()
        if st.session_state.get("gemini_used", 0) >= GEMINI_LIMIT_PER_SESSION:
            st.error("خلصت محاولات Gemini لهذه الجلسة. استخدم الكلمات المفتاحية.")
            st.stop()
        if gemini_daily_quota().try_consume():
            st.session_state.gemini_used = st.session_state.get("gemini_used", 0) + 1
        else:
            # حد اليوم للموقع كامل خلص: نكمل بالكلمات المفتاحية بدون ما نوقف الزائر
            engine = "keywords"
            st.info("Gemini وصل حده اليومي، فاستخدمنا التحليل السريع. جرّب Gemini بكرة.")

    hint = {"ollama": " (Ollama قد يأخذ دقيقة أو أكثر)", "gemini": " (Gemini)"}.get(engine, "")
    with st.spinner("الوكيل يحلل..." + hint):
        result = run_agent(resume_text, job_text, engine=engine, gemini_api_key=key)
    st.session_state.result = result
    others = [j for j in extra_jobs if j.strip()]
    st.session_state.comparison = compare_jobs(resume_text, [job_text, *others]) if others else None
    st.session_state.suggestions = generate_suggestions(result.report, resume_text)
    st.session_state.ats = ats_keywords(result.report.requirements, resume_text)

# ---------- النتيجة ----------
result = st.session_state.get("result")
if result:
    report = result.report
    by_id = {r.id: r for r in report.requirements}
    counts = {s: sum(m.status is s for m in report.matches) for s in MatchStatus}
    score = match_score(report)

    st.write("")
    if score is None:
        st.warning("ما لقينا متطلبات في وصف الوظيفة. تأكد أن المتطلبات مكتوبة كنقاط (- أو •).")
        st.stop()

    color = "#3FB68B" if score >= 70 else "#D9A440" if score >= 40 else "#D9605F"
    c_score, c1, c2, c3 = st.columns([1.4, 1, 1, 1], gap="medium")
    c_score.markdown(
        f"""<div class="score-box"><div class="score-num" style="color:{color}">{score}%</div>
<div class="score-label">نسبة التوافق</div>
<div class="bar"><div style="width:{score}%;background:{color}"></div></div></div>""",
        unsafe_allow_html=True,
    )
    for col, status, label in [(c1, MatchStatus.MATCHED, "✅ مطابق"), (c2, MatchStatus.PARTIAL, "🟡 جزئي"),
                               (c3, MatchStatus.MISSING, "❌ ناقص")]:
        col.markdown(f'<div class="stat"><b style="color:{COLORS[status]}">{counts[status]}</b>{label}</div>',
                     unsafe_allow_html=True)

    comparison = st.session_state.get("comparison")
    if comparison:
        st.write("")
        st.markdown("#### 📊 مقارنة الوظائف")
        st.dataframe(
            [{"الوظيفة": r.title, "التوافق": r.score or 0, "✅": r.matched, "🟡": r.partial,
              "❌": r.missing, "كلمات ATS": f"{r.ats}%" if r.ats is not None else "—"} for r in comparison],
            hide_index=True, width="stretch",
            column_config={"التوافق": st.column_config.ProgressColumn("التوافق", format="%d%%", min_value=0, max_value=100)},
        )
        # العنوان من نص المستخدم: نعرضه كنص آمن بدل Markdown
        st.markdown(f'<div class="reason">🏆 الأنسب لسيرتك: <b>{esc(comparison[0].title)}</b>. '
                    'التفاصيل تحت للوظيفة الأولى.</div>', unsafe_allow_html=True)

    st.write("")
    suggestions = st.session_state.get("suggestions", [])
    ats = st.session_state.get("ats", [])
    tab_res, tab_sug, tab_ats, tab_q, tab_more = st.tabs([
        "📋 النتيجة", f"✍️ اقتراحات ({len(suggestions)})", "🔑 كلمات ATS",
        f"❓ أسئلة المتابعة ({len(report.follow_up_questions)})", "⬇️ تفاصيل وتنزيل",
    ])

    with tab_res:
        order = {MatchStatus.MATCHED: 0, MatchStatus.PARTIAL: 1, MatchStatus.MISSING: 2}
        for m in sorted(report.matches, key=lambda m: order[m.status]):
            req = by_id[m.requirement_id]
            tag = ('<span class="tag">أساسي</span>' if req.importance is Importance.REQUIRED
                   else '<span class="tag opt">إضافي</span>')
            quote = f'<div class="quote">“{esc(m.evidence_quote)}”</div>' if m.evidence_quote else ""
            st.markdown(
                f"""<div class="card" style="--c:{COLORS[m.status]}">
<div class="title">{esc(m.requirement_id)} · {esc(req.text)} {tag}</div>{quote}
<div class="reason">{esc(m.reason)}</div></div>""",
                unsafe_allow_html=True,
            )

    with tab_sug:
        if not suggestions:
            st.success("سيرتك تغطي كل المتطلبات، ما عندنا اقتراحات 👏")
        else:
            st.caption("الاقتراحات مشروطة: أضف فقط الشي اللي عندك فعلًا. ما نكتب لك خبرة ما سويتها.")
            for s in suggestions:
                req = by_id[s.requirement_id]
                st.markdown(
                    f"""<div class="card" style="--c:#4F46E5"><div class="title">{KIND_ICON[s.kind]} {esc(req.text)}</div>
<div>{esc(s.text)}</div></div>""",
                    unsafe_allow_html=True,
                )
            with st.expander("📋 نسخ كل الاقتراحات"):
                st.code("\n".join(f"- {s.text}" for s in suggestions), language=None)

    with tab_ats:
        coverage = ats_coverage(ats)
        if coverage is None:
            st.info("ما لقينا كلمات مهمة في وصف الوظيفة.")
        else:
            st.markdown(f"**تغطية الكلمات المفتاحية: {coverage}%**")
            st.caption("أنظمة الفرز الآلي (ATS) تبحث عن نفس كلمات الوظيفة حرفيًا. "
                       "أضف الناقصة فقط إذا عندك الخبرة فعلًا، وبنفس كتابتها.")
            col_ok, col_missing = st.columns(2)
            ordered = sorted(ats, key=lambda k: k.importance is not Importance.REQUIRED)
            with col_ok:
                st.markdown("##### ✅ موجودة في سيرتك")
                chips = "".join(f'<span class="chip ok">{esc(k.term)}</span>' for k in ordered if k.found)
                st.markdown(chips or "—", unsafe_allow_html=True)
            with col_missing:
                st.markdown("##### ❌ ناقصة")
                chips = "".join(
                    f'<span class="chip miss">{esc(k.term)}'
                    f'{"" if k.importance is Importance.REQUIRED else " · إضافي"}</span>'
                    for k in ordered if not k.found
                )
                st.markdown(chips or "ولا كلمة 👏", unsafe_allow_html=True)

    with tab_q:
        if report.follow_up_questions:
            for q in report.follow_up_questions:
                st.markdown(f'<div class="card" style="--c:#7C3AED">{esc(q)}</div>', unsafe_allow_html=True)
        else:
            st.success("ما فيه أسئلة متابعة.")

    with tab_more:
        if result.is_valid:
            st.success("✔ التحقق: النتيجة سليمة وكل الاقتباسات موجودة حرفيًا في السيرة.")
        else:
            st.error("التحقق فشل:\n\n" + "\n".join(f"- {e}" for e in result.validation_errors))
        # الملاحظات التقنية (رجوع للكلمات المفتاحية، حد Gemini...) ما تُعرض للزوار:
        # النتيجة سليمة في كل الحالات. تبقى في ملف JSON وفي تشغيل الطرفية للمطوّر.
        if result.ignored_job_lines:
            st.caption(f"🛡️ تم تجاهل {len(result.ignored_job_lines)} سطر في وصف الوظيفة لأنه يبدو تعليمات للوكيل.")
        data = report.to_dict()
        data["score"] = score
        data["notes"] = result.notes
        data["ignored_job_lines"] = result.ignored_job_lines
        data["suggestions"] = [s.__dict__ for s in suggestions]
        data["ats_keywords"] = [{"term": k.term, "found": k.found, "importance": k.importance.value} for k in ats]
        st.download_button(
            "⬇️ تنزيل النتيجة (JSON)", json.dumps(data, ensure_ascii=False, indent=2),
            file_name="match_report.json", mime="application/json",
        )
