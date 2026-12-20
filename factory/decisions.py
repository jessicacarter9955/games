"""Reconcile evidence after worker caching. No customer data or financial assumptions."""
from pathlib import Path
from urllib.parse import urlparse
import json

def economic(record):
    """Only attributed, matched observations can enter the commercial ranking."""
    if not record:return None
    if not all(record.get(k) for k in ('publisher','store_id','source','date','scope','type','period','amount','currency','match_url')):
        raise ValueError('Incomplete commercial evidence')
    if any(urlparse(record[k]).scheme!='https' or not urlparse(record[k]).hostname for k in ('source','match_url')):
        raise ValueError('Invalid source')
    if record.get('confidence') not in ('medium','high'):return None
    grades=record.get('grades',[])
    if len(grades)!=9 or not all(type(v) in (float,int) and 1<=v<=10 for v in grades):
        raise ValueError('Expected nine 1–10 inputs')
    c=sum(x*y for x,y in zip(grades[:4],(40,20,20,20)))/100
    f=sum(x*y for x,y in zip(grades[4:],(30,25,20,15,10)))/100
    return dict(c=round(c,3),f=round(f,3),score=round(6*c+4*f,2),evidence=record)

def decide(row,observations):
    sha=row.get('effective_sha256',row['sha256'])
    note=observations.get(sha,{})
    if not note:return
    if note.get('note'):row['note']=note['note']
    if not row.get('error') and row['w3']['safe'] and row['w3']['crc']=='ok':
        if note.get('next') and row['w1']['dimension']!='3d':
            row['next']=note['next']
        if row['level']!='L0' and note.get('market'):
            evidence=economic(note['market'])
            if evidence and row['w1']['dimension']=='candidate':row['market']=evidence
