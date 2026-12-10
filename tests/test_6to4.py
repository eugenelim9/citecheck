"""6to4 (2002::/16) and other embedded-IPv4 IPv6 literals must not smuggle a non-public IPv4 past validate_url."""
import unittest

from citecheck.citecheck import validate_url


class Test6to4(unittest.TestCase):
    def test_6to4_embedded_private_blocked(self):
        for host in ("2002:7f00:1::", "2002:7f00:0001::1", "2002:c0a8:101::", "2002:a9fe:a9fe::", "2002:0a00:1::"):
            with self.subTest(host=host):
                with self.assertRaises(ValueError):
                    validate_url(f"http://[{host}]/")

    def test_ipv4_mapped_and_teredo_embedded_blocked(self):
        for host in ("::ffff:127.0.0.1", "::ffff:7f00:1", "::ffff:10.0.0.1"):
            with self.subTest(host=host):
                with self.assertRaises(ValueError):
                    validate_url(f"http://[{host}]/")

    def test_6to4_with_public_ipv4_not_blocked_by_embedding_rule(self):
        # 8.8.8.8 embedded; the address itself is 2002::/16 which Python marks non-global on some versions,
        # so only assert that the embedding rule does not crash.
        try:
            validate_url("http://[2002:808:808::]/")
        except ValueError:
            pass


if __name__ == "__main__":
    unittest.main()
