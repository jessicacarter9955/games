"""Crusher build 13: reviewed tutorial dismissal and guarded ore interactions."""
import math,re
from PIL import Image,ImageChops,ImageStat
from replica_v3_vision import ocr
from validate_replica_gate import sha256

# Reviewer inspected this exact native capture; it contains the third tutorial
# dialog ("Click on the ore to split it faster") and its OK control.
REFERENCE="historical-replay-1796042980728414300/crusher-click-5.png"
REFERENCE_SHA="608a9ef7570b3e819b2c3814db3907690e60dd2f305c1dcae72d95fb85d85b79"
POPUP=(.335,.081,.615,.253)
BUTTON=(.453,.191,.504,.253)
OK=(.478,.222)
STATIC=((.29,.34,.405,.41),(.28,.58,.405,.64),(.27,.80,.405,.87))

def patch(im,rect):
    return im.crop(tuple(round(v*(im.width if i%2==0 else im.height)) for i,v in enumerate(rect))).convert("RGB")
def delta(a,b,rect):
    a=patch(a,rect).resize((120,80));b=patch(b,rect).resize((120,80))
    return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
def control_match(im,ref):
    return abs(im.width/im.height-ref.width/ref.height)<.005 and all(delta(im,ref,r)<12 for r in STATIC)
def popup_match(im,ref):
    if not control_match(im,ref):return False
    return delta(im,ref,POPUP)<10 and delta(im,ref,BUTTON)<13
def ore_target(im):
    import cv2,numpy as np
    # Stay entirely within the visually inspected moving ore field, away from
    # settings, tutorial, upgrades, boost, balance and other controls.
    rect=(.635,.095,.965,.437)
    crop=patch(im,rect);hsv=cv2.cvtColor(np.array(crop),cv2.COLOR_RGB2HSV)
    mask=cv2.inRange(hsv,np.array([4,38,38],np.uint8),np.array([36,220,235],np.uint8))
    mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    n,labels,stats,centers=cv2.connectedComponentsWithStats(mask)
    candidates=[]
    for i in range(1,n):
        x,y,w,h,area=map(int,stats[i])
        if area<crop.width*crop.height*.002 or area>crop.width*crop.height*.24 or min(w,h)<20 or max(w,h)/min(w,h)>3.5:continue
        if x==0 or y==0 or x+w>=crop.width or y+h>=crop.height:continue
        part=(labels==i).astype("uint8")
        distance=cv2.distanceTransform(part,cv2.DIST_L2,5)
        _,radius,_,center=cv2.minMaxLoc(distance)
        if radius<8:continue
        candidates.append((radius,center,area))
    if not candidates:return None
    radius,(x,y),area=max(candidates)
    return {"at":[rect[0]+x/im.width,rect[1]+y/im.height],"radius_px":radius,"area_px":area}
def money(im):
    crop=patch(im,(.68,.78,.82,.91))
    # Preserve only exact currency tokens from the game balance region.
    hits=[]
    for mode in (7,11):
        data=ocr(crop.copy(),mode)
        for t in data["tokens"]:
            s=t["text"].replace(",","").strip()
            if t["confidence"]>=85 and re.fullmatch(r"\$[0-9]{1,8}",s):hits.append(int(s[1:]))
    return hits[0] if hits and len(set(hits))==1 else None
def run(read,capture,click,wait,target,trace):
    p=target/REFERENCE
    if not p.is_file() or sha256(p)!=REFERENCE_SHA:raise RuntimeError("Reviewed Crusher reference missing or modified")
    with Image.open(p) as original:ref=original.convert("RGB")
    current=read()
    rec={"reference_sha256":REFERENCE_SHA,"tutorial_popup_matched":popup_match(current,ref),"ore_actions":[]}
    trace["crusher_progression"]=rec
    if not rec["tutorial_popup_matched"]:raise RuntimeError("Third tutorial dialog not verified")
    capture("third-tutorial-before-ok")
    click(*OK,"Dismiss reviewed third tutorial")
    wait(1200)
    capture("third-tutorial-after-ok")
    current=read()
    rec["tutorial_dismissed"]=not popup_match(current,ref) and control_match(current,ref)
    if not rec["tutorial_dismissed"]:raise RuntimeError("Third tutorial dismissal not verified")
    rec["balance_before"]=money(current)
    for i in range(12):
        current=read()
        if popup_match(current,ref) or not control_match(current,ref):
            rec["stop"]="UI_CHANGED";break
        candidate=ore_target(current)
        if not candidate:
            rec["stop"]="ORE_NOT_RECOGNIZED";break
        click(*candidate["at"],"Ore interaction candidate")
        wait(350)
        if i in (0,3,7,11):capture("ore-progression-"+str(i+1))
        rec["ore_actions"].append(candidate)
    current=read()
    capture("progression-final")
    rec["balance_after"]=money(current)
    rec["balance_increase_observed"]=rec["balance_before"] is not None and rec["balance_after"] is not None and rec["balance_after"]>rec["balance_before"]
    rec["status"]="PROGRESSION_EVIDENCE" if rec["balance_increase_observed"] else "INTERACTIONS_REVIEW_REQUIRED"
    # Upgrades, ad-based boosts and resets are not inferred from a price token.
    # No purchase without a separately reviewed control and confirmed balance.
    return rec
def self_test():
    from PIL import ImageDraw
    im=Image.new("RGB",(2523,1419),"#202025");d=ImageDraw.Draw(im)
    d.rectangle((845,115,1550,358),fill="#777777")
    d.rectangle((1143,270,1272,358),fill="#33aa33")
    assert popup_match(im,im)
    other=im.copy();ImageDraw.Draw(other).rectangle((845,115,1550,358),fill="#000000")
    assert not popup_match(other,im)
    d=ImageDraw.Draw(other);d.ellipse((1850,260,1970,390),fill="#977553")
    candidate=ore_target(other)
    assert candidate and .72<candidate["at"][0]<.80 and .18<candidate["at"][1]<.29
    assert ore_target(Image.new("RGB",im.size,"black")) is None
    print("PASS: reviewed modal guard, ore region and empty field rejection")
if __name__=="__main__":self_test()
