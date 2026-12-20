"""Consecutive, source-specific evidence gates. A visual change alone never proves a move."""
from urllib.parse import urlparse
GATES=('identity','gameplay_2d','package','launch','input','offline','save','regression','analysis','ready')

def level(row,proofs):
    if row.get('error') or not row['w3'].get('safe') or row['w3'].get('crc')!='ok' or row['w3'].get('count_ok') is False:
        return 'L0'
    evidence=proofs.get(row.get('effective_sha256',row['sha256']),{})
    highest=0
    for rank,name in enumerate(GATES,1):
        p=evidence.get(name,{})
        link=urlparse(p.get('url',''))
        if (link.scheme!='https' or link.hostname!='github.com' or not link.path.strip('/')
            or not p.get('observation','').strip() or not p.get('reviewer','').strip()):
            break
        if rank>=2 and row['w1']['dimension']!='candidate':break
        if rank>=3 and (not row['w2'].get('entry') or row.get('overlay',{}).get('missing')):break
        if rank>=4 and row['w4']['status'] not in ('responsive','rendered'):break
        if rank>=6 and not row['w4'].get('reload'):break
        highest=rank
    return 'L'+str(highest)
