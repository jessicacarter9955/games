"""Static runtime readiness: separate portal wrappers, known game hosts and ambiguous third parties.
No archive execution, network fetch, asset extraction or release authorization."""
import base64, json, os, re, subprocess, hashlib, zipfile, pathlib
from urllib.parse import urlsplit,unquote,urljoin
from html.parser import HTMLParser
REPO=os.environ["GITHUB_REPOSITORY"]
SOURCE=os.environ["CVP_INVENTORY_RUN"]
ENTRY=os.environ["CVP_ENTRYPOINT_RUN"]
assert REPO=="jessicacarter9955/games" and SOURCE.isdecimal() and ENTRY.isdecimal()
def read_receipt(path):
    x=json.loads(subprocess.check_output(["gh","api",f"repos/{REPO}/contents/{path}?ref=cvp/archive-state"],timeout=120))
    return json.loads(base64.b64decode(x["content"])),x["sha"]
def kind(path):
    host,_,rest=path.partition("/")
    host=host.lower()
    if host=="games.crazygames.com":return "PORTAL_WRAPPER"
    if host.endswith(".game-files.crazygames.com"):return "GAME_HOST"
    # Explicit reviewed game-specific hosts; no generic index.html or ad/tracker domains.
    if host in {"cdn.mergecakegame.com","duowfriends.eu","tripeaks.cleverappssg.com","diep.io","survev.io","crazygames.tileman.io","openguessr.com"}:return "GAME_HOST"
    return "UNCONFIRMED_HOST"
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.refs=[];self.inline=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("script","iframe") and a.get("src"):self.refs.append(a["src"])
        elif tag=="script":self.inline+=1
def inspect(row,inventory):
    p=pathlib.Path(row["path"])
    assert p.is_file() and not p.is_symlink()
    assert hashlib.sha256(p.read_bytes()).hexdigest()==row["sha256"]==inventory["sha256"]
    assert row["certified"] is False
    with zipfile.ZipFile(p) as z:
        names=set(z.namelist());candidates=[];ambiguous=0;wrappers=0
        # Re-evaluate complete archive directory, not the earlier truncated top-eight candidate list.
        for info in z.infolist():
            name=info.filename
            if info.is_dir() or info.file_size>1024*1024 or not name.lower().endswith((".html",".htm")):continue
            category=kind(name)
            if category=="PORTAL_WRAPPER":wrappers+=1;continue
            if category!="GAME_HOST":
                if pathlib.PurePosixPath(name).name.lower() in ("index.html","game.html"):ambiguous+=1
                continue
            parser=Parser();parser.feed(z.read(info).decode("utf-8",errors="replace"))
            present=missing=0
            for ref in parser.refs:
                url=urlsplit(urljoin("https://"+name,ref))
                if url.scheme not in ("https","http"):continue
                key=url.netloc+unquote(url.path)
                if key in names:present+=1
                else:missing+=1
            if not parser.inline and not present and not missing:continue
            candidates.append({"path":name,"present":present,"missing":missing,"inline":parser.inline})
        candidates.sort(key=lambda c:(c["missing"]!=0,c["present"]==0,c["missing"],-c["present"],c["path"]))
        strong=[c for c in candidates if c["present"]>0 and c["missing"]==0]
        state="STATIC_REFERENCES_PRESENT" if strong else "GAME_HOST_NEEDS_ANALYSIS" if candidates else "NO_GAME_HOST_CONFIRMED"
        return {"path":row["path"],"sha256":row["sha256"],"status":state,"game_host_candidates":len(candidates),"portal_wrappers":wrappers,"unconfirmed_index_pages":ambiguous,"selected":(strong or candidates or [None])[0],"gameplay":"NOT_RUN","certified":False}
def main():
    inv,ib=read_receipt(f"archive-cvp-receipts/{SOURCE}/aggregate.json")
    ent,eb=read_receipt(f"archive-cvp-receipts/{SOURCE}/entrypoint-{ENTRY}.json")
    assert inv["scope"]=="ZIP_INTEGRITY_ONLY" and inv["run_id"]==SOURCE
    assert ent["scope"]=="STATIC_ENTRYPOINT_AUDIT_ONLY" and ent["source_run"]==SOURCE and str(ent["run_id"])==ENTRY and ent["source_receipt_blob"]==ib
    by={x["path"]:x for x in inv["archives"]}
    assert len(by)==len(inv["archives"])==inv["counts"]["integrity_verified"]
    assert set(by)=={x["path"] for x in ent["archives"]} and len(ent["archives"])==len(by)
    rows=[inspect(x,by[x["path"]]) for x in ent["archives"]]
    counts={k:sum(x["status"]==k for x in rows) for k in ("STATIC_REFERENCES_PRESENT","GAME_HOST_NEEDS_ANALYSIS","NO_GAME_HOST_CONFIRMED")}
    rid=os.environ["GITHUB_RUN_ID"]
    report={"scope":"STATIC_RUNTIME_READINESS_ONLY","source_run":SOURCE,"entrypoint_run":ENTRY,"entrypoint_blob":eb,"run_id":rid,"counts":counts,"gameplay_verified":0,"certified":0,"archives":rows}
    payload=json.dumps(report,indent=2,sort_keys=True)+"\n"
    body=json.dumps({"branch":"cvp/archive-state","message":"CVP readiness receipt "+rid,"content":base64.b64encode(payload.encode()).decode()})
    result=json.loads(subprocess.check_output(["gh","api","--method","PUT",f"repos/{REPO}/contents/archive-cvp-receipts/{SOURCE}/readiness-{rid}.json","--input","-"],input=body,text=True,timeout=120))
    print("CVP_RUNTIME_READINESS_RECEIPT",json.dumps({"counts":counts,"gameplay_verified":0,"certified":0,"blob":result["content"]["sha"]}),flush=True)
if __name__=="__main__":main()
