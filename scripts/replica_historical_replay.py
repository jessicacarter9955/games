#!/usr/bin/env python3
"""Replay previously observed game inputs with image guards in private staging.

Local mirror only. No external requests, no speculative coordinates, no PASS.
The standalone Blocks baseline is not the Reskinner gameplay gate.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import io
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import build_opener, ProxyHandler

from validate_replica_gate import sha256
from replica_worker_v2 import dump
from replica_frame_discovery import find_game_canvas


GAMES = ("idlecrusherclicker", "blocksandthatit")


def distance(before, after, region):
    from PIL import ImageChops, ImageStat
    def patch(im):
        w,h=im.size
        box=tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(region))
        return im.crop(box).convert("RGB").resize((80, 60))
    a,b=patch(before),patch(after)
    delta=sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
    texture=sum(ImageStat.Stat(b).stddev)/3
    return round(delta,3),round(texture,3)


def historical_image(root, rel, expected_hash=None):
    from PIL import Image
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file():
        raise ValueError("Missing prior capture")
    digest=sha256(p)
    if expected_hash and expected_hash!=digest:
        raise ValueError("Prior screenshot hash mismatch")
    with Image.open(p) as im:
        if im.format!="PNG":raise ValueError("Expected native PNG")
        return im.convert("RGB"),digest


def run_game(game, entry, base, root, run_id, crusher_progression=False):
    from PIL import Image
    from playwright.sync_api import sync_playwright
    target=root/game
    lock=target/".replica-v2.lock"
    try:lock.mkdir()
    except FileExistsError:return {"game":game,"status":"LOCKED"}
    folder=target/("historical-replay-"+run_id)
    folder.mkdir()
    trace={"game":game,"entry":entry,"status":"PARTIAL","captures":[],"inputs":[],
           "guards":[],"requests":[],"runtime_observations":[],"errors":[]}
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,args=["--no-proxy-server"])
            blocks=game=="blocksandthatit"
            ctx=browser.new_context(viewport={"width":1500 if blocks else 3200,
                                              "height":1000 if blocks else 2000},
                                    device_scale_factor=1,service_workers="block")
            try:
                ctx.route("**/*",lambda route:route.continue_()
                          if route.request.url.startswith((base+"/","data:","blob:"))
                          else route.abort())
                observer=Path(__file__).with_name("replica_runtime_observer.js")
                if observer.is_file():ctx.add_init_script(path=str(observer))
                page=ctx.new_page()
                from replica_v3_response_bytes import attach
                attach(page,base,trace)
                page.on("response",lambda r:trace["requests"].append(
                    {"url":r.url.split("?")[0],"status":r.status}))
                page.on("pageerror",lambda e:trace["errors"].append(type(e).__name__))
                trace["mode"]="standalone_baseline" if blocks else "actual_previewer"
                if blocks:
                    page.goto(base+entry,wait_until="domcontentloaded",timeout=30000)
                else:
                    page.goto(base+"/reskinner/?historic="+game+"#game="+game,
                              wait_until="domcontentloaded",timeout=30000)
                frame,canvas=find_game_canvas(page,entry,trace,timeout=85,
                                              standalone=blocks)
                if canvas is None:raise RuntimeError("No verified game canvas")
                from replica_canvas_capture import grab,checked_box
                def read():
                    return Image.open(io.BytesIO(grab(page,frame,canvas,entry,base))).convert("RGB")
                def guard(label,reference,regions,timeout=40):
                    end=time.monotonic()+timeout
                    result=None
                    while time.monotonic()<end:
                        im=read()
                        metrics=[distance(reference,im,rect) for rect in regions]
                        result={"label":label,"metrics":metrics,"size":list(im.size),
                                "reference_size":list(reference.size)}
                        size_ok=abs(im.width/im.height-reference.width/reference.height)<0.04
                        if size_ok and all(d<=18 for d,texture in metrics) and max(t for _,t in metrics)>=8:
                            result["matched"]=True
                            trace["guards"].append(result)
                            return True
                        page.wait_for_timeout(1000)
                    result=result or {"label":label}
                    result["matched"]=False
                    trace["guards"].append(result)
                    return False
                def capture(label):
                    p=folder/(label+".png")
                    grab(page,frame,canvas,entry,base,p)
                    with Image.open(p) as im:
                        size=list(im.size);im.verify()
                    dims=canvas.evaluate("e=>({width:e.width,height:e.height,dpr:devicePixelRatio,"
                                         "cssWidth:e.getBoundingClientRect().width,"
                                         "cssHeight:e.getBoundingClientRect().height})")
                    trace["captures"].append({"file":p.name,"sha256":sha256(p),
                        "dimensions":size,"canvas":dims,"epoch":time.time()})
                    try:
                        obs=frame.evaluate("()=>window.__replicaAuditObserve?.()||null")
                        if obs:trace["runtime_observations"].append({"capture":p.name,"data":obs})
                    except Exception:pass
                def point(x,y):
                    box=checked_box(page,frame,canvas,entry,base)
                    return box["x"]+x*box["width"],box["y"]+y*box["height"]
                def click(x,y,label):
                    page.mouse.click(*point(x,y))
                    trace["inputs"].append({"action":"click","at":[x,y],
                                             "expected":label,"epoch":time.time()})
                if blocks:
                    ref,hash1=historical_image(target,"input-before.png")
                    prior=json.loads((target/"input-trace.json").read_text(encoding="utf-8"))
                    action=prior["actions"][0]
                    if prior["viewport"]!=[1500,1000] or ref.size!=(1500,1000):
                        raise ValueError("Prior coordinate basis changed")
                    trace["historical_reference"]={"file":"input-before.png","sha256":hash1}
                    box=canvas.bounding_box()
                    if not box or max(abs(box[k]-v) for k,v in
                        {"x":0,"y":0,"width":1500,"height":1000}.items())>3:
                        capture("baseline-unmatched-geometry")
                        raise RuntimeError("Prior full-viewport coordinate basis not reproduced")
                    regions=[(0.0,.22,.18,.72),(.78,.12,.98,.35),(.22,.19,.73,.72)]
                    # A random offered piece may differ from the recorded piece.
                    # The old drag is only replayed if the piece and empty board match.
                    if not guard("empty-board-and-piece",ref,regions,15):
                        capture("baseline-unmatched-state")
                        # The settings control is independent of the random piece.
                        # Verify its own static region and the surrounding UI first.
                        if not guard("settings-control",ref,[(.88,.01,.98,.12),
                                                            (0,.22,.18,.72)],8):
                            raise RuntimeError("Historical board/piece and settings not reproduced")
                        click(1415/1500,80/1000,"Settings dialog opens")
                        page.wait_for_timeout(700)
                        capture("settings-with-alternate-piece")
                        trace["status"]="SETTINGS_REVIEW_REQUIRED_RANDOM_PIECE"
                        dump(folder/"trace.json",trace)
                        return {"game":game,"mode":trace["mode"],"status":trace["status"],
                                "captures":len(trace["captures"]),"inputs":len(trace["inputs"]),
                                "guards":trace["guards"]}
                    capture("before-first-drag")
                    a=action["from"];z=action["to"]
                    page.mouse.move(*point(a[0]/1500,a[1]/1000))
                    page.mouse.down()
                    try:page.mouse.move(*point(z[0]/1500,z[1]/1000),steps=20)
                    finally:page.mouse.up()
                    trace["inputs"].append({"action":"drag","from":a,"to":z,
                                            "expected":action["observed"],"epoch":time.time()})
                    page.wait_for_timeout(900)
                    capture("after-first-drag")
                    ref_after,_=historical_image(target,"input-after.png")
                    guard("expected-scored-board",ref_after,[(.0,.32,.18,.69),(.26,.25,.75,.76)],8)
                    capture("score-review")
                    # Open only historically observed settings control, no reset or transactions.
                    click(1415/1500,80/1000,"Settings dialog opens")
                    page.wait_for_timeout(700)
                    capture("settings")
                else:
                    hist=json.loads((target/"finish-input-01/trace.json").read_text(encoding="utf-8"))
                    refs={}
                    for rec in hist["records"]:
                        img,digest=historical_image(target,"finish-input-01/"+rec["name"]+".png",rec["sha256"])
                        refs[rec["name"]]=img
                    trace["historical_reference"]={"file":"finish-input-01/trace.json",
                                                   "sha256":sha256(target/"finish-input-01/trace.json")}
                    ui=[(.02,.03,.39,.93),(.43,.48,.92,.76)]
                    # A fresh profile may be tutorial or already running. Only act after guard.
                    if not guard("initial-game-ui",refs["01-tutorial"],ui,70):
                        capture("initial-unmatched")
                        raise RuntimeError("Historical gameplay UI not reached")
                    capture("before-tutorial")
                    first=hist["inputs"][0]
                    click(first["x"],first["y"],"Tutorial advances")
                    page.wait_for_timeout(2000)
                    capture("after-tutorial-one")
                    if guard("tutorial-next",refs["02-tutorial-next"],ui,10):
                        second=hist["inputs"][1]
                        click(second["x"],second["y"],"Tutorial advances again")
                        page.wait_for_timeout(2000)
                        capture("after-tutorial-two")
                    if not guard("crusher-controls",refs["03-probe"],ui,12):
                        raise RuntimeError("Observed crusher controls not reproduced")
                    capture("before-crusher-inputs")
                    if crusher_progression:
                        from replica_crusher_progression import run
                        run(read,capture,click,page.wait_for_timeout,target,trace)
                    else:
                        for i in range(5):
                            click(.75,.55,"Crusher interaction / progression candidate")
                            page.wait_for_timeout(600)
                            capture("crusher-click-"+str(i+1))
                        click(.515,.065,"Historical settings control opens")
                        page.wait_for_timeout(1000)
                        capture("settings")
                trace["status"]="INPUT_REPLAY_REVIEW_REQUIRED"
            finally:
                ctx.close()
                browser.close()
    except Exception as e:
        trace["error_detail"]=str(e)[:800]
        trace["status"]="BLOCKED_OR_PARTIAL"
    finally:
        dump(folder/"trace.json",trace)
        lock.rmdir()
    return {"game":game,"mode":trace.get("mode"),"status":trace["status"],
            "captures":len(trace["captures"]),"inputs":len(trace["inputs"]),
            "guards":trace["guards"],"error":trace.get("error_detail"),"crusher_progression":trace.get("crusher_progression")}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path)
    p.add_argument("--staging",type=Path)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--crusher-progression",action="store_true")
    p.add_argument("--games",nargs="+",choices=GAMES,default=list(GAMES))
    args=p.parse_args()
    if args.self_test:
        assert GAMES==("idlecrusherclicker","blocksandthatit")
        print("PASS: explicit replay scope")
        return
    if not args.repo or not args.staging:p.error("repo and staging required")
    root=args.staging.resolve();repo=args.repo.resolve()
    if not root.is_dir() or root.is_relative_to(repo):raise ValueError("Private staging required")
    run_id=str(time.time_ns())
    control=root/("historical-control-"+run_id);control.mkdir()
    ready=control/"server-ready.json"
    with (control/"server.log").open("wb") as log:
        child=subprocess.Popen([sys.executable,"-u",str(Path(__file__).with_name("replica_private_server.py")),
          "--repo",str(repo),"--downloads",str(Path.home()/"Downloads"),"--ready",str(ready)],
          stdout=log,stderr=subprocess.STDOUT)
        try:
            end=time.monotonic()+90
            while not ready.is_file() and child.poll() is None and time.monotonic()<end:time.sleep(.25)
            if not ready.is_file():raise RuntimeError("Private server not ready")
            base="http://127.0.0.1:"+str(json.loads(ready.read_text())["port"])
            with build_opener(ProxyHandler({})).open(base+"/reskinner/catalog.json",timeout=30) as response:
                catalog={g["id"]:g for g in json.load(response)["games"]}
            with cf.ThreadPoolExecutor(max_workers=2) as pool:
                futures=[pool.submit(run_game,g,catalog[g]["entry"],base,root,run_id,args.crusher_progression) for g in args.games]
                for future in cf.as_completed(futures):print("REPLAY",json.dumps(future.result()),flush=True)
        finally:
            child.terminate()
            try:child.wait(timeout=10)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=10)

if __name__=="__main__":main()
