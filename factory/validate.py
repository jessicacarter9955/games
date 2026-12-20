"""Reopen the workbook and verify cache reuse, source identity and process isolation."""
from pathlib import Path
import tempfile,sys,time,json
import openpyxl
from director import build,manifest,compact,read,save
from brief import unpack

def validate(root,overlay=None):
    rows=manifest()
    state=read(root/'state.json',{})
    records=state['records']
    summary=read(root/'metrics.json',{})
    assert len(records)==len(rows)
    assert all(records[str(r['id'])]['sha256']==r['sha256'] for r in rows)
    assert len({w.get('pid') for w in summary['workers'].values()})==6
    assert unpack(read(root/'packed.json',[]))==[records[str(r['id'])] for r in rows]
    book=openpyxl.load_workbook(root/'Inventario-69.xlsx')
    assert all(book[s].max_row==len(rows)+3 for s in ('Coda','Verifiche','Prove','Godot'))
    assert all(c.hyperlink for c in list(book['Coda']['B'])[3:])
    assert not any(c.data_type=='f' for s in book for row in s for c in row)
    keys={r['id'] for r in rows}
    assert {r[0] for r in list(book['Coda'].values)[3:]}==keys
    summary['verified_workbook']=True
    if not summary['errors']:
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/'state'
            save(cache/'state.json',state)
            warm=build(Path(d)/'no-source',True,cache,overlay)
            assert warm['cache_hits']==len(rows)*6 and not warm['errors'] and not warm['changed'] and not warm['loaded']
            assert read(cache/'state.json',{})==state
            summary['replay']={k:warm[k] for k in ('cache_hits','loaded','seconds','changed')}
    save(root/'metrics.json',summary)
    print('QA_OK',compact(summary.get('replay',{'isolated_failures':summary['errors']})))
if __name__=='__main__':validate(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
