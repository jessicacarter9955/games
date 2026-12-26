#!/usr/bin/env python3
"""V3 private worker: analyze existing immutable captures, build candidate states."""
from __future__ import annotations
import argparse
import concurrent.futures as cf
import json
import tempfile
import time
from pathlib import Path
from replica_v3_adapters import FAMILIES
from replica_v3_vision import analyze,hamming,digest,load
from replica_v3_perception import word_candidates,number_candidates,calibrated_grid
from replica_v3_adapters import block_moves
from replica_worker_v2 import dump
from validate_replica_gate import validate,PREASSEMBLY

def run(root,game,out,ocr):
    g=root/game;dest=out/game;dest.mkdir()
    result={"game":game,"family":FAMILIES[game],"status":"CANDIDATES_ONLY",
            "images":[],"issues":[],"state_candidates":[],"transitions":[]}
    cp=g/"gate-checkpoint.json"
    check=validate(cp,"preassembly") if cp.is_file() else {"ready":False,"statuses":{}}
    result["pending_gates"]=[k for k in PREASSEMBLY if check["statuses"].get(k) not in ("PASS","VERIFIED_NA")]
    result["preassembly_ready"]=check["ready"]
    patterns=("historical-replay-*/trace.json","v2-*/local/trace.json",
              "v2-*/sdk-diagnostic/trace.json","original-portal-*/trace.json")
    traces=sorted({p for pattern in patterns for p in g.glob(pattern) if p.is_file()})
    seen=set();groups=[]
    for f in traces[-40:]:
        if len(result["images"])>=48:break
        try:
            if f.stat().st_size>30_000_000:raise ValueError("Trace budget")
            if not f.resolve().is_relative_to(g.resolve()):raise ValueError("External trace")
            trace=json.loads(f.read_text(encoding="utf-8"))
            previous=None
            for c in trace.get("captures",[]):
                if len(result["images"])>=48:break
                name=c.get("file")
                if not isinstance(name,str) or Path(name).name!=name:continue
                p=(f.parent/name).resolve()
                if not p.is_relative_to(g.resolve()) or p.suffix.lower()!=".png":continue
                h=digest(p)
                if h!=c.get("sha256"):raise ValueError("Capture hash mismatch")
                if h in seen:continue
                seen.add(h)
                n=len(result["images"])+1
                row=analyze(p,dest/("candidate-%03d.png"%n),ocr)
                row.update({"source":p.relative_to(g).as_posix(),"trace":f.relative_to(g).as_posix(),
                            "annotation":"candidate-%03d.png"%n,"mode":trace.get("mode",trace.get("network_mode","unclassified"))})
                # Cluster only same-size, same-mode images. Similarity is not state identity.
                dh=int(row["dhash"],16)
                group=next((x for x in groups if x["size"]==row["size"] and x["mode"]==row["mode"]
                            and hamming(x["hash"],dh)<=4),None)
                if group is None:
                    group={"id":"candidate-%03d"%(len(groups)+1),"size":row["size"],
                           "mode":row["mode"],"hash":dh,"members":[]};groups.append(group)
                group["members"].append(row["source"])
                row["state_candidate"]=group["id"]
                tokens=row["ocr"]["tokens"]
                row["number_candidates"]=number_candidates(tokens)
                if FAMILIES[game] in ("word_search","word_wipe"):
                    row["solver_candidates"]=word_candidates(tokens,row["size"],FAMILIES[game]=="word_wipe")
                profile=g/"reviewed-v3-board-profile.json"
                if FAMILIES[game]=="block" and profile.is_file():
                    cfg=json.loads(profile.read_text(encoding="utf-8"))
                    board=calibrated_grid(load(p),cfg)
                    if board is not None:
                        row["solver_candidates"]={"status":"CANDIDATES_ONLY","board":board,
                            "moves":block_moves(board,cfg["piece"])}
                result["images"].append(row)
                if previous is not None and previous!=group["id"]:
                    result["transitions"].append({"from":previous,"to":group["id"],
                       "trace":f.relative_to(g).as_posix(),"kind":"observed_image_sequence_not_verified_action"})
                previous=group["id"]
        except Exception as e:result["issues"].append({"trace":f.relative_to(g).as_posix(),"error":type(e).__name__})
    result["state_candidates"]=groups
    result["contract_present"]=(g/"reviewed-v3-contract.json").is_file()
    result["semantic_review_required"]=True
    dump(dest/"review.json",result)
    return {"game":game,"family":FAMILIES[game],"images":len(result["images"]),
            "regions":sum(len(r["regions"]) for r in result["images"]),
            "states":len(groups),"transitions":len(result["transitions"]),
            "ocr_status":sorted({r["ocr"]["status"] for r in result["images"]}),
            "issues":len(result["issues"]),"contract_present":result["contract_present"],
            "ocr_tokens":sum(len(r["ocr"]["tokens"]) for r in result["images"]),
            "number_candidates":sum(len(r["number_candidates"]) for r in result["images"]),
            "solver_moves":sum(len(r.get("solver_candidates",{}).get("moves",[])) for r in result["images"]),
            "preassembly_ready":result["preassembly_ready"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--workers",type=int,default=2)
    p.add_argument("--ocr",action="store_true");p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"out";out.mkdir()
            assert run(root,"idlecrusherclicker",out,False)["preassembly_ready"] is False
        print("PASS: empty evidence cannot certify")
        return
    if not a.root or not a.out:p.error("root and out required")
    root=a.root.resolve();out=a.out.resolve()
    if not root.is_dir() or not out.is_relative_to(root) or out==root or out.exists() or not 1<=a.workers<=3:
        raise ValueError("Private output or worker limit")
    out.mkdir()
    rows=[]
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        tasks={pool.submit(run,root,g,out,a.ocr):g for g in FAMILIES}
        for f in cf.as_completed(tasks):
            try:row=f.result()
            except Exception as e:row={"game":tasks[f],"error":type(e).__name__}
            rows.append(row);print("V3",json.dumps(row),flush=True)
    dump(out/"summary.json",rows)
if __name__=="__main__":main()
