"""W2. Offline fixtures with fake advertising, wrapper and game entries."""
from io import BytesIO
from pathlib import Path
import sys
import unittest
import warnings
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from w2 import analyze

SHELL = "games.crazygames.com/en_US/demo/index.html"
ENTRY = "demo.game-files.crazygames.com/demo/4/index.html"
WRAPPER = '<script>var options={"loaderOptions":{"url":"https://' + ENTRY + '?token=private#more"}};</script>'
GAME = '<html><canvas></canvas><script src="game.js"></script></html>'


def scan(*files):
    data = BytesIO()
    with ZipFile(data, "w") as archive, warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        for filename, text in files:
            archive.writestr(filename, text)
    return analyze({"slug": "demo"}, data)


class EntryDiscovery(unittest.TestCase):
    def test_strips_query_and_does_not_use_older_revision(self):
        r = scan((SHELL, WRAPPER), (ENTRY.replace("/4/", "/3/"), GAME),
                 ("adserver.example/index.html", GAME), ("index.html", GAME))
        self.assertEqual((r["entry"], r["wrapper"], r["expected"]), (None, SHELL, ENTRY))
        self.assertNotIn("private", str(r))

    def test_prefixed_capture(self):
        r = scan(("folder/" + SHELL, WRAPPER), ("folder/" + ENTRY, GAME))
        self.assertEqual(r["entry"], "folder/" + ENTRY)

    def test_ambiguous_duplicates_rejected(self):
        self.assertIsNone(scan((ENTRY, GAME), (ENTRY, GAME))["entry"])
        self.assertIsNone(scan((ENTRY, GAME), (ENTRY.replace("/4/", "/5/"), GAME))["entry"])

    def test_discard_ads_and_errors(self):
        for name, content in [("../" + ENTRY, GAME), ("ads.example/index.html", GAME),
                              (ENTRY, "<title>403 Forbidden</title><script></script>"),
                              (ENTRY, "<html>Empty shell</html>")]:
            self.assertIsNone(scan((name, content))["entry"])

    def test_standalone(self):
        self.assertEqual(scan(("index.html", GAME))["entry"], "index.html")

    def test_unity_player_is_not_an_entry(self):
        wrapper = '<script>var options={loader:"unity6"}</script>'
        player = "demo.game-files.crazygames.com/unity/unity2020/demo.html"
        r = scan((SHELL, wrapper), (player, '<script>parent.postMessage("ready")</script>'),
                 (ENTRY, GAME))
        self.assertEqual((r["unity"], r["player"], r["entry"]), (True, player, None))

    def test_sdk_integration_is_labelled(self):
        r = scan((ENTRY, '<script src="https://sdk.crazygames.com/sdk.js"></script>' + GAME))
        self.assertEqual((r["sdk"], r["entry"]), (True, ENTRY))


if __name__ == "__main__":
    unittest.main()
