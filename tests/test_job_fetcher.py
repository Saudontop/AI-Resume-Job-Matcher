"""اختبارات جلب الوظيفة من رابط. ما نفتح أي موقع حقيقي: الشبكة كلها وهمية."""

import io
import unittest
from email.message import Message
from unittest.mock import patch

from src.agent import job_fetcher
from src.agent.job_fetcher import JobFetchError, check_url, fetch_job_text, html_to_text
from src.agent.job_parser import parse_job_description

JOB_HTML = """<html><head><title>x</title><script>alert('x')</script></head><body>
<nav>Home | Jobs</nav>
<h1>Junior Data Engineer</h1>
<p>We are hiring a data engineer to join our analytics team in Riyadh.</p>
<h2>Requirements:</h2>
<ul><li>2+ years of experience with <b>Python</b></li><li>Strong SQL skills</li></ul>
<h2>Nice to have:</h2><ul><li>Docker</li></ul>
<footer>Copyright</footer></body></html>"""


def public_dns(*args, **kwargs):
    return [(2, 1, 6, "", ("93.184.216.34", 443))]


class FakeResponse(io.BytesIO):
    def __init__(self, body: bytes, content_type: str):
        super().__init__(body)
        self.headers = Message()
        self.headers["Content-Type"] = content_type

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, response):
        self.response = response

    def open(self, request, timeout=None):
        return self.response


class TestHtmlToText(unittest.TestCase):
    def test_list_items_become_bullets_and_scripts_removed(self):
        text = html_to_text(JOB_HTML)
        self.assertIn("- 2+ years of experience with Python", text)
        self.assertNotIn("alert", text)
        self.assertNotIn("Home | Jobs", text)

    def test_result_parses_into_requirements(self):
        reqs = parse_job_description(html_to_text(JOB_HTML)).requirements
        self.assertEqual([r.text for r in reqs],
                         ["2+ years of experience with Python", "Strong SQL skills", "Docker"])


class TestCheckUrl(unittest.TestCase):
    def test_rejects_internal_and_odd_urls(self):
        for url in ["file:///etc/passwd", "ftp://x.com", "http://localhost:8501", "http://127.0.0.1",
                    "http://10.0.0.5/admin", "http://169.254.169.254/latest/meta-data", "http://[::1]/",
                    "http://192.168.1.1", "not a url"]:
            with self.subTest(url=url), self.assertRaises(JobFetchError):
                check_url(url)

    def test_accepts_public_host(self):
        with patch.object(job_fetcher.socket, "getaddrinfo", side_effect=public_dns):
            self.assertEqual(check_url("https://jobs.example.com/123"), "https://jobs.example.com/123")

    def test_host_resolving_to_private_ip_is_rejected(self):
        private = lambda *a, **k: [(2, 1, 6, "", ("10.1.2.3", 443))]  # noqa: E731
        with patch.object(job_fetcher.socket, "getaddrinfo", side_effect=private), self.assertRaises(JobFetchError):
            check_url("https://sneaky.example.com")

    def test_redirect_to_internal_is_blocked(self):
        handler = job_fetcher._SafeRedirects()
        with self.assertRaises(JobFetchError):
            handler.redirect_request(None, None, 302, "Found", {}, "http://127.0.0.1/secret")


class TestFetch(unittest.TestCase):
    def fetch(self, body: bytes, content_type="text/html; charset=utf-8"):
        with patch.object(job_fetcher.socket, "getaddrinfo", side_effect=public_dns):
            return fetch_job_text("https://jobs.example.com/1", opener=FakeOpener(FakeResponse(body, content_type)))

    def test_fetches_html(self):
        self.assertIn("Strong SQL skills", self.fetch(JOB_HTML.encode()))

    def test_rejects_non_text(self):
        with self.assertRaises(JobFetchError):
            self.fetch(b"%PDF-1.7", "application/pdf")

    def test_empty_page_asks_to_copy_manually(self):
        with self.assertRaises(JobFetchError) as ctx:
            self.fetch(b"<html><body><div id='app'></div></body></html>")
        self.assertIn("يدويًا", str(ctx.exception))

    def test_too_large(self):
        with self.assertRaises(JobFetchError):
            self.fetch(b"a" * (job_fetcher.MAX_BYTES + 10), "text/plain")


if __name__ == "__main__":
    unittest.main()
