import json
import threading
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, HTTPServer

from citecheck import verify_citations
from citecheck.mcp_server import main


class TestMCPInputValidation(unittest.TestCase):
    def test_malformed_citations_return_invalid_params(self):
        for citations in ("not-an-array", [None], {"url": "https://example.com"}, ["bad"]):
            with self.subTest(citations=citations):
                request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "verify_citations", "arguments": {"citations": citations}}}
                output = StringIO()
                with patch("sys.stdin", StringIO(json.dumps(request) + "\n")), redirect_stdout(output):
                    main()
                self.assertEqual(json.loads(output.getvalue())["error"]["code"], -32602)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/robots.txt":
            body, code = b"User-agent: citecheck/0.1\nDisallow: /blocked", 200
        elif self.path == "/blocked":
            body, code = b"not allowed", 200
        elif self.path == "/ok":
            body, code = b"<html><title>Fixture</title><p>Evidence says the sky is blue.</p></html>", 200
        elif self.path == "/pay":
            body, code = b"<html>Subscribe to continue reading</html>", 200
        elif self.path == "/redirect":
            self.send_response(302); self.send_header("Location", "/ok"); self.end_headers(); return
        else:
            body, code = b"missing", 404
        self.send_response(code); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers(); self.wfile.write(body)
    def log_message(self, *args): pass


class TestVerify(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True); cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls): cls.server.shutdown(); cls.thread.join()
    def test_robots_disallow_blocks_and_is_cached(self):
        first = verify_citations([{"url": self.base + "/blocked", "excerpt": "not allowed"}], allow_private=True)["citations"][0]
        second = verify_citations([{"url": self.base + "/blocked", "excerpt": "not allowed"}], allow_private=True)["citations"][0]
        self.assertEqual(first["verdict"], "unverifiable: blocked by robots.txt")
        self.assertEqual(second["verdict"], "unverifiable: blocked by robots.txt")

    def test_excerpt_matches(self):
        result = verify_citations([{"url": self.base + "/ok", "excerpt": "Evidence says the sky is blue."}], allow_private=True)
        self.assertEqual(result["citations"][0]["verdict"], "supported")
    def test_excerpt_mismatch_is_unsupported(self):
        result = verify_citations([{"url": self.base + "/ok", "excerpt": "Cats live on Mars"}], allow_private=True)
        self.assertEqual(result["citations"][0]["verdict"], "unsupported")
    def test_dead_url_unreachable(self):
        result = verify_citations([{"url": self.base + "/gone", "excerpt": "x"}], allow_private=True)
        self.assertEqual(result["citations"][0]["verdict"], "unreachable")
    def test_no_excerpt_unverifiable_and_redirect_recorded(self):
        item = verify_citations([{"url": self.base + "/redirect"}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "unverifiable")
        self.assertEqual(item["redirects"], [self.base + "/ok"])
    def test_private_url_blocked(self):
        item = verify_citations([{"url": "http://127.0.0.1/"}])["citations"][0]
        self.assertEqual(item["verdict"], "unreachable")
        self.assertIn("private", item["error"].lower())

if __name__ == "__main__": unittest.main()
