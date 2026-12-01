"""Finite, resumable audit recovery for any catalog game. No gate self-approval."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from validate_replica_gate import validate,DELIVERY,GREEN,sha256
from replica_worker_v2 import dump
from replica_autofix import choose,latest_failure,model_infer

HISTORICAL={"idlecrusherclicker","blocksandthatit"}
SDK={"wordgameswordsearchlyg","wordgameswordwipe"}
EXCLUDED={"mahjongg","wordmeister"}
def state(root,game):
    g=root/game
    cp=g/"gate-checkpoint.json"
    try:
        check=validate(cp,"delivery") if cp.is_file() else {}
    except (OSError,ValueError,TypeError):
        check={"errors":["Invalid checkpoint"],"statuses":{}}
    pending=[k for k in DELIVERY if check.get("statuses",{}).get(k) not in GREEN]
    # Every trace is a candidate until semantic review; a count is not certification.
    images=set();inputs=0;errors=set();modes=set()
    for pattern in ("v2-*/local/trace.json","historical-replay-*/trace.json","original-portal-*/trace.json","v2-*/sdk-diagnostic/trace.json"):
        for p in sorted(g.glob(pattern))[-5:]:
            try:
                if p.stat().st_size>30_000_000 or not p.resolve().is_relative_to(g.resolve()):continue
                doc=json.loads(p.read_text(encoding="utf-8"))
                modes.add(str(doc.get("mode",doc.get("network_mode",pattern))))
                inputs=max(inputs,len(doc.get("inputs",[])))
                for c in doc.get("captures",[]):
                    file=(p.parent/c["file"]).resolve()
                    if file.is_relative_to(g.resolve()) and file.is_file() and sha256(file)==c.get("sha256"):images.add(c["sha256"])
                if doc.get("error_type"):errors.add(doc["error_type"])
                if doc.get("exception_type"):errors.add(doc["exception_type"])
            except (OSError,ValueError,KeyError,TypeError):errors.add("TRACE_UNREADABLE")
    return {"ready":check.get("ready",False),"pending":pending,
            "validator_errors":check.get("errors",[]),"images":len(images),"max_inputs":inputs,"errors":sorted(errors),"modes":sorted(modes)}

def strategies(game,status):
    if status["ready"]:return []
    result=[]
    if game in HISTORICAL and any(x in status["pending"] for x in ("local_gameplay","screenshots","states_variants")):
        result.append("historical")
    if any(x in status["pending"] for x in ("local_gameplay","screenshots","elements","audio","animations_fx","assets","original_gameplay")):
        result.extend(["local_clip","local_cdp","local_element"])
    if game in SDK and "local_gameplay" in status["pending"]:result.append("sdk_diagnostic")
    if game in {"blocksandthatit","wordgameswordsearchlyg"} and status["images"]>0 and "local_gameplay" in status["pending"]:result.append("solver_calibration")
    if "atlas" in status["pending"]:result.append("atlas")
    if "original_gameplay" in status["pending"]:result.append("reference")
    return result

def command(strategy,game,repo,root,folder):
    s=Path(__file__).parent
    worker=[str(s/"replica_worker_v2.py"),"--repo",str(repo),"--staging",str(root),"--workers","1","--games",game]
    if strategy=="historical":
        return [str(s/"replica_historical_replay.py"),"--repo",str(repo),"--staging",str(root),"--games",game]
    if strategy.startswith("local_"):
        return worker+["--capture-mode",strategy.split("_")[1]]
    if strategy=="sdk_diagnostic":
        return worker+["--sdk-probe"]+(["--wordwipe-menu"] if game=="wordgameswordwipe" else [])
    if strategy=="solver_calibration":
        return [str(s/"replica_dynamic_gameplay.py"),"--root",str(root),"--out",str(folder/"solver"),"--games",game]
    if strategy=="reference":
        from capture_private_reference import REFERENCES
        if game not in REFERENCES:raise ValueError("Original portal not configured")
        return [str(s/"capture_private_reference.py"),"--staging",str(root),"--games",game]
    if strategy=="atlas":
        return [str(s/"replica_atlas_validate.py"),"--repo",str(repo),"--root",str(root),"--out",str(folder/"atlas"),"--games",game]
    raise ValueError("Unregistered recovery strategy")

def run_one(cmd,log,timeout):
    with log.open("wb") as stream:
        process=subprocess.Popen([sys.executable,"-u",*cmd],stdout=stream,stderr=subprocess.STDOUT)
        try:return {"exit_code":process.wait(timeout=timeout)}
        except subprocess.TimeoutExpired:
            # Only terminate descendants of the worker we launched.
            if sys.platform=="win32":
                subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15,check=False)
            else:process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=10)
            return {"exit_code":None,"timeout":True}

def recover(root,repo,games,out,max_jobs,infer=None,code_repair=False):
    out.mkdir()
    from replica_sdk_policy import sdk_dependency
    sdk_policy=sdk_dependency
    if code_repair:
        from replica_code_repair import repair,compile_policy
        from replica_agent_loop import memory_guard
        try:
            memory_guard("qwen3.5:9b")
            decision=repair(out/"code-repair")
            if decision["status"]=="ACTIVATED_IN_ISOLATION":
                sdk_policy=compile_policy((out/"code-repair"/"active-policy.py").read_text(encoding="utf-8"))
        except Exception as e:print("CODE_REPAIR_FALLBACK",type(e).__name__,flush=True)
    ledger=[]
    seen=set()
    # Fair queue: every game gets one attempt before the next strategy.
    for _ in range(len(__import__("replica_autofix").OPERATIONS)):
        any_job=False
        for game in games:
            before=state(root,game)
            todo=[x for x in strategies(game,before) if (game,x) not in seen]
            if not todo or len(ledger)>=max_jobs:continue
            category=latest_failure(root,game,sdk_policy=sdk_policy)
            history=[{"strategy":x["strategy"],"outcome":x["status"]} for x in ledger if x["game"]==game]
            strategy,selection=choose(category,todo,history,infer)
            seen.add((game,strategy));any_job=True
            folder=out/(game+"-"+strategy);folder.mkdir()
            try:
                result=run_one(command(strategy,game,repo,root,folder),folder/"worker.log",420)
            except Exception as e:result={"error":type(e).__name__}
            after=state(root,game)
            row={"game":game,"strategy":strategy,"execution":result,"before":before,"after":after,"category":category,"selection":selection,
                 "new_verified_image_hashes":max(0,after["images"]-before["images"]),
                 "status":"CERTIFIED" if after["ready"] else "RECOVERY_EVIDENCE_ONLY" if after["images"]>before["images"] or after["max_inputs"]>before["max_inputs"] else "NO_MEASURED_PROGRESS"}
            ledger.append(row)
            dump(out/"ledger.json",ledger)
            print("RECOVERY",json.dumps({k:v for k,v in row.items() if k not in ("before","after")}),flush=True)
        if not any_job or len(ledger)>=max_jobs:break
    results=[{"game":g,**state(root,g)} for g in games]
    final={"games":results,"attempts":len(ledger),"complete":all(x["ready"] for x in results),
           "unresolved": [{"game":x["game"],"pending":x["pending"],"next":"Independent semantic review or new reviewed adapter required"} for x in results if not x["ready"]]}
    dump(out/"summary.json",final)
    return final

def self_test():
    with tempfile.TemporaryDirectory() as d:
        r=Path(d);s=state(r,"newgame")
        assert not s["ready"] and len(s["pending"])==12
        assert strategies("newgame",s)==["local_clip","local_cdp","local_element","atlas","reference"]
        assert strategies("idlecrusherclicker",s)[0]=="historical"
        assert not strategies("newgame",{"ready":True})
        try:command("shell","newgame",r,r,r)
        except ValueError:pass
        else:raise AssertionError("Unregistered strategy")
    print("PASS: arbitrary game routing, bounded strategy registry, fail-closed gates")

def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true")
    p.add_argument("--root",type=Path);p.add_argument("--repo",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--games",nargs="+");p.add_argument("--max-jobs",type=int,default=12);p.add_argument("--ai-autofix",action="store_true");p.add_argument("--code-repair",action="store_true");a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.root,a.repo,a.out,a.games)):p.error("root repo out games required")
    root,repo,out=a.root.resolve(),a.repo.resolve(),a.out.resolve()
    if not root.is_dir() or root.is_relative_to(repo) or not out.is_relative_to(root) or out==root or out.exists():raise ValueError("Private output required")
    if not 1<=a.max_jobs<=60 or len(set(a.games))!=len(a.games) or any(not re.fullmatch("[a-z0-9]+",x) or x in EXCLUDED for x in a.games):raise ValueError("Invalid scope")
    infer=None
    if a.ai_autofix:
        from replica_agent_loop import memory_guard
        try:
            memory_guard("qwen3.5:9b");infer=model_infer
        except RuntimeError:print("AUTOFIX_MODEL_UNAVAILABLE: deterministic recovery remains active",flush=True)
    result=recover(root,repo,a.games,out,a.max_jobs,infer,code_repair=a.code_repair)
    print("RECOVERY_SUMMARY",json.dumps({"complete":result["complete"],"attempts":result["attempts"],"unresolved":len(result["unresolved"])}),flush=True)
    if not result["complete"]:raise SystemExit(2)
if __name__=="__main__":main()
