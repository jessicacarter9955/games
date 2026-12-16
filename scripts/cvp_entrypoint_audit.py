"""Post-inventory static entrypoint audit; never executes archived code."""
import base64, hashlib, json, os, pathlib, posixpath, subprocess, zipfile
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,unquote
REPO=os.environ["GITHUB_REPOSITORY"]
SOURCE=os.environ["CVP_SOURCE_RUN"]
EXPECTED=os.environ["CVP_SOURCE_HEAD"]
assert REPO=="jessicacarter9955/games" and SOURCE.isdecimal()
def api(*args):return subprocess.check_output(["gh","api",*args],timeout=120)
def source():
    obj=json.loads(api(f"repos/{REPO}/contents/archive-cvp-receipts/{SOURCE}/aggregate.json?ref=cvp/archive-state"))
    row=json.loads(base64.b64decode(obj["content"]))
    assert row["head"]==EXPECTED and row["run_id"]==SOURCE and row["scope"]=="ZIP_INTEGRITY_ONLY"
    assert row["counts"]["listed"]==len(row["archives"]) and row["counts"]["integrity_verified"]==len(row["archives"])
    assert len({x["path"] for x in row["archives"]})==len(row["archives"])
    return row,obj["sha"]
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.refs=[];self.inline=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="script":
            if a.get("src"):self.refs.append(a["src"])
            else:self.inline+=1
        if tag=="iframe" and a.get("src"):self.refs.append(a["src"])
def inspect(row):
    path=pathlib.Path(row["path"])
    assert path.is_file() and not path.is_symlink()
    blob=path.read_bytes()
    assert len(blob)==row["listed_bytes"] and hashlib.sha256(blob).hexdigest()==row["sha256"]
    assert hashlib.sha1(f"blob {len(blob)}\0".encode()+blob).hexdigest()==row["git_blob"]
    with zipfile.ZipFile(path) as z:
        names=set(z.namelist());candidates=[]
        for info in z.infolist():
            name=info.filename;host=name.split("/",1)[0].lower()
            if info.is_dir() or info.file_size>1024*1024 or not name.lower().endswith((".html",".htm")):continue
            if host in ("www.crazygames.com","api.crazygames.com","imgs.crazygames.com","accounts.google.com"):continue
            if not (host=="games.crazygames.com" or host.endswith(".game-files.crazygames.com") or (posixpath.basename(name).lower() in ("index.html","game.html") and not any(s in host for s in ("sentry","google","amazon","privacy","adservice","doubleclick","safeframe")))):continue
            parser=Parser();parser.feed(z.read(info).decode("utf-8",errors="replace"))
            matched=[];missing=[]
            for ref in parser.refs:
                url=urlsplit(urljoin("https://"+name,ref))
                if url.scheme not in ("https","http"):continue
                key=url.netloc+unquote(url.path)
                if key in names:matched.append(key)
                else:missing.append(key)
            candidates.append({"path":name,"matched_script_or_frame_refs":len(matched),"missing_script_or_frame_refs":len(missing),"inline_scripts":parser.inline})
        candidates.sort(key=lambda c:(-c["matched_script_or_frame_refs"],c["missing_script_or_frame_refs"],c["path"]))
        return {"path":row["path"],"sha256":row["sha256"],"candidate_count":len(candidates),"candidates":candidates[:8],"status":"STATIC_CANDIDATE_FOUND" if candidates else "NO_STATIC_CANDIDATE","gameplay":"NOT_RUN","certified":False}
def main():
    row,source_blob=source()
    results=[inspect(a) for a in row["archives"]]
    report={"scope":"STATIC_ENTRYPOINT_AUDIT_ONLY","source_run":SOURCE,"source_head":EXPECTED,"source_receipt_blob":source_blob,"run_id":os.environ["GITHUB_RUN_ID"],"counts":{"audited":len(results),"candidate_found":sum(x["candidate_count"]>0 for x in results),"gameplay_verified":0,"certified":0},"archives":results}
    output=json.dumps(report,indent=2,sort_keys=True)+"\n"
    dest=f"archive-cvp-receipts/{SOURCE}/entrypoint-{report['run_id']}.json"
    body=json.dumps({"branch":"cvp/archive-state","message":"CVP static entrypoint receipt "+report["run_id"],"content":base64.b64encode(output.encode()).decode()})
    result=json.loads(subprocess.check_output(["gh","api","--method","PUT",f"repos/{REPO}/contents/{dest}","--input","-"],input=body,text=True,timeout=120))
    print("CVP_ENTRYPOINT_RECEIPT",json.dumps({"counts":report["counts"],"blob":result["content"]["sha"],"source_run":SOURCE}),flush=True)
if __name__=="__main__":main()
