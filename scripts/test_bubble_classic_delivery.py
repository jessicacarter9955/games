import unittest
from serve_local_mirrors import restore_bubble_classic_scripts


class BubbleClassicDeliveryTest(unittest.TestCase):
    def test_restore_deferred_scripts(self):
        source = (b'<script type="abc123-text/javascript" src="flambe.js"></script>'
                  b'<script type="abc123-text/javascript">flambe.embed([])</script>'
                  b'<script src="/cdn-cgi/x/rocket-loader.min.js" '
                  b'data-cf-settings="abc123-|49" defer></script>')
        result = restore_bubble_classic_scripts(source)
        self.assertEqual(result.count(b'type="text/javascript"'), 2)
        self.assertNotIn(b"rocket-loader.min.js", result)
        self.assertIn(b"flambe.embed([])", result)
        self.assertEqual(restore_bubble_classic_scripts(result), result)

    def test_unrelated_html_unchanged(self):
        source = b'<script type="abc123-text/javascript">test()</script>'
        self.assertEqual(restore_bubble_classic_scripts(source), source)


if __name__ == "__main__":
    unittest.main()
