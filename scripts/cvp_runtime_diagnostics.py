"""Targeted offline runtime diagnostics; aggregate output only, no repair or certification."""
import asyncio,collections,hashlib,json,mimetypes,os,pathlib,re,sys,zipfile
from urllib.parse import urlsplit,unquote,quote
from playwright.async_api import async_playwright
ROOT=pathlib.Path("/archives")
OUTPUT=pathlib.Path("/results")
MIME={".js":"application/javascript",".mjs":"application/javascript",".wasm":"application/wasm",".json":"application/json",".html":"text/html",".css":"text/css"}
def permitted(host,entryhost):
    return host==entryhost or host.endswith(".game-files.crazygames.com")
async def smoke(browser,row):
    path=ROOT/row["path"]; entry=row["entry"]
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:raise ValueError("ARCHIVE_HASH_MISMATCH")
    stats=collections.Counter();errors=[];context=None
    missing_classes=collections.Counter();error_classes=collections.Counter()
    with zipfile.ZipFile(path) as z:
        names={i.filename:i for i in z.infolist()}
        if entry not in names:raise ValueError("ENTRY_MISSING")
        folded=collections.defaultdict(list); basenames=collections.defaultdict(list)
        for name in names:
            if name.startswith(entry.split("/",1)[0]+"/"):
                folded[name.casefold()].append(name)
                basenames[pathlib.PurePosixPath(name).name].append(name)
        context=await browser.new_context(service_workers="block",viewport={"width":960,"height":540},accept_downloads=False)
        async def route(r):
            req=r.request; u=urlsplit(req.url);key=u.netloc+unquote(u.path)
            if req.method!="GET" or u.scheme not in ("https","http") or not permitted(u.netloc,entry.split("/",1)[0]):
                stats["blocked"]+=1;await r.abort();return
            info=names.get(key)
            if not info or info.file_size>64*1024**2:
                stats["missing"]+=1
                if info:kind="SIZE_LIMIT"
                elif len(folded.get(key.casefold(),[]))==1:kind="UNIQUE_CASE_MISMATCH"
                elif len(basenames.get(pathlib.PurePosixPath(key).name,[]))==1:kind="UNIQUE_BASENAME_CANDIDATE"
                elif len(basenames.get(pathlib.PurePosixPath(key).name,[]))>1:kind="AMBIGUOUS_BASENAME"
                else:kind="NOT_FOUND_IN_HOST_ARCHIVE"
                missing_classes[kind]+=1
                await r.abort();return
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
        def record_error(e):
            errors.append(type(e).__name__)
            msg=str(e).lower()
            labels=(("WEBGL_OR_GPU",("webgl","graphics context","gpu")),("WASM_OR_ENGINE",("wasm","webassembly","unity","abort(")),("NETWORK_OR_FETCH",("fetch","networkerror","failed to load","load failed")),("UNDEFINED_OR_NULL",("undefined","null","not defined")),("TYPE_OR_SYNTAX",("typeerror","syntaxerror","unexpected token")),("CSP_OR_ORIGIN",("securityerror","origin","content security policy")))
            error_classes[next((k for k,terms in labels if any(x in msg for x in terms)),"OTHER_RUNTIME")]+=1
        page.on("pageerror",record_error)
        page.on("download",lambda d: asyncio.create_task(d.cancel()))
        nav=False;dom={}
        try:
            response=await page.goto("https://"+quote(entry,safe="/:%"),wait_until="domcontentloaded",timeout=12000)
            nav=bool(response and response.ok)
            await page.wait_for_timeout(8000)
            dom=await page.evaluate("""() => ({canvas:document.querySelectorAll('canvas').length,visibleCanvas:[...document.querySelectorAll('canvas')].filter(c=>c.width>1&&c.height>1&&c.getBoundingClientRect().width>1&&c.getBoundingClientRect().height>1).length,svg:document.querySelectorAll('svg').length,body:!!document.body,frames:document.querySelectorAll('iframe').length})""")
        except Exception as e:errors.append(type(e).__name__)
        finally:await context.close()
    status="BOOTSTRAP_SURFACE_OBSERVED" if nav and dom.get("visibleCanvas",0)>0 and stats["scripts"]>0 and not errors else "HTML_LOADED_INCOMPLETE" if nav else "BOOTSTRAP_BLOCKED"
    return {"status":status,"navigation":nav,"visible_canvas":dom.get("visibleCanvas",0),"requests":dict(stats),"missing_classes":dict(missing_classes),"error_classes":dict(error_classes),"page_errors":len(errors)}
async def main():
    receipt=json.loads((OUTPUT/"input.json").read_text())
    assert receipt["scope"]=="OFFLINE_BOOTSTRAP_SMOKE_ONLY" and str(receipt["run_id"])=="49951975011"
    rows=[r for r in receipt["archives"] if r["status"]=="HTML_LOADED_INCOMPLETE"]
    assert len(rows)==10
    semaphore=asyncio.Semaphore(3)
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(headless=True,args=["--disable-background-networking","--disable-sync","--disable-dev-shm-usage","--no-proxy-server"])
        async def bounded(row):
            async with semaphore:
                try:return await asyncio.wait_for(smoke(browser,row),25)
                except Exception:return {"status":"BOOTSTRAP_BLOCKED","diagnostic_failure":True,"requests":{},"missing_classes":{},"error_classes":{},"page_errors":0}
        try:results=await asyncio.gather(*(bounded(r) for r in rows))
        finally:await browser.close()
    counts=dict(collections.Counter(r["status"] for r in results))
    def aggregate(key):
        total=collections.Counter()
        for r in results:total.update(r.get(key,{}))
        return dict(total)
    out={"scope":"RUNTIME_DIAGNOSTIC_AGGREGATE_ONLY","source_run":"49951975011","predecessor":"49953779813","run_id":os.environ["CVP_RUN_ID"],"counts":counts,"tested":len(results),"gameplay_verified":0,"certified":0,"request_classes":aggregate("requests"),"missing_classes":aggregate("missing_classes"),"error_classes":aggregate("error_classes"),"diagnostic_failures":sum(bool(r.get("diagnostic_failure")) for r in results),"page_errors":sum(r["page_errors"] for r in results)}
    (OUTPUT/"report.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("CVP_RUNTIME_DIAGNOSTICS_RECEIPT",json.dumps({k:v for k,v in out.items() if k!="archives"}),flush=True)
if __name__=="__main__":asyncio.run(main())
