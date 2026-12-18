import unittest

from citecheck.citecheck import normalize, _window_similarity


class CjkPunctFold(unittest.TestCase):
    def test_fullstop_variants(self):
        a = normalize("これは試験です．")
        self.assertEqual(a, normalize("これは試験です。"))
        self.assertEqual(a, normalize("これは試験です."))

    def test_comma_and_dash_variants(self):
        self.assertEqual(normalize("A－B ，C"), normalize("A-B,C"))
        self.assertEqual(normalize("A、B"), normalize("A,B"))
        self.assertEqual(normalize("A，B"), normalize("A,B"))

    def test_fullwidth_ascii_folds(self):
        self.assertEqual(normalize("ＡＢＣ　ｄｅｆ"), normalize("abc def"))

    def test_changed_digit_still_fails(self):
        self.assertNotEqual(normalize("売上は１２０円です。"), normalize("売上は１３０円です。"))
        self.assertEqual(_window_similarity(normalize("Sales were 120 units，ok．"), normalize("Sales were 130 units, ok.")), 0.0)

    def test_negation_guard_kept(self):
        self.assertEqual(_window_similarity(normalize("It is not safe，really．"), normalize("It is safe, really.")), 0.0)

    def test_fullwidth_digits_equal_ascii(self):
        self.assertEqual(normalize("１２０"), normalize("120"))


if __name__ == "__main__":
    unittest.main()
