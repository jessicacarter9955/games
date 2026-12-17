"""Deterministic, event-driven controller. Only aggregate outputs; no LLM, secrets or asset publication."""
import argparse,base64,collections,hashlib,json,os,pathlib,re,subprocess,unittest,zipfile
from urllib.parse import urljoin,urlsplit,unquote
from html.parser import HTMLParser
ROOT="archive-cvp-receipts/49893216839"
SOURCE="49951975011"
TASKS=("TRIAGE_BOOTSTRAP","CHECK_STATIC_DEPENDENCIES","CLASSIFY_RUNTIME_BLOCKERS","BUILD_BOUNDED_WORK_QUEUE")
def api(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=45))
def load_source():
    repo=os.environ["GITHUB_REPOSITORY"]
    r=api(f"repos/{repo}/actions/runs/{SOURCE}")
    assert r["conclusion"]=="success" and r["head_sha"]=="52bb1c15d4b31cc5c9c6de8ce745c349debfc431"
    f=api(f"repos/{repo}/contents/{ROOT}/bootstrap-{SOURCE}.json?ref=77da7b2c85965fae4825727bf4a07b69d52d2974")
    b=base64.b64decode(f["content"])
    assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==f["sha"]
    doc=json.loads(b);validate(doc)
    return doc,f["sha"]
def validate(d):
    assert d["scope"]=="OFFLINE_BOOTSTRAP_SMOKE_ONLY" and str(d["run_id"])==SOURCE
    assert d["tested"]==16 and d["gameplay_verified"]==d["certified"]==0
    rows=d["archives"];assert len(rows)==len({r["path"] for r in rows})==16
    assert all(r["certified"] is False and r["gameplay"]=="NOT_RUN" for r in rows)
    assert dict(collections.Counter(r["status"] for r in rows))==d["counts"]
def triage(d):
    validate(d)
    rows=d["archives"]
    return {"tested":len(rows),"surface":sum(r["status"]=="BOOTSTRAP_SURFACE_OBSERVED" for r in rows),"incomplete":sum(r["status"]=="HTML_LOADED_INCOMPLETE" for r in rows),"with_missing_requests":sum(r.get("requests",{}).get("missing",0)>0 for r in rows),"with_page_errors":sum(r.get("page_errors",0)>0 for r in rows),"gameplay_verified":0}
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.refs=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("script","iframe") and a.get("src"):self.refs.append(a["src"])
def inspect(d):
    validate(d);counts=collections.Counter()
    for row in d["archives"]:
        if row["status"]!="HTML_LOADED_INCOMPLETE":continue
        p=pathlib.Path(row["path"])
        assert not p.is_absolute() and ".." not in p.parts and not p.is_symlink() and p.is_file()
        assert hashlib.sha256(p.read_bytes()).hexdigest()==row["sha256"]
        with zipfile.ZipFile(p) as z:
            names=set(z.namelist());entry=row["entry"];assert entry in names
            info=z.getinfo(entry);assert info.file_size<=1024*1024
            parser=Parser();parser.feed(z.read(info).decode("utf-8",errors="replace"))
            missing=0;present=0
            for ref in parser.refs:
                u=urlsplit(urljoin("https://"+entry,ref))
                if u.scheme not in ("http","https"):continue
                if u.netloc+unquote(u.path) in names:present+=1
                else:missing+=1
            counts["inspected"]+=1;counts["direct_refs_present"]+=present;counts["direct_refs_missing"]+=missing
            counts["runtime_errors"]+=int(row.get("page_errors",0)>0)
            counts["dynamic_or_engine_triage"]+=int(missing==0)
    assert counts["inspected"]==d["counts"].get("HTML_LOADED_INCOMPLETE",0)
    return dict(counts,gameplay_verified=0)
def runtime_blockers(d):
    validate(d)
    result=[]
    for row in d["archives"]:
        if row["status"]!="HTML_LOADED_INCOMPLETE":continue
        p=pathlib.Path(row["path"])
        assert not p.is_absolute() and ".." not in p.parts and not p.is_symlink() and p.is_file()
        assert hashlib.sha256(p.read_bytes()).hexdigest()==row["sha256"]
        host=row["entry"].split("/",1)[0]
        with zipfile.ZipFile(p) as z:
            local=[i for i in z.infolist() if i.filename.startswith(host+"/") and not i.is_dir()]
            names=[i.filename.lower() for i in local]
            flags=set()
            if any(n.endswith((".wasm",".wasm.br",".wasm.gz",".data",".data.br",".data.gz",".unityweb")) or "unityloader" in n for n in names):flags.add("ENGINE_BINARY")
            if any(n.endswith((".arcd",".arci",".dmanifest",".projectc")) for n in names):flags.add("DEFOLD")
            if any("cocos" in n or "cocos2d" in n for n in names):flags.add("COCOS")
            if any("phaser" in n for n in names):flags.add("PHASER")
            if not flags:flags.add("JS_OR_UNCLASSIFIED")
            req=row.get("requests",{})
            if req.get("missing",0)>0:action="INSPECT_MISSING_DYNAMIC_REQUESTS"
            elif row.get("page_errors",0)>0:action="INSPECT_ENGINE_EXCEPTION"
            elif not row.get("dom",{}).get("visibleCanvas",0):action="INSPECT_BOOTSTRAP_WAIT_OR_DOM"
            else:action="REVIEW_BOOTSTRAP_EVIDENCE"
            result.append({"action":action,"engine_signals":sorted(flags),"same_host_files":len(local),"missing_requests":req.get("missing",0),"blocked_requests":req.get("blocked",0),"page_errors":row.get("page_errors",0)})
    assert len(result)==10
    return result
def classify(d):
    rows=runtime_blockers(d)
    return {"inspected":len(rows),"actions":dict(collections.Counter(x["action"] for x in rows)),"engine_signals":dict(collections.Counter(flag for x in rows for flag in x["engine_signals"])),"missing_requests":sum(x["missing_requests"] for x in rows),"page_errors":sum(x["page_errors"] for x in rows),"gameplay_verified":0}
def build_queue(d):
    rows=runtime_blockers(d)
    counts=collections.Counter(x["action"] for x in rows)
    # This is a bounded deterministic triage queue, not GLM inference or execution authorization.
    order=("INSPECT_MISSING_DYNAMIC_REQUESTS","INSPECT_ENGINE_EXCEPTION","INSPECT_BOOTSTRAP_WAIT_OR_DOM","REVIEW_BOOTSTRAP_EVIDENCE")
    return {"queue":[{"action":a,"count":counts[a],"requires_independent_executor":True} for a in order if counts[a]],"pending":sum(counts.values()),"dispatch_authorized":False,"gameplay_verified":0,"model_needed_for_strategy":True}
def compute(stage,d):
    return {"TRIAGE_BOOTSTRAP":triage,"CHECK_STATIC_DEPENDENCIES":inspect,"CLASSIFY_RUNTIME_BLOCKERS":classify,"BUILD_BOUNDED_WORK_QUEUE":build_queue}[stage](d)
def marker(stage,source_blob,result):
    return {"scope":"DETERMINISTIC_CPU_TASK","stage":stage,"source_run":SOURCE,"source_blob":source_blob,"result":result,"gameplay_certified":False}
def verify(stage):
    doc,blob=load_source()
    with open(os.environ["RUNNER_TEMP"]+"/cvp-result.json") as f:r=json.load(f)
    expected=marker(stage,blob,compute(stage,doc))
    assert r==expected
    print("CVP_EVENT_TASK_VERIFIED",json.dumps(r,sort_keys=True),flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("stage",choices=TASKS);a.add_argument("--verify",action="store_true");args=a.parse_args()
    if args.verify:verify(args.stage);return
    doc,blob=load_source()
    result=compute(args.stage,doc)
    r=marker(args.stage,blob,result)
    pathlib.Path(os.environ["RUNNER_TEMP"]+"/cvp-result.json").write_text(json.dumps(r))
    print("CVP_EVENT_TASK_EXECUTED",json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
