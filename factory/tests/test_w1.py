import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

try:
    from factory.w1 import RULES, analyze
except ModuleNotFoundError:
    from w1 import RULES, analyze


class Research(unittest.TestCase):
    def test_seed(self):
        manifest = Path(__file__).resolve().parents[1] / "manifest.json"
        items = json.loads(manifest.read_text())
        self.assertEqual(len(RULES), 69)
        for row in items:
            if row["id"] <= 69:
                self.assertIn(row["slug"], RULES)

    def test_review(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "game.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("ads.example/ad.glb", "")
                archive.writestr("wordmeister.game-files.crazygames.com/wordmeister/1/model.glb", "")
            self.assertEqual(analyze({}, path)["dimension"], "review")
            self.assertEqual(analyze(dict(slug="wordmeister"), path)["dimension"], "review")
            self.assertEqual(analyze(dict(slug="word-wipe"), path)["priority"], 70)
            self.assertEqual(analyze(dict(slug="goods-triple-match-3d"), path)["dimension"], "3d")
