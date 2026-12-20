import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

try:
    from factory import w1, w6
except ModuleNotFoundError:
    import w1, w6


class PlanTests(unittest.TestCase):
    def test_seed_and_gates(self):
        manifest = Path(__file__).resolve().parents[1] / "manifest.json"
        items = json.loads(manifest.read_text())
        self.assertEqual(len(w6._PLANS), sum(len(row[0].split()) for row in w6._GROUPS))
        with TemporaryDirectory() as d:
            path = Path(d) / "sample.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("demo.txt", "test")
            for item in items:
                with self.subTest(slug=item["slug"]):
                    if item["id"] <= 69:
                        self.assertIn(item["slug"], w6._PLANS)
                    grade = w1.analyze(item, path)["dimension"]
                    result = w6.analyze(item, path)
                    if grade == "candidate" and item["slug"] in w6._PLANS:
                        self.assertEqual(result["status"], "planned")
                        self.assertTrue(all(result[k] for k in ("idea", "risk", "test", "node", "module")))
                    else:
                        self.assertFalse(result["idea"])
                        self.assertEqual(result["status"], "excluded" if grade == "3d" else "review")
            self.assertEqual(w6.analyze({"slug":"new-unknown"}, path)["status"], "review")

    def test_geometry_in_game_invalidates_plan(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "sample.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("wordmeister.game-files.crazygames.com/wordmeister/1/model.glb", "")
            self.assertEqual(w6.analyze({"slug": "wordmeister"}, path)["status"], "review")
