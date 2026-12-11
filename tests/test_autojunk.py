import unittest
try:
    from .test_fixes_0_1_2 import TestFixes as _Base
except ImportError:  # CI runs discover -s tests (no package parent)
    from test_fixes_0_1_2 import TestFixes as _Base


def big_page():
    filler = " ".join(
        f"Section {i}: the quick brown fox jumps over the lazy dog while clients retry requests and servers log events number {i}."
        for i in range(30))
    key = "Crawlers SHOULD NOT use the cached version for more than 24 hours, unless the robots.txt file is unreachable."
    return "<html><body><p>" + filler + "</p><p>" + key + "</p><p>" + filler[::-1][:900] + "</p></body></html>"


class TestAutojunk(_Base):
    """Pages >= 200 chars: difflib autojunk used to misalign the fuzzy window."""
    PAGE = big_page()

    def test_page_is_large(self):
        self.assertGreater(len(self.PAGE), 2000)

    def test_typo_supported(self):
        r = self.check(self.PAGE, "SHOULD NOT use the cached verison for more than 24 hours")
        self.assertEqual(r["verdict"], "supported", r)

    def test_changed_number_unsupported(self):
        r = self.check(self.PAGE, "SHOULD NOT use the cached version for more than 48 hours")
        self.assertEqual(r["verdict"], "unsupported", r)

    def test_dropped_negation_unsupported(self):
        r = self.check(self.PAGE, "SHOULD use the cached version for more than 24 hours")
        self.assertEqual(r["verdict"], "unsupported", r)

    def test_unsupported_has_context(self):
        r = self.check(self.PAGE, "SHOULD NOT use the cached version for more than 48 hours")
        self.assertTrue(r.get("excerpt_context"), r)


del _Base
if __name__ == "__main__":
    unittest.main()
