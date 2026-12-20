"""Verifiche locali con ZIP sintetici in memoria."""
from io import BytesIO
from pathlib import Path
import stat
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import w3


def archive(*items):
    data = BytesIO()
    with ZipFile(data, "w") as z:
        for path, body in items:
            z.writestr(path, body)
    return data


class TestW3(unittest.TestCase):
    def test_bad_path(self):
        for name in ("../a", "C:/file", "/root", "dir\\name"):
            result = w3.analyze({}, archive((name, "a")))
            self.assertEqual(result["crc"], "ok")
            self.assertFalse(result["safe"])

    def test_conflicts(self):
        z = archive(("foo", "a"), ("Foo", "b"), ("foo/script.js", "c"))
        self.assertEqual(w3.analyze({}, z)["issues"], ["duplicate", "file-dir-conflict"])

    def test_link(self):
        entry = ZipInfo("game.js")
        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.assertFalse(w3.analyze({}, archive((entry, "/etc")))["safe"])

    def test_crc_and_limits(self):
        z = archive(("game", "DEMO"))
        damaged = BytesIO(z.getvalue().replace(b"DEMO", b"XXXX"))
        self.assertEqual(w3.analyze({}, damaged)["crc"], "error")
        with patch.object(w3, "MAX_TOTAL", 3):
            self.assertEqual(w3.analyze({}, z)["crc"], "skipped")

    def test_links(self):
        page = ('<html><script src="run.js?cb=42"></script><script src="run.js"></script>'
                '<img src="/icons/a.png"><img src="data:image/jpeg;base64,X">'
                '<script src="//foo.invalid/ext.js"></script></html>')
        z = archive(("demo/index.html", page), ("demo/run.js", "unused"), ("demo/", ""))
        result = w3.analyze({"slug":"demo", "files":2}, z)
        self.assertTrue(result["safe"] and result["count_ok"])
        self.assertEqual((result["static"], result["external"], result["missing"]), (2,1,1))

    def test_no_entry(self):
        self.assertIsNone(w3.analyze({}, archive(("file.png", "x")))["missing"])
