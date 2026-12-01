"""Game-only screenshot recovery with exact local identity and bounded strategies."""
import math
from replica_frame_discovery import exact_local_frame

def checked_box(page,frame,canvas,entry,base):
    if not exact_local_frame(frame.url,entry,base):raise RuntimeError("Unexpected frame")
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    try:
        box = canvas.bounding_box(timeout=4000)
    except PlaywrightTimeout:
        # Some engines continuously resize or replace their canvas. Read its
        # DOM rectangle directly when the locator's geometry wait times out.
        box = canvas.evaluate("""element => {
            const rect = element.getBoundingClientRect();
            const style = getComputedStyle(element);
            if (!element.isConnected || style.visibility !== "visible" ||
                style.display === "none" || !element.width || !element.height) return null;
            let {x, y, width, height} = rect;
            let current = window;
            while (current !== current.top) {
                const iframe = current.frameElement;
                if (!iframe || !iframe.clientWidth || !iframe.clientHeight) return null;
                if (x < 0 || y < 0 || x + width > current.innerWidth + 1 ||
                    y + height > current.innerHeight + 1) return null;
                const bounds = iframe.getBoundingClientRect();
                const scaleX = bounds.width / iframe.offsetWidth;
                const scaleY = bounds.height / iframe.offsetHeight;
                x = bounds.x + (iframe.clientLeft + x) * scaleX;
                y = bounds.y + (iframe.clientTop + y) * scaleY;
                width *= scaleX;
                height *= scaleY;
                current = current.parent;
            }
            return {x, y, width, height};
        }""", timeout=2500)
        if not exact_local_frame(frame.url, entry, base):
            raise RuntimeError("Frame changed while reading canvas geometry")
    if not box:raise RuntimeError("Missing canvas")
    viewport=page.viewport_size
    x,y,w,h=(box[k] for k in ("x","y","width","height"))
    if not all(math.isfinite(v) for v in (x,y,w,h)) or min(w,h)<100 or min(x,y)<0 or x+w>viewport["width"]+.1 or y+h>viewport["height"]+.1:
        raise RuntimeError("Canvas not fully visible")
    return box

def grab(page,frame,canvas,entry,base,path=None,mode="clip"):
    box=checked_box(page,frame,canvas,entry,base)
    if mode not in ("clip","element","cdp"):raise ValueError("Invalid capture strategy")
    if mode=="element":
        data=canvas.screenshot(timeout=12000,animations="allow")
    elif mode=="clip":
        try:data=page.screenshot(clip=box,timeout=10000,animations="allow",scale="device")
        except Exception:
            mode="cdp"
    if mode=="cdp":
        import base64
        # Device pixels, no screenshots outside the verified game canvas.
        box=checked_box(page,frame,canvas,entry,base)
        cdp=page.context.new_cdp_session(page)
        try:
            response=cdp.send("Page.captureScreenshot",{"format":"png","fromSurface":True,
                "captureBeyondViewport":False,"clip":{**box,"scale":1}})
            data=base64.b64decode(response["data"],validate=True)
        finally:cdp.detach()
    after=checked_box(page,frame,canvas,entry,base)
    if max(abs(box[k]-after[k]) for k in box)>2:
        raise RuntimeError("Canvas geometry changed during capture")
    from PIL import Image
    import io
    with Image.open(io.BytesIO(data)) as im:
        dpr=frame.evaluate("()=>devicePixelRatio")
        if im.format!="PNG" or max(abs(im.width-box["width"]*dpr),abs(im.height-box["height"]*dpr))>3:
            raise RuntimeError("Unexpected capture pixel geometry")
        im.verify()
    if path is not None:path.write_bytes(data)
    return data
