import io
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import w5


def archive(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return buf.getvalue()


class AndroidChecks(unittest.TestCase):
    def scan(self, entries):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "game.zip"
            src.write_bytes(archive(entries))
            return w5.analyze({}, src)

    def test_empty_and_ad(self):
        for entries in ({}, {"index.html": b"<a href='ads.apk'>Download</a>"}):
            self.assertEqual(self.scan(entries)["status"], "absent")

    def test_invalid(self):
        fake = archive({"AndroidManifest.xml": b"fake", "classes.dex": b"dex"})
        for value in (fake, b"HTTP 403"):
            self.assertEqual(self.scan({"game.apk": value})["status"], "invalid")

    @patch.object(w5, "_signer", return_value=None)
    def test_no_signer(self, _):
        # Minimal headers identify a candidate, never proof of installability.
        dex = b"dex\n035\0" + bytes(24) + struct.pack("<II", 112, 112) + bytes(72)
        apk = archive({"AndroidManifest.xml": struct.pack("<HHI", 3, 8, 8), "classes.dex": dex})
        aab = archive({"base/manifest/AndroidManifest.xml": b"\x0a" + bytes(10),
                       "base/dex/classes.dex": dex, "BundleConfig.pb": b"proto"})
        result = self.scan({"app.APK": apk, "app.aab": aab})
        self.assertEqual((result["status"], result["count"], result["verified"]), ("candidate", 2, 0))

    def test_limit(self):
        self.assertEqual(self.scan({f"{i}.apk": b"" for i in range(13)})["status"], "invalid")
