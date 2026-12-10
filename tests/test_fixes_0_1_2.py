import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from citecheck import verify_citations
from citecheck.citecheck import normalize
from citecheck.mcp_server import dispatch


def serve(routes, robots=""):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == "/robots.txt":
                self.send_response(200); self.end_headers(); self.wfile.write(robots.encode()); return
            r = routes.get(self.path)
            if isinstance(r, str) and r.startswith("http"):
                self.send_response(302); self.send_header("Location", r); self.end_headers(); return
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
            self.wfile.write((r or "").encode())
    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


class TestFixes(unittest.TestCase):
    def test_normalize_exact_no_control_chars(self):
        self.assertEqual(normalize("<a>Smith</a>, Jones"), "smith, jones")
        self.assertEqual(normalize("see <i>this</i> (<b>x</b>) ."), "see this (x).")
        self.assertNotIn("\x01", normalize("<b>a</b> . (<i>b</i>)"))

    def check(self, page, excerpt):
        s = serve({"/p": page})
        try:
            return verify_citations([{"url": f"http://127.0.0.1:{s.server_port}/p", "excerpt": excerpt}], allow_private=True)["citations"][0]
        finally:
            s.shutdown()

    def test_changed_number_not_supported(self):
        self.assertEqual(self.check("<p>Revenue grew 12 percent last year in total.</p>", "Revenue grew 42 percent last year in total.")["verdict"], "unsupported")

    def test_dropped_negation_not_supported(self):
        self.assertEqual(self.check("<p>The committee did not approve the proposal yesterday.</p>", "The committee did approve the proposal yesterday.")["verdict"], "unsupported")
        self.assertEqual(self.check("<p>The committee didn't approve the proposal yesterday.</p>", "The committee did approve the proposal yesterday.")["verdict"], "unsupported")

    def test_tolerant_match_still_works(self):
        self.assertEqual(self.check("<p>Revenue grew 12 percent last year in total.</p>", "Revenue grew 12 percent last yeer in total.")["verdict"], "supported")

    def test_redirect_target_robots_respected(self):
        b = serve({"/page": "secret page text"}, robots="User-agent: citecheck\nDisallow: /\n")
        a = serve({"/r": f"http://127.0.0.1:{b.server_port}/page"}, robots="User-agent: *\nAllow: /\n")
        try:
            r = verify_citations([{"url": f"http://127.0.0.1:{a.server_port}/r", "excerpt": "secret page text"}], allow_private=True)["citations"][0]
        finally:
            a.shutdown(); b.shutdown()
        self.assertEqual(r["verdict"], "unverifiable: blocked by robots.txt")

    def test_serverinfo_version_from_metadata(self):
        from importlib.metadata import version
        self.assertEqual(dispatch({"method": "initialize"})["serverInfo"]["version"], version("astropunch-citecheck"))


if __name__ == "__main__":
    unittest.main()
