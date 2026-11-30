"""Private V3 image analysis and guarded template recognition."""
from __future__ import annotations
import hashlib
import re
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat

def cv():
    import cv2
    import numpy as np
    cv2.setNumThreads(1)
    return cv2,np

def load(path):
    with Image.open(path) as im:
        if im.width*im.height>25_000_000:raise ValueError("Image budget")
        return im.convert("RGB")

def digest(path):
    from validate_replica_gate import sha256
    return sha256(path)

def fingerprint(im):
    pix=list(im.convert("L").resize((9,8)).getdata())
    return sum((pix[y*9+x]>pix[y*9+x+1])<<(y*8+x) for y in range(8) for x in range(8))

def hamming(a,b):return bin(a^b).count("1")

def match(im,template,threshold=.94):
    cv2,np=cv()
    # Fixed template scale; reject flat patches and oversize templates.
    a=np.asarray(im.convert("L"));t=np.asarray(template.convert("L"))
    if min(t.shape)<12 or t.shape[0]>a.shape[0] or t.shape[1]>a.shape[1] or t.std()<10:
        return None
    m=cv2.matchTemplate(a,t,cv2.TM_CCOEFF_NORMED)
    _,score,_,(x,y)=cv2.minMaxLoc(m)
    # Require separation from competing non-overlapping locations.
    m[max(0,y-t.shape[0]//2):y+t.shape[0]//2+1,
      max(0,x-t.shape[1]//2):x+t.shape[1]//2+1]=-1
    _,second,_,_=cv2.minMaxLoc(m)
    if score<threshold or score-second<.04:return None
    return {"box":[x,y,t.shape[1],t.shape[0]],"score":float(score),"margin":float(score-second)}

def boxes(im):
    cv2,np=cv()
    w,h=im.size;scale=min(1,1200/max(w,h))
    small=im.resize((max(1,int(w*scale)),max(1,int(h*scale))))
    gray=cv2.cvtColor(np.asarray(small),cv2.COLOR_RGB2GRAY)
    edge=cv2.Canny(gray,65,150)
    contours,_=cv2.findContours(edge,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    rows=[]
    for c in contours:
        x,y,bw,bh=cv2.boundingRect(c)
        if bw<15 or bh<15 or bw*bh<350 or bw*bh>.5*gray.size:continue
        rect=[round(k/scale) for k in (x,y,bw,bh)]
        if any(sum(abs(a-b) for a,b in zip(rect,r))<18 for r in rows):continue
        rows.append(rect)
        if len(rows)>=120:break
    return sorted(rows,key=lambda r:(r[1],r[0]))

def ocr(im, psm=11):
    import os
    exe=os.environ.get("REPLICA_TESSERACT") or shutil.which("tesseract")
    if not exe:return {"status":"OCR_NOT_INSTALLED","tokens":[]}
    import io
    original=im.size
    buf=io.BytesIO();im.thumbnail((2000,2000));im.save(buf,format="PNG")
    sx,sy=original[0]/im.width,original[1]/im.height
    try:
        p=subprocess.run([exe,"stdin","stdout","-l","eng","--psm",str(psm),"-c","tessedit_create_tsv=1","-c","tessedit_create_txt=0"],input=buf.getvalue(),
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=12)
        if p.returncode:return {"status":"OCR_FAILED","tokens":[]}
        lines=p.stdout.decode("utf-8",errors="replace").splitlines()
        if not lines or not lines[0].startswith("level\tpage_num\t"):
            return {"status":"OCR_INVALID_TSV","tokens":[]}
        tokens=[]
        for line in lines[1:]:
            v=line.split("\t",11)
            if len(v)!=12:continue
            try:
                if float(v[10])>=70 and v[11].strip():
                    tokens.append({"text":v[11][:80],"confidence":float(v[10]),
                                   "box":[round(int(v[6])*sx),round(int(v[7])*sy),
                                          round(int(v[8])*sx),round(int(v[9])*sy)]})
            except ValueError:pass
        return {"status":"CANDIDATES_ONLY" if tokens else "OCR_NO_CONFIDENT_TEXT","tokens":tokens[:150]}
    except (OSError,subprocess.TimeoutExpired):return {"status":"OCR_FAILED","tokens":[]}

def ocr_enhanced(im):
    from PIL import ImageOps
    base=ocr(im.copy())
    if base["status"] not in ("CANDIDATES_ONLY","OCR_NO_CONFIDENT_TEXT"):
        return base
    if len(base["tokens"])>=15:return base
    gray=ImageOps.autocontrast(im.convert("L"))
    extra=ocr(gray,6)
    combined=list(base["tokens"])
    for t in extra["tokens"]:
        x,y,w,h=t["box"]
        if not any(t["text"].casefold()==a["text"].casefold() and
                   abs(x-a["box"][0])<max(8,w*.3) and
                   abs(y-a["box"][1])<max(8,h*.3) for a in combined):
            combined.append({**t,"pass":"contrast_psm6"})
    return {"status":"CANDIDATES_ONLY" if combined else base["status"],
            "tokens":combined[:150]}

def analyze(path,out,enable_ocr=False):
    im=load(path);regions=boxes(im)
    annotated=im.copy();d=ImageDraw.Draw(annotated)
    for i,(x,y,w,h) in enumerate(regions):
        d.rectangle((x,y,x+w,y+h),outline=(0,255,180),width=max(2,im.width//800))
        d.text((x,y),str(i+1),fill=(255,255,0),stroke_width=1,stroke_fill=(0,0,0))
    annotated.save(out)
    return {"sha256":digest(path),"size":list(im.size),"dhash":f"{fingerprint(im):016x}",
            "variance":ImageStat.Stat(im.convert("L")).var[0],"regions":regions,
            "annotation_sha256":digest(out),"ocr":ocr_enhanced(im) if enable_ocr else {"status":"DISABLED","tokens":[]},
            "status":"CANDIDATES_ONLY"}

def self_test():
    import tempfile,random
    random.seed(1)
    a=Image.new("RGB",(320,240),"#222222")
    t=Image.new("RGB",(32,24))
    t.putdata([(random.randrange(256),random.randrange(256),random.randrange(256)) for _ in range(32*24)])
    a.paste(t,(100,70))
    assert match(a,t)["box"]==[100,70,32,24]
    assert match(a,Image.new("RGB",(20,20))) is None
    a.paste(t,(200,120))
    assert match(a,t) is None
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"a.png";q=Path(d)/"b.png";a.save(p)
        assert analyze(p,q)["size"]==[320,240]
        assert load(q).size==a.size
    print("PASS: unique template guard and native-size annotation fixtures")
if __name__=="__main__":self_test()
