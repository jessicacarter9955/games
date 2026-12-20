from unittest import TestCase
from director import BASE,manifest,read
class EvidenceTests(TestCase):
    def test_receipts(self):
        records=read(BASE/'wordmeister-evidence.json',[])
        item=next(i for i in manifest() if i['slug']=='wordmeister')
        self.assertGreaterEqual(len(records),2)
        for r in records:
            self.assertEqual(r['sha256'],item['sha256'])
            self.assertEqual(r['status'],'move_confirmed')
            self.assertGreater(r['after']['player'],r['before']['player'])
            self.assertEqual(r['after']['board']-r['before']['board'],2)
            self.assertEqual(r['before']['bag']-r['after']['bag'],2)
            self.assertNotEqual(r['before']['frame_sha256'],r['after']['frame_sha256'])
