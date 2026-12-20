"""Keep complete evidence next to a compact, lossless transport and grouped action summary."""
from collections import Counter, defaultdict
from pathlib import Path
import json,sys
from director import compact,read,save

def pack(rows):
    # Repeated module responses are interned once. Preserve all IDs and every field.
    keys=sorted({k for r in rows for k in r})
    unique={}; entries=[]
    for row in rows:
        rec=[]
        for k in keys:
            if k not in row:
                rec.append(-1)
            else:
                v=compact(row[k])
                rec.append(unique.setdefault(v,len(unique)))
        entries.append(rec)
    return [keys,[json.loads(v) for v in unique],entries]

def unpack(data):
    keys,table,rows=data
    return [{k:table[i] for k,i in zip(keys,r) if i>=0} for r in rows]

def brief(root):
    records=read(root/'state.json',{})['records']
    rows=sorted(records.values(),key=lambda r:r['id'])
    changes=read(root/'changes.json',[])
    packed=pack(rows)
    assert unpack(packed)==rows
    save(root/'packed.json',packed)
    todo=defaultdict(list)
    for r in rows:todo[r['next']].append(r['id'])
    summary={'all':len(rows),'changed':[r['id'] for r in changes],'by_action':todo,
      'web':Counter(r.get('w4',{}).get('status','error') for r in rows),
      'exceptions':{r['id']:r['error'] for r in rows if r.get('error')}}
    sample={'full':compact(rows),'lossless':compact(packed),'brief':compact(summary),'delta':compact(changes)}
    costs={'characters':{k:len(v) for k,v in sample.items()}}
    try:
        import tiktoken
        enc=tiktoken.get_encoding('o200k_base')
        costs['o200k_base']={k:len(enc.encode_ordinary(v)) for k,v in sample.items()}
    except Exception:
        costs['o200k_base']=None
    save(root/'brief.json',summary)
    save(root/'costs.json',costs)
    print('COMPACT',compact(costs))
    print('WEB',compact(summary['web']))
    print('EXCEPTIONS',compact(summary['exceptions']))
    return summary

if __name__=='__main__':brief(Path(sys.argv[1]))
