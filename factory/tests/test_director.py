from unittest import TestCase
from brief import pack,unpack
from director import manifest
from quality import level,GATES
class Controls(TestCase):
    def test_seed(self):
        rows=manifest()
        self.assertEqual(len(set(x['sha256'] for x in rows)),len(rows))
    def test_roundtrip(self):
        rows=[{'w1':{},'empty':None},{'w1':{},'unicode':'è'},{'empty':False,'w2':[4,3]}]
        self.assertEqual(unpack(pack(rows)),rows)
    def test_gate(self):
        r={'sha256':'a','w1':{'dimension':'candidate'},'w2':{'entry':'index.html'},
          'w3':{'safe':True,'crc':'ok'},'w4':{'status':'responsive','reload':True}}
        self.assertEqual(level(r,{}),'L0')
        ev={'a':{k:{'url':'https://github.com/x/y/issues/1','reviewer':'qa','observation':'x'} for k in GATES}}
        self.assertEqual(level(r,ev),'L10')
        del ev['a']['input']
        self.assertEqual(level(r,ev),'L4')
        r['effective_sha256']='b'
        self.assertEqual(level(r,ev),'L0')

class Economics(TestCase):
    def test_scoring(self):
        from decisions import economic
        item=dict(publisher='team',store_id='org.example.app',source='https://example.org/a',
            match_url='https://example.org/b',date='2026-01-01',scope='example',type='IAA',period='day',
            amount=1,currency='USD',confidence='medium',grades=[10,9,7,6,9,9,8,9,9])
        self.assertEqual(economic(item)['score'],85.6)
        self.assertIsNone(economic(dict(item,confidence='low')))
        with self.assertRaises(ValueError):economic(dict(item,grades=[11]*9))
