#!/usr/bin/env python3
"""Read-only per-game evidence review; run privately, never promote a gate."""
from __future__ import annotations
import argparse
import concurrent.futures as cf
import json
import re
import tempfile
from collections import Counter
from pathlib import Path
from validate_replica_gate import validate, sha256, PREASSEMBLY
from replica_evidence_tools import analyze_trace, validate_recipe
from replica_worker_v2 import dump

GAMES = ("idlecrusherclicker","blocksandthatit","wordgameswordsearchlyg",
         "wordgameswordwipe","cardsheartsclassic","hexastack","cardsdominoduel",
         "cardssocialsolitaire","cuttherope")

def review_game(root, game, destination):
    g = root / game
    result = {"game":game,"status":"REVIEW_REQUIRED","certified":False,
              "traces":[],"atlas":[],"issues":[]}
    cp=g/"gate-checkpoint.json"
    if cp.is_file():
        check=validate(cp,"preassembly")
        result["preassembly_ready"]=check["ready"]
        result["pending_gates"]=[k for k in PREASSEMBLY
            if check["statuses"].get(k) not in ("PASS","VERIFIED_NA")]
        result["gate_errors"]=check["errors"]
    else:
        result["preassembly_ready"]=False
        result["pending_gates"]=list(PREASSEMBLY)
    # Never classify SDK or standalone baseline as certified gameplay.
    patterns=("v2-*/local/trace.json","historical-replay-*/trace.json",
              "original-portal-*/trace.json","v2-*/sdk-diagnostic/trace.json")
    traces=sorted({f for pattern in patterns for f in g.glob(pattern) if f.is_file()})
    for f in traces[-40:]:
        try:
            if f.stat().st_size>30_000_000 or not f.resolve().is_relative_to(g.resolve()):
                raise ValueError("Trace outside review budget")
            doc=json.loads(f.read_text(encoding="utf-8"))
            analysis=analyze_trace(f)
            kinds=Counter()
            draw_kinds=Counter()
            for obs in doc.get("runtime_observations",[]):
                data=obs.get("data",{})
                for a in data.get("audio",[]):
                    kinds[str(a.get("kind","unknown"))]+=1
                for d in data.get("draws",[]):
                    draw_kinds[str(d.get("kind","unknown"))]+=1
            result["traces"].append({"file":f.relative_to(g).as_posix(),"sha256":sha256(f),
                "status":doc.get("status"),"mode":doc.get("mode",doc.get("network_mode","unclassified")),
                "input_count":len(doc.get("inputs",[])),"images":analysis["images"],
                "issues":analysis["issues"],"audio_observation_counts":dict(kinds),
                "draw_observation_counts":dict(draw_kinds)})
        except Exception as exc:
            result["issues"].append({"trace":f.relative_to(g).as_posix(),"error":type(exc).__name__})
    for f in sorted(g.glob("v2-*/atlas-candidates.json"))[-3:]:
        try:
            if f.stat().st_size>30_000_000:raise ValueError("Atlas budget")
            a=json.loads(f.read_text(encoding="utf-8"))
            result["atlas"].append({"file":f.relative_to(g).as_posix(),"sha256":sha256(f),
                "frame_candidates":len(a.get("frames",[])),
                "unresolved":len(a.get("unresolved_formats",[]))})
        except Exception as exc:result["issues"].append({"atlas":type(exc).__name__})
    # Recipes are inputs, not automatically authored from an unreviewed screenshot.
    recipe=g/"reviewed-local-replay.json"
    result["adapter"]="HISTORICAL_ADAPTER" if game in GAMES[:2] else "REVIEWED_RECIPE_REQUIRED"
    if recipe.is_file():
        try:
            d=json.loads(recipe.read_text(encoding="utf-8"))
            validate_recipe(d,game,d.get("entry"))
            result["adapter"]="RECIPE_AVAILABLE_REQUIRES_RUNTIME_ENTRY_CHECK"
        except Exception as exc:result["adapter"]="INVALID_RECIPE:"+type(exc).__name__
    result["publication_manifest_present"]=(g/"publication-manifest.json").is_file()
    dump(destination/(game+".json"),result)
    return {"game":game,"traces":len(result["traces"]),
            "images":sum(len(x["images"]) for x in result["traces"]),
            "image_issues":sum(len(x["issues"]) for x in result["traces"]),
            "audio_traces":sum(bool(x["audio_observation_counts"]) for x in result["traces"]),
            "atlas_candidates":max((x["frame_candidates"] for x in result["atlas"]),default=0),
            "pending":len(result["pending_gates"]),"adapter":result["adapter"],
            "preassembly_ready":result["preassembly_ready"],
            "manifest_present":result["publication_manifest_present"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--workers",type=int,default=3)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/"review";out.mkdir()
            result=review_game(root,GAMES[0],out)
            assert not result["preassembly_ready"] and result["pending"]==11
            assert (out/(GAMES[0]+".json")).is_file()
        print("PASS: missing evidence remains blocked")
        return
    if not a.root or not a.out:p.error("root and out required")
    root=a.root.resolve();out=a.out.resolve()
    if not root.is_dir() or not out.is_relative_to(root) or out.exists() or out==root:
        raise ValueError("New private review directory required")
    if not 1<=a.workers<=3:raise ValueError("Worker limit")
    out.mkdir()
    rows=[]
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        jobs={pool.submit(review_game,root,g,out):g for g in GAMES}
        for future in cf.as_completed(jobs):
            try:r=future.result()
            except Exception as exc:r={"game":jobs[future],"error":type(exc).__name__}
            rows.append(r);print("REVIEW",json.dumps(r),flush=True)
    dump(out/"summary.json",rows)

if __name__=="__main__":main()
