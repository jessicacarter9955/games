import os
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

import w4


class OfflineTests(unittest.TestCase):
    def test_scoped(self):
        with ZipFile(BytesIO(), 'w') as z:
            z.writestr('portal.js', 'ads')
            z.writestr('game/index.html', 'ok')
            self.assertEqual(list(w4.scoped_files(z, 'game/index.html')), ['index.html'])
            z.writestr('game/../bad', 'bad')
            self.assertFalse(w4.scoped_files(z, 'game/index.html'))

    def test_symlink_disabled(self):
        with ZipFile(BytesIO(), 'w') as z:
            link = ZipInfo('index.html')
            link.external_attr = (0o120777 << 16)
            z.writestr(link, 'target')
            self.assertFalse(w4.scoped_files(z, 'index.html'))

    def test_allowlist(self):
        self.assertEqual(w4.resource('https://game.invalid/a.js?v=1'), 'a.js')
        for bad in ['https://other.invalid/a.js', 'https://game.invalid/%2e%2e/test',
                    'https://game.invalid/%5Ctest', 'file:///etc/test', 'https://game.invalid:8443/x']:
            self.assertIsNone(w4.resource(bad))

    @unittest.skipUnless(os.getenv('FACTORY_BROWSER_TEST') == '1', 'Chrome richiesto')
    def test_offline_input(self):
        with TemporaryDirectory() as work:
            path = Path(work) / 'fixture.zip'
            with ZipFile(path, 'w') as z:
                z.writestr('index.html', '<body><button style="width:300px;height:120px;background:blue;color:white" onclick="document.body.style.background=\'red\'">Play</button><script src="missing.js"></script></body>')
            result = w4.analyze({'slug':'wordmeister'}, path)
            self.assertEqual(result['status'], 'responsive', result)
            self.assertTrue(result['reload'])
            self.assertGreater(result['blocked'], 0)
