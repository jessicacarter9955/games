"""Offline regression against actual repository archives, not certified gameplay.

No SDK substitution, access-control changes, account actions, external requests
or published images. Distinguishes runtime evidence from game certification.
"""
import argparse,hashlib,json,threading,io,contextlib
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from replica_autofix import classify_trace
from replica_code_repair import BASELINE,compile_policy
from replica_sdk_policy import sdk_dependency,trace_paths
ARCHIVES={
    "blocksandthatit":"extracted/blocks-and-that'it/block-tour-kfz.game-files.crazygames.com/block-tour-kfz/32",
    "cardsdominoduel":"extracted/cards/dominoduel/domino-duel-uit.game-files.crazygames.com/domino-duel-uit/239",
}
class Static(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def list_directory(self,path):
        self.send_error(404);return None
    def send_head(self):
        p=Path(self.translate_path(self.path)).resolve()
        if not p.is_relative_to(Path(self.directory).resolve()) or not p.is_file():
            self.send_error(404);return None
        return super().send_head()

def probe(repo,game,policy):
    from PIL import Image,ImageStat
    from playwright.sync_api import sync_playwright
    root=(repo/ARCHIVES[game]).resolve()
    if not root.is_relative_to(repo) or not (root/"index.html").is_file():
        raise ValueError("Exact archive entry missing")
    trace={"game":game,"requests":[],"failed_requests":[],"errors":[]}
    def path(url):
        try:return urlsplit(url).path[:4096]
        except ValueError:return ""
    def record(target,row):
        if len(trace[target])<15000:trace[target].append(row)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Static,directory=str(root)))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base="http://127.0.0.1:"+str(server.server_port)
    shots=[];status=None
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            ctx=browser.new_context(viewport={"width":1500,"height":1000},device_scale_factor=1,service_workers="block")
            ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith((base+"/","data:","blob:")) else route.abort())
            if hasattr(ctx,"route_web_socket"):ctx.route_web_socket("**/*",lambda ws:ws.close())
            page=ctx.new_page()
            page.on("response",lambda r:record("requests",{"url":path(r.url),"status":r.status}))
            page.on("requestfailed",lambda r:record("failed_requests",{"url":path(r.url)}))
            page.on("pageerror",lambda e:record("errors",type(e).__name__))
            try:
                response=page.goto(base+"/index.html",wait_until="domcontentloaded",timeout=30000)
                status=response.status if response else None
                for _ in range(3):
                    page.wait_for_timeout(5000)
                    loc=page.locator("canvas")
                    for i in range(min(loc.count(),8)):
                        canvas=loc.nth(i);box=canvas.bounding_box(timeout=2000)
                        if not box or min(box["width"],box["height"])<100:continue
                        if box["x"]<0 or box["y"]<0 or box["x"]+box["width"]>1500 or box["y"]+box["height"]>1000:continue
                        data=page.screenshot(clip=box,timeout=5000,scale="device",animations="allow")
                        with Image.open(io.BytesIO(data)) as im:
                            if im.format!="PNG":raise ValueError("Unexpected capture")
                            im.load();texture=round(sum(ImageStat.Stat(im.convert("RGB")).stddev)/3,2)
                            shots.append({"size":list(im.size),"sha256":hashlib.sha256(data).hexdigest(),"texture_stddev":texture})
                        break
            except Exception as e:trace["error_type"]=type(e).__name__
            finally:ctx.close();browser.close()
    finally:server.shutdown();server.server_close();thread.join(timeout=3)
    failed,errors=trace_paths(trace)
    # Test the policy on actual captured request/response events, not fake SDKs.
    expected=any("/crazygames-sdk-v" in p or "/sdk_bundle/" in p for p in failed+errors)
    baseline=compile_policy(BASELINE)(failed,errors)
    actual=policy(failed,errors)
    if actual is not expected:raise AssertionError("Real archive policy regression")
    result={"game":game,"scope":"PUBLIC_ARCHIVE_STANDALONE_OFFLINE_DIAGNOSTIC",
      "entry_sha256":hashlib.sha256((root/"index.html").read_bytes()).hexdigest(),"http_status":status,
      "request_events":len(trace["requests"]),"failed_requests":len(failed),
      "http_errors":len(errors),"sdk_error_paths":sorted(set(p for p in failed+errors if "/crazygames-sdk-v" in p or "/sdk_bundle/" in p))[:20],
      "baseline_sdk_diagnosis":baseline,"fixed_sdk_diagnosis":actual,
      "classification":classify_trace(trace,sdk_policy=policy),"error_type":trace.get("error_type"),
      "captures":shots,"page_errors":len(trace["errors"]),
      "real_trace_regression_passed":True,"gameplay_certified":False,"input_count":0}
    print("REAL_ARCHIVE",json.dumps(result),flush=True)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--games",nargs="+",choices=tuple(ARCHIVES),default=list(ARCHIVES))
    p.add_argument("--out",type=Path,required=True);p.add_argument("--policy",type=Path);a=p.parse_args()
    policy=sdk_dependency if not a.policy else compile_policy(a.policy.read_text(encoding="utf-8"))
    rows=[]
    for game in a.games:rows.append(probe(a.repo.resolve(),game,policy))
    a.out.write_text(json.dumps(rows,indent=2),encoding="utf-8")
    if any(r["http_status"]!=200 or r["request_events"]==0 for r in rows):raise SystemExit(2)
if __name__=="__main__":main()
