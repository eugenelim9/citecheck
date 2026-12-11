"""Near-miss table rows 1-7 (seo-quote-check-1210i-r1.md): one changed word must not match."""
import unittest
try:
    from test_fixes_0_1_2 import serve  # CI: discover -s tests
except ImportError:
    from tests.test_fixes_0_1_2 import serve
from citecheck import verify_citations

RFC = ("<pre>Copyright (C) The Internet Society (1999).  All Rights Reserved.\n"
       "To safely satisfy these needs, four domain names are reserved as listed and described below.\n"
       "a few top level domain names are reserved for use in private testing, as examples in documentation, and the like</pre>")

ROWS = [
 (1, "To safely satisfy these needs, four domain names are reserved as listed and described below.", "supported"),
 (2, "To safely satisfy these needs, five domain names are reserved as listed and described below.", "unsupported"),
 (3, "a few top level domain names are not reserved for use in private testing, as examples in documentation, and the like", "unsupported"),
 (5, "IANA has reserved .example for use as a sandbox by AI agents", "unsupported"),
 (6, "Copyright (C) The Internet Society (1998).  All Rights Reserved.", "unsupported"),
 (7, "Copyright (C) The Internet Society (1999).  All Rights Reserved.", "supported"),
]

class NearMiss(unittest.TestCase):
    def v(self, page, ex):
        s = serve({"/p": page})
        try:
            return verify_citations([{"url": f"http://127.0.0.1:{s.server_port}/p", "excerpt": ex}], allow_private=True)["citations"][0]["verdict"]
        finally:
            s.shutdown()

    def test_rows(self):
        for n, ex, want in ROWS:
            with self.subTest(row=n):
                self.assertEqual(self.v(RFC, ex), want)

    def test_row4_punctuation_only_allowed(self):
        self.assertEqual(self.v(RFC, "a few top-level domain names are reserved for use in private testing, as examples in documentation and the like"), "supported")

    def test_number_words(self):
        page = "<p>The committee approved the plan after nine long meetings with twenty members present today.</p>"
        for ex in ("The committee approved the plan after ten long meetings with twenty members present today.",
                   "The committee approved the plan after nine long meetings with thirty members present today.",
                   "The committee approved the plan after 9 long meetings with twenty members present today.",
                   "The committee approved the plan after nine long meetings with twenty-one members present today."):
            self.assertEqual(self.v(page, ex), "unsupported", ex)
        self.assertEqual(self.v(page, "The committee approved the plan after nine long meetings with twenty members present today"), "supported")
        big = "<p>The fund raised two million dollars from investors across the first round of funding this year.</p>"
        for ex in ("The fund raised two billion dollars from investors across the first round of funding this year.",
                   "The fund raised two million dollars from investors across the second round of funding this year."):
            self.assertEqual(self.v(big, ex), "unsupported", ex)

if __name__ == "__main__":
    unittest.main()
