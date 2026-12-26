"""Review runtime observations with deduplicated event timing and source geometry."""
import argparse
import json
import math
import re
import tempfile
from pathlib import Path
from collections import Counter
from replica_worker_v2 import dump
from validate_replica_gate import sha256

def numeric(xs,n):
    return isinstance(xs,list) and len(xs)==n and all(type(x) in (int,float) and math.isfinite(x) for x in xs)

def draw_geometry(event):
    a=event.get("args");m=event.get("matrix")
    if event.get("kind")!="drawImage" or not numeric(m,6):return None
    if numeric(a,8):src=a[:4];x,y,w,h=a[4:]
    elif numeric(a,4):src=None;x,y,w,h=a
    else:return None
    if min(w,h)<=0 or (src and min(src[2:])<=0):return None
    A,B,C,D,E,F=m
    pts=[(A*xx+C*yy+E,B*xx+D*yy+F) for xx,yy in ((x,y),(x+w,y),(x,y+h),(x+w,y+h))]
    xs,ys=zip(*pts)
    return {"source_rect":src,"canvas_bounds":[min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)],
            "matrix":m,"source":event.get("source"),"canvas":event.get("canvas"),
            "image_id":event.get("imageId")}

def unique(events):
    seen=set();rows=[]
    for event in events:
        if not isinstance(event,dict):continue
        key=json.dumps(event,sort_keys=True,ensure_ascii=False,separators=(",",":"))
        if key in seen:continue
        seen.add(key);rows.append(event)
    return rows

def analyze(doc):
    records=doc.get("runtime_observations",[])
    audio=[];draws=[];animations=[]
    for record in records:
        data=record.get("data") or {}
        audio.extend(data.get("audio",[]));draws.extend(data.get("draws",[]))
        animations.extend([{**a,"capture":record.get("capture")} for a in data.get("animations",[]) if isinstance(a,dict)])
    audio,draws=unique(audio),unique(draws)
    fingerprints={x.get("buffer"):x.get("pcm_sha256") for x in audio
        if x.get("kind")=="buffer_fingerprint" and isinstance(x.get("pcm_sha256"),str)}
    starts={};segments=[];unpaired=0
    for event in sorted(audio,key=lambda x:x.get("time",0) or 0):
        kind=event.get("kind");node=event.get("node")
        if kind=="start" and node is not None:starts[node]=event
        elif kind=="stop" and node in starts:
            start=starts.pop(node)
            if type(event.get("time")) in (int,float) and type(start.get("time")) in (int,float):
                segments.append({"node":node,"buffer":start.get("buffer"),"pcm_sha256":fingerprints.get(start.get("buffer")),
                    "observed_start_ms":start["time"],"observed_stop_ms":event["time"],
                    "observed_interval_ms":max(0,event["time"]-start["time"]),"status":"CALL_INTERVAL_NOT_AUDIBLE_DURATION"})
        elif kind=="stop":unpaired+=1
    geom=[g for event in draws if (g:=draw_geometry(event)) is not None]
    # Group exact source rectangles; repeated draw calls are not extra assets.
    frames=unique([{"source":g["source"],"rect":g["source_rect"]} for g in geom if g["source"] and g["source_rect"]])
    return {"status":"CANDIDATES_ONLY","audio_events":audio,"audio_segments":segments,
            "unpaired_start":len(starts),"unpaired_stop":unpaired,"pcm_fingerprints":fingerprints,
            "draw_events":len(draws),"draw_geometry":unique(geom),"atlas_source_rects":frames,
            "text_draws":unique([x for x in draws if x.get("kind") in ("fillText","strokeText")]),
            "dom_animations":unique(animations),
            "missing":["Input-to-effect semantic associations","Audio source and audible output verification","WebGL geometry and complete state coverage"]}

def review(root,out,games):
    out.mkdir()
    rows=[]
    for game in games:
        g=root/game;dest=out/game;dest.mkdir()
        reports=[]
        for pattern in ("v2-*/local/trace.json","historical-replay-*/trace.json","v2-*/sdk-diagnostic/trace.json"):
            for f in sorted(g.glob(pattern))[-5:]:
                try:
                    if not f.resolve().is_relative_to(g.resolve()) or f.stat().st_size>30_000_000:continue
                    doc=json.loads(f.read_text(encoding="utf-8"))
                    result=analyze(doc)
                    result["trace"]=f.relative_to(g).as_posix()
                    result["trace_sha256"]=sha256(f)
                    reports.append(result)
                except (ValueError,OSError,TypeError,KeyError):continue
        dump(dest/"runtime-review.json",reports)
        row={"game":game,"traces":len(reports),"unique_events_per_trace":sum(len(r["audio_events"]) for r in reports),
             "audio_segments":sum(len(r["audio_segments"]) for r in reports),
             "pcm_fingerprints":sum(len(r["pcm_fingerprints"]) for r in reports),
             "draw_geometry":sum(len(r["draw_geometry"]) for r in reports),
             "atlas_rects":sum(len(r["atlas_source_rects"]) for r in reports),
             "dom_animations":sum(len(r["dom_animations"]) for r in reports),"certified":False}
        rows.append(row);print("RUNTIME",json.dumps(row),flush=True)
    dump(out/"summary.json",rows)

def self_test():
    draw={"kind":"drawImage","args":[0,0,10,20,5,6,10,20],"matrix":[2,0,0,2,1,1],"source":"fixture","time":1}
    data={"audio":[{"kind":"start","node":1,"buffer":2,"time":10},{"kind":"stop","node":1,"time":40}],
          "draws":[draw],"animations":[]}
    a=analyze({"runtime_observations":[{"capture":"x","data":data},{"capture":"y","data":data}]})
    assert len(a["audio_events"])==2 and a["audio_segments"][0]["observed_interval_ms"]==30
    assert a["draw_geometry"][0]["canvas_bounds"]==[11,13,20,40] and len(a["atlas_source_rects"])==1
    print("PASS: duplicate snapshots, event interval, transformed geometry and atlas rect")
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true")
    p.add_argument("--root",type=Path);p.add_argument("--out",type=Path);p.add_argument("--games",nargs="+");a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.root,a.out,a.games)):p.error("root out games required")
    root,out=a.root.resolve(),a.out.resolve()
    if not root.is_dir() or not out.is_relative_to(root) or out==root or out.exists() or any(not re.fullmatch("[a-z0-9]+",x) for x in a.games):raise ValueError("Invalid private scope")
    review(root,out,a.games)
if __name__=="__main__":main()
