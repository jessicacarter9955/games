"""Word Wipe: bounded, reviewed title-menu transition using a prior capture."""
from pathlib import Path
from PIL import Image,ImageStat,ImageChops
from replica_v3_vision import load,match
from validate_replica_gate import sha256
from replica_frame_discovery import exact_local_frame

def crop(im,rect):
    w,h=im.size
    return im.crop(tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(rect)))

def find_play(im,ref):
    if im.size!=ref.size:
        if max(abs(a-b) for a,b in zip(im.size,ref.size))>2:return None
        # Resize only the comparison reference; preserve every actual capture.
        ref=ref.resize(im.size,Image.Resampling.LANCZOS)
    # Reviewed title screen screenshot, normalized title and green Play rectangle.
    # Title is independently checked so a similar green control elsewhere is insufficient.
    title=(.20,.36,.80,.60)
    a,b=(crop(x,title).resize((180,65)) for x in (im,ref))
    if sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3>12:return None
    if ImageStat.Stat(b.convert("L")).stddev[0]<15:return None
    t=crop(ref,(.423,.784,.578,.885))
    hit=match(im,t,.95)
    if not hit:return None
    x,y,w,h=hit["box"]
    cx,cy=(x+w/2)/im.width,(y+h/2)/im.height
    if abs(cx-.50)>.035 or not .77<cy<.89:return None
    # Require visibly green center area in the matched control.
    rgb=ImageStat.Stat(crop(im,(cx-.035,cy-.018,cx+.035,cy+.018))).mean
    if rgb[1]<rgb[0]+25 or rgb[1]<rgb[2]+25:return None
    return {"point":[cx,cy],"match":hit,"title_delta":sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3}

def run(page,frame,canvas,entry,base,folder,capture,trace):
    import io
    from replica_canvas_capture import grab
    # Exact prior reviewed screenshot and corresponding recorded hash.
    root=folder.parent.parent
    prior=root/"v2-1796036296817082600/sdk-diagnostic"
    f=prior/"02-local-after-probe.png"
    import json
    old=json.loads((prior/"trace.json").read_text(encoding="utf-8"))
    row=next(x for x in old["captures"] if x["file"]==f.name)
    if sha256(f)!=row["sha256"]:raise ValueError("Reviewed reference hash changed")
    ref=load(f)
    for _ in range(8):
        if not exact_local_frame(frame.url,entry,base):raise RuntimeError("Unexpected game frame")
        im=Image.open(io.BytesIO(grab(page,frame,canvas,entry,base))).convert("RGB")
        hit=find_play(im,ref)
        if hit:break
        page.wait_for_timeout(1000)
    else:
        trace["wordwipe_menu"]={"status":"MENU_GUARD_NOT_MATCHED"}
        return
    box=canvas.bounding_box(timeout=2000)
    if not box or not exact_local_frame(frame.url,entry,base):raise RuntimeError("Canvas changed")
    px,py=hit["point"]
    capture("03-reviewed-title-menu")
    page.mouse.click(box["x"]+px*box["width"],box["y"]+py*box["height"])
    trace["inputs"].append({"action":"click","label":"Play","guard":hit,
                           "reference_sha256":row["sha256"]})
    for i,delay in enumerate((1000,3000,6000)):
        page.wait_for_timeout(delay)
        capture("04-after-play-"+str(i+1))
    trace["wordwipe_menu"]={"status":"TRANSITION_CAPTURED_REVIEW_REQUIRED"}

def self_test():
    im=Image.new("RGB",(320,180),"blue")
    assert find_play(im,im) is None
    assert find_play(im,Image.new("RGB",(640,360))) is None
    print("PASS: blank title and geometry mismatch rejected")
if __name__=="__main__":self_test()
