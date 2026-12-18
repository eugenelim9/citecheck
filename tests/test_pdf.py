import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

from citecheck import verify_citations
import citecheck.citecheck as core

try:
    import pypdf  # noqa: F401
    HAVE_PYPDF = True
except ImportError:
    HAVE_PYPDF = False


def make_pdf(lines):
    """Minimal one-page text PDF (Helvetica), built by hand so tests need no PDF-writing dependency."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = "BT /F1 12 Tf 14 TL 72 720 Td " + " T* ".join(f"({esc(l)}) Tj" for l in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


PDF = make_pdf(["Evidence says the sky is blue.", "Revenue grew 12 percent in 2025.", "This clause is not binding."])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/robots.txt":
            body, ctype, code = b"", "text/plain", 404
        elif self.path == "/doc.pdf":
            body, ctype, code = PDF, "application/pdf", 200
        elif self.path == "/sniffed":  # wrong content type, PDF magic bytes
            body, ctype, code = PDF, "application/octet-stream", 200
        elif self.path == "/broken.pdf":
            body, ctype, code = b"%PDF-1.4\nthis is not a real pdf", "application/pdf", 200
        elif self.path == "/page.html":
            body, ctype, code = b"<p>plain html page</p>", "text/html", 200
        else:
            body, ctype, code = b"missing", "text/plain", 404
        self.send_response(code); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(body)
    def log_message(self, *args): pass


class TestPdf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True); cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()

    def check(self, path, excerpt):
        return verify_citations([{"url": self.base + path, "excerpt": excerpt}], allow_private=True, min_host_interval=0)["citations"][0]

    @unittest.skipUnless(HAVE_PYPDF, "pypdf not installed")
    def test_pdf_quote_supported(self):
        item = self.check("/doc.pdf", "Evidence says the sky is blue.")
        self.assertEqual(item["verdict"], "supported")
        self.assertEqual(item["content_type"], "application/pdf")
        self.assertIn("sky is blue", item["excerpt_context"])

    @unittest.skipUnless(HAVE_PYPDF, "pypdf not installed")
    def test_pdf_quote_across_line_break(self):
        self.assertEqual(self.check("/doc.pdf", "the sky is blue. Revenue grew 12 percent")["verdict"], "supported")

    @unittest.skipUnless(HAVE_PYPDF, "pypdf not installed")
    def test_pdf_changed_digit_and_negation_unsupported(self):
        self.assertEqual(self.check("/doc.pdf", "Revenue grew 21 percent in 2025.")["verdict"], "unsupported")
        self.assertEqual(self.check("/doc.pdf", "This clause is binding.")["verdict"], "unsupported")

    @unittest.skipUnless(HAVE_PYPDF, "pypdf not installed")
    def test_pdf_invented_sentence_unsupported(self):
        self.assertEqual(self.check("/doc.pdf", "Cats live on Mars")["verdict"], "unsupported")

    @unittest.skipUnless(HAVE_PYPDF, "pypdf not installed")
    def test_pdf_detected_by_magic_bytes_when_content_type_wrong(self):
        self.assertEqual(self.check("/sniffed", "Evidence says the sky is blue.")["verdict"], "supported")

    @unittest.skipUnless(HAVE_PYPDF, "pypdf not installed")
    def test_corrupt_pdf_is_unverifiable_not_unsupported(self):
        item = self.check("/broken.pdf", "anything")
        self.assertEqual(item["verdict"], "unverifiable")
        self.assertIn("PDF", item["error"])

    @unittest.skipUnless(HAVE_PYPDF, "pypdf not installed")
    def test_pdf_over_page_cap_fails_closed(self):
        with patch.object(core, "MAX_PDF_PAGES", 0):
            item = self.check("/doc.pdf", "Evidence says the sky is blue.")
        self.assertEqual(item["verdict"], "unverifiable")
        self.assertIn("pages", item["error"])

    def test_missing_pypdf_gives_install_hint_and_unverifiable(self):
        with patch.dict("sys.modules", {"pypdf": None}):
            item = self.check("/doc.pdf", "Evidence says the sky is blue.")
        self.assertEqual(item["verdict"], "unverifiable")
        self.assertIn("astropunch-citecheck[pdf]", item["error"])

    def test_html_unaffected(self):
        self.assertEqual(self.check("/page.html", "plain html page")["verdict"], "supported")

    def test_pdf_text_helper_exists(self):
        self.assertTrue(callable(core.pdf_to_text))


if __name__ == "__main__":
    unittest.main()
