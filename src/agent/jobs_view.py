"""Compare pasted listings and prepare a tailored resume locally."""
from html import escape
import streamlit as st
from .discovery import DEMO, pasted_jobs, rank, repeated_gaps, skills
from .pdf_reader import extract_text, PdfReadError
from .resume_editor import editor

STYLE = """
<style>
.block-container {max-width:950px;padding-top:2.6rem}
.hero {margin-bottom:0;padding:1.6rem 1.8rem}
.hero small {display:block;color:#bdeee9;margin-bottom:.45rem}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stLayoutWrapper"] {min-width:0}
[data-testid="stSelectbox"],[data-testid="stToggle"],[data-testid="stFileUploader"],
[data-testid="stMultiSelect"] {direction:rtl;text-align:right}
[data-testid="stFileUploaderDropzone"] {direction:ltr}
[data-testid="stLinkButton"] a {width:100%;min-height:46px;border-radius:12px;background:#433782;color:#fff}
.stButton button {min-height:46px}
.job-head {display:flex;align-items:center;justify-content:space-between;gap:12px;overflow-wrap:anywhere}
.job-name {font-size:1.28rem;font-weight:700;color:#f3f6ff;line-height:1.45}
.job-meta,.job-copy {color:#bdc9e0;font-size:.94rem;overflow-wrap:anywhere}
.job-score {width:76px;height:76px;flex:none;border-radius:50%;display:grid;place-items:center;
background:conic-gradient(#70e1c3 var(--fill),#303c59 0);direction:ltr}
.job-score b {width:66px;line-height:66px;text-align:center;border-radius:50%;background:#151d33;color:white;font-size:1.1rem}
.job-skills {margin-top:12px;border-top:1px solid #2b3652;padding:10px 0 12px;line-height:2}
.job-skills bdi {display:inline-block;line-height:1.5;margin:3px;padding:3px 9px;background:#123b39;color:#9ae5d0;border-radius:9px;font-size:.87rem}
.job-skills .gap bdi {background:#3c302b;color:#ffca9b}
.job-copy {margin:8px 0 12px;line-height:1.6;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.job-note {color:#ffca9b;font-size:.88rem}
[class*="st-key-listing_"] {background:#151d33;border-radius:18px;border:1px solid #2b3652;padding:20px}
@media(max-width:600px){
 .hero {padding:1.1rem}.hero h1{font-size:1.45rem}.hero p{font-size:.92rem}
 .job-name {font-size:1.07rem}.job-score {width:62px;height:62px}
 .job-score b {width:54px;line-height:54px;font-size:.98rem}
 [class*="st-key-listing_"]{padding:14px}
}
</style>
"""


def card_html(score, hits, gaps, job):
    count = len(hits) + len(gaps)
    def tags(items):
        return "".join(f"<bdi>{escape(item)}</bdi>" for item in items)

    meta = " · ".join(f"<bdi>{escape(v)}</bdi>" for v in (job.company, job.location, job.posted) if v)
    ring = (f'<div class="job-score" style="--fill:{score}%"><b>{score}%</b></div>'
            if score is not None and count >= 3 else "")
    parts = [f'<div class="job-head"><div><div class="job-name"><bdi>{escape(job.title)}</bdi></div>'
             f'<div class="job-meta">{meta}</div></div>{ring}</div>', '<div class="job-skills">']
    if count:
        parts.append(f'<div>تطابق {len(hits)} من {count} مهارات　{tags(hits)}</div>')
        if gaps:
            parts.append(f'<div class="gap">لم تظهر في السيرة　{tags(gaps)}</div>')
    if count < 3:
        parts.append('<div class="job-note">المعلومات محدودة، راجع الإعلان الكامل قبل الحكم على التوافق.</div>')
    parts.append('</div>')
    if job.snippet and job not in DEMO:
        parts.append(f'<div class="job-copy"><bdi>{escape(job.snippet)}</bdi></div>')
    return "".join(parts)


def show_jobs(sample, key, quota, limit):
    st.markdown(STYLE + """<div class="hero"><small>مقارنة الوظائف　 /　 تخصيص السيرة</small>
<h1>أي وظيفة تناسب سيرتك؟</h1><p>ارفع سيرتك والصق وصف وظيفة أو أكثر، ثم اختر الإعلان وخصّص سيرتك له وحمّلها PDF.</p></div>""",
                unsafe_allow_html=True)
    demo = st.toggle("جرّب بسيرة وإعلانات وهمية", value=False)
    manual = not demo
    if demo:
        st.caption("معاينة تفاعلية • غيّر المهارات أو المدينة لتجربة الترتيب.")
        source = sample.read_bytes()
    else:
        st.caption("المقارنة على خادم التطبيق. لا يُرسل النص إلى Google إلا إذا اخترت تحسين الصياغة ووافقت على الإرسال.")
        upload = st.file_uploader("السيرة الذاتية • PDF حتى 5 ميجابايت", type=["pdf"], key="search_pdf")
        if not upload:
            if st.checkbox("استخدم سيرة مهندس بيانات تجريبية"):
                source = sample.read_bytes()
            else:
                st.info("ارفع سيرتك PDF (أو فعّل السيرة التجريبية) لتظهر خانات الإعلانات.")
                return
        else:
            source = upload.getvalue()
    try:
        text = extract_text(source)
    except PdfReadError as exc:
        st.error(str(exc))
        return
    resume = text
    if demo:
        available = sorted(set.union(*(skills(j.snippet) for j in DEMO)))
        chosen = st.multiselect("مهارات السيرة التجريبية", available, default=sorted(skills(text).intersection(available)))
        text = " · ".join(chosen)
        city = st.selectbox("المدينة", ["كل السعودية", "الرياض", "جدة", "الخبر"], key="demo_city")
        jobs = [j for j in DEMO if city in ("كل السعودية", j.location)]
    elif manual:
        st.caption("ضع المسمى في أول سطر ثم الوصف تحته. افصل الإعلانات بوضع كل إعلان في خانة مستقلة.")
        count = st.number_input("عدد الإعلانات", min_value=1, max_value=5, value=2, step=1)
        with st.form("compare_form", border=False):
            fields = [st.text_area(f"الإعلان {i+1}", key=f"pasted_{i}", height=130,
                                   max_chars=12000, placeholder="محلل بيانات — الرياض\nالمهارات المطلوبة SQL وExcel وPower BI")
                      for i in range(count)]
            if st.form_submit_button("قارن الإعلانات", type="primary", width="stretch"):
                st.session_state.compared_ads = fields
        descriptions = st.session_state.get("compared_ads", [])[:count]
        jobs = pasted_jobs(descriptions)
        if not jobs:
            st.info("الصق وصف وظيفة واحدة للتخصيص، أو عدة أوصاف للمقارنة، ثم اضغط «قارن الإعلانات».")
            return
        if len(jobs) < sum(bool(d.strip()) for d in descriptions):
            st.caption("استبعدنا الإعلانات المكررة من الترتيب.")
    rows = rank(text, jobs)
    st.subheader(f"نتائج البحث ({len(rows)})")
    scope = "النص الكامل الذي لصقته" if manual else "العنوان والمقتطف"
    st.caption(f"النسبة تقيس تطابق المهارات التي تعرّفنا عليها في {scope}، ولا تقدّر احتمال القبول. إذا وجدنا أقل من ٣ مهارات نعرض الإعلان في النهاية دون نسبة.")
    recurring = repeated_gaps(rows)
    if recurring:
        with st.container(border=True):
            st.markdown("**مهارات تكرّرت في الإعلانات ولم تظهر في سيرتك**")
            for name, count in recurring[:5]:
                st.markdown(f"<bdi>{escape(name)}</bdi>　·　{count} من {len(rows)}",
                            unsafe_allow_html=True)
                st.progress(count / len(rows))
            st.caption("إذا استخدمت إحدى هذه المهارات، اذكر مشروعًا طبّقتها فيه والنتيجة التي حققتها.")
    for i, (score, hits, gaps, job) in enumerate(rows):
        with st.container(key=f"listing_{i}"):
            st.markdown(card_html(score, hits, gaps, job), unsafe_allow_html=True)
            if manual:
                with st.expander("اقرأ الإعلان كاملًا"):
                    st.text(job.title + "\n" + job.snippet)
    if manual:
        editor(resume, [r[3] for r in rows], key, quota, limit)
    else:
        st.caption("لتخصيص السيرة، أوقف المعاينة وأدخل وصف الوظيفة.")
