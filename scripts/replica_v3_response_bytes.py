"""Bounded exact-byte checks of completed public-media responses on the private loopback."""
import hashlib
from urllib.parse import urlsplit,unquote
from pathlib import Path

EXT={".png",".jpg",".jpeg",".webp",".gif",".svg",".mp3",".ogg",".wav",".m4a",".woff",".woff2",".ttf",".json",".atlas",".xml",".ktx",".ktx2",".dds"}
LIMIT=8*1024*1024
TOTAL=64*1024*1024

def media_key(url,base):
    u,b=urlsplit(url),urlsplit(base)
    if (u.scheme,u.hostname,u.port)!=(b.scheme,b.hostname,b.port) or u.hostname!="127.0.0.1":return None
    path=unquote(u.path)
    if not path.startswith(("/local-mirror/","/extracted/")) or Path(path).suffix.lower() not in EXT:return None
    if ".." in path.split("/"):return None
    return path

def attach(page,base,trace):
    rows=trace.setdefault("response_byte_checks",[])
    seen=set();total=0
    def finished(req):
        nonlocal total
        try:
            key=media_key(req.url,base)
            if not key or req.method!="GET" or key in seen or len(rows)>=400:return
            response=req.response()
            if not response or response.status!=200:return
            headers=response.headers
            n=int(headers.get("content-length","-1"))
            if not 0<n<=LIMIT or total+n>TOTAL:return
            # No authentication/session headers, URLs with query strings or raw bytes are persisted.
            if headers.get("content-encoding","identity")!="identity":return
            seen.add(key)
            data=response.body()
            if len(data)!=n:
                rows.append({"path":key,"status":"LENGTH_MISMATCH"});return
            total+=len(data)
            rows.append({"path":key,"status":"HASHED","bytes":len(data),
                         "sha256":hashlib.sha256(data).hexdigest()})
        except Exception:
            return
    page.on("requestfinished",finished)

def compare(rows,records):
    index={}
    for r in records:
        for a in r["aliases"]:index.setdefault(a,set()).add(r["sha256"])
    out=[]
    for row in rows:
        if row["status"]!="HASHED":continue
        values=index.get(row["path"],set())
        status="MATCH" if values=={row["sha256"]} else ("NO_EXACT_ALIAS" if not values else "MISMATCH_OR_CONFLICT")
        out.append({**row,"comparison":status})
    return out

def self_test():
    assert media_key("http://127.0.0.1:8001/local-mirror/a/a.png?q=1","http://127.0.0.1:8001")=="/local-mirror/a/a.png"
    assert media_key("http://127.0.0.1:8002/local-mirror/a/a.png","http://127.0.0.1:8001") is None
    assert media_key("http://127.0.0.1:8001/reskinner/a.png","http://127.0.0.1:8001") is None
    rows=[{"path":"/a","status":"HASHED","sha256":"h"}]
    assert compare(rows,[{"aliases":["/a"],"sha256":"h"}])[0]["comparison"]=="MATCH"
    assert compare(rows,[{"aliases":["/a"],"sha256":"x"}])[0]["comparison"]=="MISMATCH_OR_CONFLICT"
    print("PASS: exact loopback response path and byte comparison fixtures")
if __name__=="__main__":self_test()
