"""Capture moving canvas without waiting for element stability, preserving viewport pixels."""
import math
from replica_frame_discovery import exact_local_frame

def grab(page,frame,canvas,entry,base,path=None):
    if not exact_local_frame(frame.url,entry,base):raise RuntimeError("Unexpected frame")
    box=canvas.bounding_box(timeout=4000)
    if not box:raise RuntimeError("Missing canvas")
    viewport=page.viewport_size
    x,y,w,h=(box[k] for k in ("x","y","width","height"))
    if not all(math.isfinite(v) for v in (x,y,w,h)) or min(w,h)<100 or min(x,y)<0 or x+w>viewport["width"]+.1 or y+h>viewport["height"]+.1:
        raise RuntimeError("Canvas not fully visible")
    # Page screenshot clip does not wait for element stability. Do not freeze animations.
    clip={"x":x,"y":y,"width":w,"height":h}
    kw={"clip":clip,"timeout":20000,"animations":"allow","scale":"device"}
    if path is not None:kw["path"]=str(path)
    data=page.screenshot(**kw)
    if not exact_local_frame(frame.url,entry,base):raise RuntimeError("Frame changed during capture")
    return data
