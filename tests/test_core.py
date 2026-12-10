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
    requested = []
    def do_GET(self):
        Handler.requested.append(self.path)
        if self.path == "/robots.txt":
            body, code = b"User-agent: citecheck/0.1\nDisallow: /blocked", 200
        elif self.path == "/blocked":
            body, code = b"not allowed", 200
        elif self.path == "/ok":
            body, code = b"<html><title>Fixture</title><p>Evidence says the sky is blue.</p></html>", 200
        elif self.path == "/long":
            body, code = ("<p>" + "lorem ipsum " * 60 + "needle phrase " + "dolor sit " * 60 + "</p>").encode(), 200
        elif self.path == "/pay":
            body, code = b"<html>Subscribe to continue reading</html>", 200
        elif self.path == "/tagged":
            body, code = b'<p>specified by RFC 7159 (which obsoletes <a href="x">RFC 4627</a>) and by ECMA-404</p>', 200
        elif self.path == "/longpage":
            body, code = ("<p>" + "lorem ipsum dolor sit amet " * 80 + "The quick brown fox jumps over the lazy dog near the river bank today. " + "consectetur adipiscing elit " * 80 + "</p>").encode(), 200
        elif self.path == "/aboutpaywalls":
            body, code = b"<p>An essay about the paywall debate in news. Readers hate every paywall.</p>", 200
        elif self.path == "/realwall":
            body, code = b'<div class="paywall">Subscribe to read more</div><p>teaser</p>', 200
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
        before = len(Handler.requested)
        first = verify_citations([{"url": self.base + "/blocked", "excerpt": "not allowed"}], allow_private=True)["citations"][0]
        second = verify_citations([{"url": self.base + "/blocked", "excerpt": "not allowed"}], allow_private=True)["citations"][0]
        seen = Handler.requested[before:]
        self.assertEqual(first["verdict"], "unverifiable: blocked by robots.txt")
        self.assertEqual(second["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/blocked", seen)

    def test_excerpt_matches(self):
        result = verify_citations([{"url": self.base + "/ok", "excerpt": "Evidence says the sky is blue."}], allow_private=True)
        self.assertEqual(result["citations"][0]["verdict"], "supported")
    def test_excerpt_mismatch_is_unsupported(self):
        result = verify_citations([{"url": self.base + "/ok", "excerpt": "Cats live on Mars"}], allow_private=True)
        self.assertEqual(result["citations"][0]["verdict"], "unsupported")
    def test_context_exact_match(self):
        item = verify_citations([{"url": self.base + "/ok", "excerpt": "sky is blue"}], allow_private=True)["citations"][0]
        self.assertEqual(item["excerpt_context"], "fixture evidence says the sky is blue.")
    def test_context_similarity_match(self):
        item = verify_citations([{"url": self.base + "/ok", "excerpt": "Fixture Evidence says the sky is blu."}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "supported")
        self.assertIn("evidence says the sky is blue", item["excerpt_context"])
    def test_context_unsupported_has_closest_candidate(self):
        item = verify_citations([{"url": self.base + "/ok", "excerpt": "Evidence says the sea is green"}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "unsupported")
        self.assertIn("evidence says the s", item["excerpt_context"])
    def test_context_capped_with_ellipsis(self):
        item = verify_citations([{"url": self.base + "/long", "excerpt": "needle phrase"}], allow_private=True)["citations"][0]
        self.assertEqual(len(item["excerpt_context"]), 240)
        self.assertTrue(item["excerpt_context"].startswith("…") and item["excerpt_context"].endswith("…"))
        self.assertIn("needle phrase", item["excerpt_context"])
    def test_context_null_without_page_text(self):
        for path in ("/gone", "/pay"):
            item = verify_citations([{"url": self.base + path, "excerpt": "x"}], allow_private=True)["citations"][0]
            self.assertIsNone(item["excerpt_context"])
    def test_dead_url_unreachable(self):
        result = verify_citations([{"url": self.base + "/gone", "excerpt": "x"}], allow_private=True)
        self.assertEqual(result["citations"][0]["verdict"], "unreachable")
    def test_no_excerpt_unverifiable_and_redirect_recorded(self):
        item = verify_citations([{"url": self.base + "/redirect"}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "unverifiable")
        self.assertEqual(item["redirects"], [self.base + "/ok"])
    def test_tag_boundary_punctuation_matches(self):
        item = verify_citations([{"url": self.base + "/tagged", "excerpt": "specified by RFC 7159 (which obsoletes RFC 4627) and by ECMA-404"}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "supported")
    def test_similarity_fallback_fires_on_long_page(self):
        near = "The quick brown fox jumps over the lazy dog near the river bnk today."
        item = verify_citations([{"url": self.base + "/longpage", "excerpt": near}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "supported")
    def test_similarity_fallback_rejects_different_text_on_long_page(self):
        item = verify_citations([{"url": self.base + "/longpage", "excerpt": "A slow green turtle walks under the tall mountain peak slowly."}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "unsupported")
    def test_page_mentioning_paywall_is_not_unverifiable(self):
        hit = verify_citations([{"url": self.base + "/aboutpaywalls", "excerpt": "Readers hate every paywall."}], allow_private=True)["citations"][0]
        miss = verify_citations([{"url": self.base + "/aboutpaywalls", "excerpt": "Cats live on Mars"}], allow_private=True)["citations"][0]
        self.assertEqual(hit["verdict"], "supported")
        self.assertEqual(miss["verdict"], "unsupported")
    def test_real_paywall_marker_still_unverifiable_when_no_match(self):
        item = verify_citations([{"url": self.base + "/realwall", "excerpt": "full article text here"}], allow_private=True)["citations"][0]
        self.assertEqual(item["verdict"], "unverifiable")
    def test_private_url_blocked(self):
        item = verify_citations([{"url": "http://127.0.0.1/"}])["citations"][0]
        self.assertEqual(item["verdict"], "unreachable")
        self.assertIn("private", item["error"].lower())

PAGE = b"<html><p>Evidence says the sky is blue.</p></html>"


class RobotsOrigin:
    """One local origin with its own robots.txt. Port is the cache key."""

    def __init__(self, robots_body, robots_status=200, drop_robots=False):
        self.robots_body = robots_body.encode() if isinstance(robots_body, str) else robots_body
        self.robots_status = robots_status
        self.drop_robots = drop_robots
        self.hits = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                outer.hits.append(self.path)
                if self.path.split("?", 1)[0] == "/robots.txt":
                    if outer.drop_robots:
                        self.connection.close()
                        return
                    body, code = outer.robots_body, outer.robots_status
                else:
                    body, code = PAGE, 200
                self.send_response(code)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self._handler = Handler

    def __enter__(self):
        self.server = HTTPServer(("127.0.0.1", 0), self._handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.thread.join()

    def check(self, path, excerpt="Evidence says the sky is blue."):
        return verify_citations([{"url": self.base + path, "excerpt": excerpt}], allow_private=True)["citations"][0]


class TestRobotsMatching(unittest.TestCase):
    def test_product_token_without_version_blocks_and_does_not_fetch(self):
        with RobotsOrigin("User-agent: citecheck\nDisallow: /\n") as origin:
            item = origin.check("/page")
        self.assertEqual(item["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/page", origin.hits)

    def test_versioned_mixed_case_user_agent_matches_product_token(self):
        with RobotsOrigin("User-agent: CiteCheck/9.9\nDisallow: /\n") as origin:
            item = origin.check("/page")
        self.assertEqual(item["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/page", origin.hits)

    def test_shorter_or_longer_token_does_not_match(self):
        for agent in ("cite", "citecheckbot"):
            with self.subTest(agent=agent):
                with RobotsOrigin(f"User-agent: {agent}\nDisallow: /\n") as origin:
                    item = origin.check("/page")
                self.assertEqual(item["verdict"], "supported")
                self.assertIn("/page", origin.hits)

    def test_star_group_applies_only_when_no_specific_match(self):
        body = "User-agent: otherbot\nDisallow: /\n\nUser-agent: *\nDisallow: /secret\n"
        with RobotsOrigin(body) as origin:
            blocked = origin.check("/secret")
            allowed = origin.check("/ok")
        self.assertEqual(blocked["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/secret", origin.hits)
        self.assertEqual(allowed["verdict"], "supported")
        self.assertIn("/ok", origin.hits)
        self.assertEqual(origin.hits.count("/robots.txt"), 1)

    def test_specific_group_beats_star_and_longest_rule_wins(self):
        body = (
            "User-agent: *\nDisallow: /\n\n"
            "User-agent: citecheck\n"
            "Allow: /example/page/\n"
            "Disallow: /example/page/disallowed.gif\n"
        )
        with RobotsOrigin(body) as origin:
            gif = origin.check("/example/page/disallowed.gif")
            other = origin.check("/example/page/other.txt")
            outside = origin.check("/other")
        self.assertEqual(gif["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/example/page/disallowed.gif", origin.hits)
        self.assertEqual(other["verdict"], "supported")
        self.assertIn("/example/page/other.txt", origin.hits)
        self.assertEqual(outside["verdict"], "supported")
        self.assertIn("/other", origin.hits)

    def test_equal_length_allow_wins(self):
        with RobotsOrigin("User-agent: citecheck\nDisallow: /foo\nAllow: /foo\n") as origin:
            item = origin.check("/foo")
        self.assertEqual(item["verdict"], "supported")
        self.assertIn("/foo", origin.hits)

    def test_end_anchor_and_wildcard(self):
        body = "User-agent: citecheck\nDisallow: /exact$\nDisallow: /img/*.gif$\n"
        with RobotsOrigin(body) as origin:
            exact = origin.check("/exact")
            longer = origin.check("/exact/more")
            gif = origin.check("/img/a.gif")
            png = origin.check("/img/a.png")
        self.assertEqual(exact["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/exact", origin.hits)
        self.assertEqual(longer["verdict"], "supported")
        self.assertEqual(gif["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/img/a.gif", origin.hits)
        self.assertEqual(png["verdict"], "supported")

    def test_missing_robots_allows_fetch(self):
        with RobotsOrigin("", robots_status=404) as origin:
            item = origin.check("/page")
        self.assertEqual(item["verdict"], "supported")
        self.assertIn("/page", origin.hits)

    def test_robots_client_error_allows_fetch(self):
        with RobotsOrigin("", robots_status=403) as origin:
            item = origin.check("/page")
        self.assertEqual(item["verdict"], "supported")
        self.assertIn("/page", origin.hits)

    def test_robots_5xx_disallows_without_fetching_page(self):
        with RobotsOrigin("nope", robots_status=503) as origin:
            item = origin.check("/page")
        self.assertEqual(item["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/page", origin.hits)

    def test_robots_connection_drop_disallows_without_fetching_page(self):
        with RobotsOrigin("", drop_robots=True) as origin:
            item = origin.check("/page")
        self.assertEqual(item["verdict"], "unverifiable: blocked by robots.txt")
        self.assertNotIn("/page", origin.hits)


if __name__ == "__main__": unittest.main()
