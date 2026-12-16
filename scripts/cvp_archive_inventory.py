#!/usr/bin/env python3
"""Read-only qualification of tracked ZIP containers, no extraction or execution."""
import hashlib,io,json,os,pathlib,subprocess,time,zipfile
from urllib.parse import quote
repo=os.environ["GITHUB_REPOSITORY"];head=os.environ["GITHUB_SHA"];rid=os.environ["GITHUB_RUN_ID"];group=os.environ["CVP_GROUP"]
assert repo=="jessicacarter9955/games"
groups={"root":"","words":"Word games","cards":"cards","io":"io games","trivia":"trivia"}
def gh(*args):return subprocess.check_output(["gh","api",*args],timeout=150)
def meta(p):return json.loads(gh(f"repos/{repo}/contents/{quote(p,safe='/')}?ref={head}"))
def persist(path,doc):
    import base64
    payload=(json.dumps(doc,indent=2,sort_keys=True)+"\n").encode()
    url=f"repos/{repo}/contents/{path}"
    body=json.dumps({"branch":"cvp/archive-state","message":f"CVP archive receipt {rid} {group}","content":base64.b64encode(payload).decode()})
    for i in range(12):
        old=subprocess.run(["gh","api",url+"?ref=cvp/archive-state"],capture_output=True,timeout=60)
        if old.returncode==0:
            row=json.loads(old.stdout)
            assert base64.b64decode(row["content"])==payload
            return row["sha"]
        put=subprocess.run(["gh","api","--method","PUT",url,"--input","-"],input=body,text=True,capture_output=True,timeout=60)
        if put.returncode==0:return json.loads(put.stdout)["content"]["sha"]
        time.sleep(2+i)
    raise RuntimeError("RECEIPT_PERSISTENCE_FAILED")
def verify(f):
    t=time.monotonic();p=f["path"];d={"path":p,"git_blob":f["sha"],"listed_bytes":f["size"],"rights":"UNVERIFIED","reference_identity":"UNVERIFIED","gameplay":"NOT_RUN","certified":False}
    try:
        assert 0<f["size"]<=100*1024*1024,"SIZE_LIMIT"
        b=gh("-H","Accept: application/vnd.github.raw+json",f"repos/{repo}/contents/{quote(p,safe='/')}?ref={head}")
        assert len(b)==f["size"],"SIZE_MISMATCH"
        assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==f["sha"],"GIT_BLOB_MISMATCH"
        d["sha256"]=hashlib.sha256(b).hexdigest()
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            infos=z.infolist();total=sum(x.file_size for x in infos);names=[x.filename for x in infos]
            assert len(infos)<=100000 and total<=2*1024**3,"UNCOMPRESSED_LIMIT"
            assert len(names)==len(set(names)),"DUPLICATE_MEMBER_NAMES"
            assert not any(x.flag_bits&1 for x in infos),"ENCRYPTED_MEMBER"
            assert not any(x.file_size>max(1,x.compress_size)*2000 for x in infos),"COMPRESSION_RATIO_LIMIT"
            assert not any(pathlib.PurePosixPath(n.replace("\\","/")).is_absolute() or ".." in pathlib.PurePosixPath(n.replace("\\","/")).parts for n in names),"UNSAFE_MEMBER_PATH"
            assert z.testzip() is None,"CRC_FAILURE"
            ext={}
            for x in infos:
                if not x.is_dir():
                    e=pathlib.PurePosixPath(x.filename).suffix.lower() or "(none)"
                    ext[e]=ext.get(e,0)+1
            d.update(status="ZIP_INTEGRITY_VERIFIED_NOT_GAMEPLAY",members=len(infos),uncompressed_bytes=total,extensions=ext,html_entries=[n for n in names if n.lower().endswith((".html",".htm"))][:50])
    except Exception as e:d.update(status="ARCHIVE_QUALIFICATION_BLOCKED",error=str(e)[:500])
    d["seconds"]=round(time.monotonic()-t,3);print(json.dumps(d),flush=True);return d
if group=="aggregate":
    rows=[]
    for key in groups:
        f=meta_receipt=f"repos/{repo}/contents/archive-cvp-receipts/{rid}/{key}.json?ref=cvp/archive-state"
        import base64
        row=json.loads(base64.b64decode(json.loads(gh(f))["content"]))
        assert row["head"]==head and row["run_id"]==rid and row["group"]==key
        rows.extend(row["archives"])
    assert len({x["path"] for x in rows})==len(rows)
    doc={"scope":"ZIP_INTEGRITY_ONLY","run_id":rid,"head":head,"group":group,"archives":rows,"counts":{"listed":len(rows),"integrity_verified":sum(x["status"]=="ZIP_INTEGRITY_VERIFIED_NOT_GAMEPLAY" for x in rows),"certified":0},"bytes":sum(x["listed_bytes"] for x in rows)}
else:
    files=[f for f in meta(groups[group]) if f["type"]=="file" and f["name"].lower().endswith(".zip")]
    rows=[verify(f) for f in files]
    doc={"scope":"ZIP_INTEGRITY_ONLY","run_id":rid,"head":head,"group":group,"archives":rows}
print("RECEIPT",persist(f"archive-cvp-receipts/{rid}/{group}.json",doc))
