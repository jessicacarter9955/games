"""Bounded input-response experiment; only aggregate metrics leave isolation."""
import asyncio,collections,hashlib,json,mimetypes,os,pathlib,re,sys,zipfile
from urllib.parse import urlsplit,unquote,quote
from playwright.async_api import async_playwright
from PIL import Image,ImageChops,ImageStat
from io import BytesIO
from statistics import median
ROOT=pathlib.Path("/archives")
OUTPUT=pathlib.Path("/results")
MIME={".js":"application/javascript",".mjs":"application/javascript",".wasm":"application/wasm",".json":"application/json",".html":"text/html",".css":"text/css"}
def permitted(host,entryhost):
    return host==entryhost or host.endswith(".game-files.crazygames.com")
async def smoke(browser,row):
    path=ROOT/row["path"]; entry=row["entry"]
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:raise ValueError("ARCHIVE_HASH_MISMATCH")
    stats=collections.Counter();errors=[];context=None
    with zipfile.ZipFile(path) as z:
        names={i.filename:i for i in z.infolist()}
        if entry not in names:raise ValueError("ENTRY_MISSING")
        context=await browser.new_context(service_workers="block",viewport={"width":960,"height":540},accept_downloads=False)
        async def route(r):
            req=r.request; u=urlsplit(req.url);key=u.netloc+unquote(u.path)
            if req.method!="GET" or u.scheme not in ("https","http") or not permitted(u.netloc,entry.split("/",1)[0]):
                stats["blocked"]+=1;await r.abort();return
            info=names.get(key)
            if not info or info.file_size>64*1024**2:
                stats["missing"]+=1;await r.abort();return
            try:
                content=z.read(info)
                suffix=pathlib.PurePosixPath(key).suffix.lower()
                await r.fulfill(status=200,body=content,content_type=MIME.get(suffix,mimetypes.guess_type(key)[0] or "application/octet-stream"))
                stats["served"]+=1
                if req.resource_type=="script":stats["scripts"]+=1
            except Exception:
                stats["serve_error"]+=1
                try:await r.abort()
                except Exception:pass
        await context.route("**/*",route)
        page=await context.new_page()
        page.on("pageerror",lambda e: errors.append(type(e).__name__))
        page.on("download",lambda d: asyncio.create_task(d.cancel()))
        nav=False;dom={};probes=[];idle=[];interaction_error=False
        try:
            response=await page.goto("https://"+quote(entry,safe="/:%"),wait_until="domcontentloaded",timeout=12000)
            nav=bool(response and response.ok)
            await page.wait_for_timeout(5000)
            dom=await page.evaluate("""() => ({canvas:document.querySelectorAll('canvas').length,visibleCanvas:[...document.querySelectorAll('canvas')].filter(c=>c.width>1&&c.height>1&&c.getBoundingClientRect().width>1&&c.getBoundingClientRect().height>1).length,svg:document.querySelectorAll('svg').length,body:!!document.body,frames:document.querySelectorAll('iframe').length})""")
            async def frame():
                raw=await page.screenshot(timeout=4000,animations="allow")
                return Image.open(BytesIO(raw)).convert("RGB").resize((240,135))
            def delta(a,b):
                return round(sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3,5)
            if nav and dom.get("visibleCanvas",0)>0:
                try:
                    prev=await frame()
                    for _ in range(3):
                        await page.wait_for_timeout(600);cur=await frame();idle.append(delta(prev,cur));prev=cur
                    # Only normal visible, local UI controls; no SDK, backend, or origin spoofing.
                    controls=page.get_by_role("button",name=re.compile(r"^(play|start|new game|play now)$",re.I))
                    if await controls.count()==1 and await controls.is_visible():
                        await controls.click(timeout=2000);kind="VISIBLE_START_BUTTON"
                    else:
                        canvas=page.locator("canvas:visible").first
                        rect=await canvas.bounding_box(timeout=2000)
                        if not rect or rect["width"]<16 or rect["height"]<16:raise ValueError("NO_VISIBLE_CANVAS")
                        await page.mouse.click(rect["x"]+rect["width"]*.5,rect["y"]+rect["height"]*.65);kind="CANVAS_CENTER_PROBE"
                    await page.wait_for_timeout(600);cur=await frame();probes.append({"kind":kind,"delta":delta(prev,cur)})
                    prev=cur
                    await page.keyboard.press("ArrowRight")
                    await page.wait_for_timeout(600);cur=await frame();probes.append({"kind":"KEYBOARD_PROBE","delta":delta(prev,cur)})
                except Exception:interaction_error=True
        except Exception as e:errors.append(type(e).__name__)
        finally:await context.close()
    status="BOOTSTRAP_SURFACE_OBSERVED" if nav and dom.get("visibleCanvas",0)>0 and stats["scripts"]>0 and not errors else "HTML_LOADED_INCOMPLETE" if nav else "BOOTSTRAP_BLOCKED"
    threshold=max(idle+[0.5])*1.5
    response=len(probes)==2 and all(x["delta"]>threshold for x in probes)
    return {"status":"INPUT_RESPONSE_CANDIDATE" if response and not errors else "NO_CONFIRMED_INPUT_RESPONSE","idle_deltas":idle,"input_probes":probes,"page_errors":len(errors),"missing":stats["missing"],"interaction_error":interaction_error,"gameplay_certified":False}
async def main():
    receipt=json.loads((OUTPUT/"input.json").read_text())
    assert receipt["scope"]=="OFFLINE_BOOTSTRAP_SMOKE_ONLY" and str(receipt["run_id"])=="49951975011"
    targets={"cards/hearts-classic.zip","cards/social solitaire.zip","io games/cubes2048.zip","io games/holey.zip"}
    rows=[r for r in receipt["archives"] if r["path"] in targets and r["status"]=="BOOTSTRAP_SURFACE_OBSERVED"]
    assert len(rows)==4
    semaphore=asyncio.Semaphore(3)
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(headless=True,args=["--disable-background-networking","--disable-sync","--disable-dev-shm-usage","--no-proxy-server"])
        async def bounded(row):
            async with semaphore:
                try:return await asyncio.wait_for(smoke(browser,row),40)
                except Exception:return {"status":"PROBE_FAILED","idle_deltas":[],"input_probes":[],"page_errors":0,"missing":0,"interaction_error":True,"gameplay_certified":False}
        try:results=await asyncio.gather(*(bounded(r) for r in rows))
        finally:await browser.close()
    counts=dict(collections.Counter(r["status"] for r in results))
    out={"scope":"INPUT_RESPONSE_PROBE_ONLY","source_run":"49951975011","predecessor":"49956709858","run_id":os.environ["CVP_RUN_ID"],"counts":counts,"tested":len(results),"gameplay_verified":0,"certified":0,"probes":results}
    (OUTPUT/"report.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("CVP_INTERACTION_RECEIPT",json.dumps({k:v for k,v in out.items() if k!="archives"}),flush=True)
if __name__=="__main__":asyncio.run(main())
