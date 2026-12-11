"""جلب وصف الوظيفة من رابط.

⚠️ أمان: الموقع يفتح روابط يرسلها أي زائر، من سيرفرنا. فنمنع:
- أي شي غير http/https (مثل file://)
- العناوين الداخلية: localhost والشبكات الخاصة وعناوين السحابة الداخلية،
  حتى لو وصلنا لها عن طريق تحويل (redirect)
- الصفحات الكبيرة جدًا والبطيئة

نص الصفحة بيانات فقط: يمر على نفس تحليل الوظيفة اللي يتجاهل الأوامر المدسوسة.
بعض المواقع (مثل LinkedIn) تمنع القراءة الآلية أو تحتاج تسجيل دخول،
وهنا نطلب من المستخدم ينسخ الوصف يدويًا.
"""

import ipaddress
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

try:  # شهادات SSL موثوقة (تجي مع Streamlit). بدونها بعض الأجهزة ترفض مواقع https
    import certifi
    _SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:  # pragma: no cover
    _SSL_CONTEXT = ssl.create_default_context()

MAX_BYTES = 2_000_000
TIMEOUT_SECONDS = 10
USER_AGENT = "Mozilla/5.0 (compatible; ResumeJobMatcher/1.0)"


class JobFetchError(Exception):
    """رسالة مفهومة للمستخدم."""


# ---------- فحص الرابط ----------

def _is_public_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    return addr.is_global and not addr.is_multicast


def check_url(url: str) -> str:
    """يرجع الرابط إذا كان آمنًا، أو يرفع JobFetchError."""
    url = url.strip()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise JobFetchError("الرابط لازم يبدأ بـ http:// أو https://")
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise JobFetchError("ما قدرنا نلقى هذا الموقع. تأكد من الرابط.") from exc
    if not infos or not all(_is_public_ip(info[4][0]) for info in infos):
        raise JobFetchError("هذا الرابط غير مسموح.")
    return url


class _SafeRedirects(urllib.request.HTTPRedirectHandler):
    """نفحص كل تحويل (redirect) قبل ما نتبعه."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# ---------- HTML إلى نص ----------

class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "head", "nav", "footer", "form", "button"}
    BLOCK = {"p", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "tr", "ul", "ol"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip_depth += 1
        elif tag == "li":
            self.parts.append("\n- ")  # النقاط تساعد تحليل المتطلبات
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip_depth:
            self._skip_depth -= 1
        elif tag in self.BLOCK or tag == "li":
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip_depth:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    text = "\n".join(line for line in lines if line and line != "-")
    return text


# ---------- الجلب ----------

def fetch_job_text(url: str, opener: urllib.request.OpenerDirector | None = None) -> str:
    check_url(url)
    opener = opener or urllib.request.build_opener(_SafeRedirects, urllib.request.HTTPSHandler(context=_SSL_CONTEXT))
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain"})
    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            content_type = response.headers.get("Content-Type", "")
            if not any(t in content_type for t in ("text/html", "text/plain", "application/xhtml")):
                raise JobFetchError("الرابط ما هو صفحة نصية.")
            raw = response.read(MAX_BYTES + 1)
            charset = response.headers.get_content_charset() or "utf-8"
    except urllib.error.HTTPError as exc:
        raise JobFetchError(f"الموقع رفض الطلب ({exc.code}). انسخ وصف الوظيفة يدويًا.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        if isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, JobFetchError):
            raise exc.reason from exc
        raise JobFetchError("ما قدرنا نفتح الرابط. انسخ وصف الوظيفة يدويًا.") from exc
    if len(raw) > MAX_BYTES:
        raise JobFetchError("الصفحة كبيرة جدًا.")

    html = raw.decode(charset, errors="replace")
    text = html_to_text(html) if "html" in content_type else html
    if len(text.strip()) < 80:
        raise JobFetchError("الصفحة ما فيها نص كافي (يمكن تحتاج تسجيل دخول). انسخ وصف الوظيفة يدويًا.")
    return text.strip()
