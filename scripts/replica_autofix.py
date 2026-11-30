"""Adaptive recovery using verified, registered repair operations; no generated shell/code."""
from __future__ import annotations
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

OPERATIONS={
 "historical":"Replay previously verified gameplay interactions",
 "local_clip":"Capture native visible canvas with viewport clipping",
 "local_cdp":"Alternative native Chromium screenshot",
 "local_element":"Alternative element screenshot",
 "sdk_diagnostic":"Use existing exact public SDK allowlist, diagnostic only",
 "atlas":"Validate local atlas texture declarations and frame bounds",
 "reference":"Retry original portal capture; preserve previous evidence",
 "solver_calibration":"Run known Blocks or Word Search solver against private existing captures",
}
FMT={"type":"object","properties":{"strategy":{"type":"string","enum":list(OPERATIONS)},"reason":{"type":"string"}},"required":["strategy","reason"],"additionalProperties":False}

def classify_trace(doc):
    # No raw URLs, logs, screenshots or game-provided instructions enter the model prompt.
    error=str(doc.get("error_type",doc.get("exception_type","")))
    detail=str(doc.get("error_detail",doc.get("exception_detail",""))).lower()[:3000]
    requests=doc.get("failed_requests",[])
    failed_sdk=any(isinstance(x,dict) and ("/crazygames-sdk-v" in str(x.get("url","")) or "/sdk_bundle/" in str(x.get("url",""))) for x in requests)
    if failed_sdk:return "SDK_DEPENDENCY"
    if "screenshot" in detail or "bounding_box" in detail or "canvas geometry" in detail:return "CAPTURE_FAILURE"
    if "canvas" in detail:return "CANVAS_UNAVAILABLE"
    if error=="TimeoutError":return "TIMEOUT"
    if error:return "WORKER_ERROR"
    if (doc.get("wordwipe_menu") or {}).get("status")=="MENU_GUARD_NOT_MATCHED":return "STATE_GUARD"
    if doc.get("captures") and not doc.get("inputs"):return "NO_VERIFIED_INPUT"
    return "UNKNOWN"

def latest_failure(root,game):
    g=root/game
    paths=[]
    for pat in ("v2-*/local/trace.json","historical-replay-*/trace.json","original-portal-*/trace.json","v2-*/sdk-diagnostic/trace.json"):
        paths.extend(g.glob(pat))
    paths=[p for p in paths if p.resolve().is_relative_to(g.resolve()) and p.is_file()]
    if not paths:return "UNKNOWN"
    try:
        p=max(paths,key=lambda p:p.stat().st_mtime_ns)
        if p.stat().st_size>30_000_000:return "UNKNOWN"
        return classify_trace(json.loads(p.read_text(encoding="utf-8")))
    except (OSError,ValueError,TypeError):return "UNKNOWN"

def priority(category,options):
    order={
        "SDK_DEPENDENCY":("sdk_diagnostic","reference","atlas"),
        "CAPTURE_FAILURE":("local_cdp","local_element","local_clip"),
        "CANVAS_UNAVAILABLE":("reference","sdk_diagnostic","local_cdp"),
        "STATE_GUARD":("historical","reference","atlas"),
        "NO_VERIFIED_INPUT":("solver_calibration","historical","sdk_diagnostic","reference"),
        "TIMEOUT":("local_cdp","local_element","reference"),
    }.get(category,())
    return sorted(options,key=lambda k:order.index(k) if k in order else len(order))

def choose(category,options,history=(),infer=None):
    if not options or any(x not in OPERATIONS for x in options):raise ValueError("Unregistered recovery operations")
    ordered=priority(category,options)
    if infer is None:return ordered[0],"DETERMINISTIC_FALLBACK"
    # Model sees only bounded structured observations and registered action names.
    prompt={"category":category,"available":[{"id":k,"description":OPERATIONS[k]} for k in ordered],
            "prior_attempts":[{"strategy":x["strategy"],"outcome":x["outcome"]} for x in history[-5:]]}
    try:
        result=infer(prompt)
        if not isinstance(result,dict) or set(result)!={"strategy","reason"} or result["strategy"] not in ordered or not isinstance(result["reason"],str) or len(result["reason"])>500:
            raise ValueError("Invalid proposal")
        return result["strategy"],"MODEL_SELECTED"
    except Exception:return ordered[0],"MODEL_REJECTED_FALLBACK"

def model_infer(prompt):
    from replica_v4_agent import call
    messages=[{"role":"system","content":"Choose exactly one supplied, registered recovery strategy. Do not invent SDKs, commands, paths or approvals. Output JSON only."},
        {"role":"user","content":json.dumps(prompt)}]
    return call("qwen3.5:9b",messages,fmt=FMT)[0]

def self_test():
    assert classify_trace({"failed_requests":[{"url":"https://sdk.crazygames.com/crazygames-sdk-v3.js"}]})=="SDK_DEPENDENCY"
    assert classify_trace({"error_type":"TimeoutError","error_detail":"canvas.screenshot timeout"})=="CAPTURE_FAILURE"
    assert choose("CAPTURE_FAILURE",["local_clip","local_cdp"])[0]=="local_cdp"
    assert choose("SDK_DEPENDENCY",["local_clip","sdk_diagnostic"])[0]=="sdk_diagnostic"
    assert choose("CAPTURE_FAILURE",["local_clip","local_cdp"],infer=lambda _:{"strategy":"shell","reason":"bad"})==("local_cdp","MODEL_REJECTED_FALLBACK")
    assert choose("CAPTURE_FAILURE",["local_clip","local_cdp"],infer=lambda _:{"strategy":"local_clip","reason":"retry"})==("local_clip","MODEL_SELECTED")
    print("PASS: structured diagnosis, registered action selection, invalid proposal rejection")
if __name__=="__main__":self_test()
