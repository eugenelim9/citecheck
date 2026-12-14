import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from citecheck import verify_citations
from citecheck import citecheck as cc


def serve(status=200, body="<p>The quick brown fox jumps over the lazy dog today.</p>"):
    hits = []
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == "/robots.txt":
                self.send_response(404); self.end_headers(); return
            hits.append(self.path)
            self.send_response(status); self.send_header("Content-Type", "text/html"); self.end_headers()
            self.wfile.write(body.encode())
    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, hits


class TestFetchOnce(unittest.TestCase):
    def test_two_excerpts_one_url_one_fetch(self):
        s, hits = serve()
        try:
            u = f"http://127.0.0.1:{s.server_port}/p"
            r = verify_citations([{"url": u, "excerpt": "quick brown fox jumps"}, {"url": u, "excerpt": "lazy dog today"}, {"url": u, "excerpt": "nothing like this appears anywhere zzz"}], allow_private=True, min_host_interval=0)["citations"]
        finally:
            s.shutdown()
        self.assertEqual(len(hits), 1)
        self.assertEqual([x["verdict"] for x in r], ["supported", "supported", "unsupported"])

    def test_403_429_unreachable_clear_error_fetched_once(self):
        for code in (403, 429):
            s, hits = serve(status=code)
            try:
                u = f"http://127.0.0.1:{s.server_port}/p"
                r = verify_citations([{"url": u, "excerpt": "a b c d e"}, {"url": u, "excerpt": "f g h i j"}], allow_private=True, min_host_interval=0)["citations"]
            finally:
                s.shutdown()
            self.assertEqual(len(hits), 1)
            for x in r:
                self.assertEqual(x["verdict"], "unreachable")
                self.assertEqual(x["http_status"], code)
                self.assertEqual(x["error"], f"blocked or rate-limited (HTTP {code})")


class TestPacing(unittest.TestCase):
    def test_same_host_spaced_with_mock_clock(self):
        s, hits = serve()
        now = [100.0]
        sleeps = []
        def sleep(d): sleeps.append(d); now[0] += d
        try:
            base = f"http://127.0.0.1:{s.server_port}"
            with mock.patch.object(cc, "_clock", lambda: now[0]), mock.patch.object(cc, "_sleep", sleep):
                verify_citations([{"url": base + "/a", "excerpt": "x"}, {"url": base + "/b", "excerpt": "x"}, {"url": base + "/c", "excerpt": "x"}], allow_private=True, min_host_interval=2.0)
        finally:
            s.shutdown()
        self.assertEqual(len(hits), 3)
        self.assertEqual(sleeps, [2.0, 2.0])

    def test_default_interval_is_one_second(self):
        self.assertEqual(cc.MIN_HOST_INTERVAL, 1.0)


if __name__ == "__main__":
    unittest.main()
