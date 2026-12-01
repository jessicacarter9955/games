"""Convert spatial OCR and calibrated board pixels into bounded solver candidates."""
from __future__ import annotations
import math
import re
from statistics import median
from replica_v3_adapters import word_paths, block_moves

def cluster(values,tol):
    groups=[]
    for v in sorted(values):
        if not groups or v-median(groups[-1])>tol:groups.append([v])
        else:groups[-1].append(v)
    return [median(g) for g in groups]

def word_grid(tokens,size):
    # No interpolated or guessed letters: require a complete regularly spaced lattice.
    cells=[t for t in tokens if re.fullmatch("[A-Za-z]",t.get("text","")) and
           t.get("confidence",0)>=80 and len(t.get("box",[]))==4]
    if not 16<=len(cells)<=400:return None
    centers=[(t["box"][0]+t["box"][2]/2,t["box"][1]+t["box"][3]/2,t) for t in cells]
    tol=max(3,median(t["box"][3] for t in cells)*.40)
    xs=cluster([x for x,y,t in centers],tol);ys=cluster([y for x,y,t in centers],tol)
    if not (4<=len(xs)<=20 and 4<=len(ys)<=20) or len(xs)*len(ys)!=len(cells):return None
    for axis in (xs,ys):
        gaps=[b-a for a,b in zip(axis,axis[1:])]
        med=median(gaps)
        if med<=tol*2 or any(abs(g-med)>.20*med for g in gaps):return None
    board=[[None for _ in xs] for _ in ys]
    for x,y,t in centers:
        i=min(range(len(ys)),key=lambda i:abs(ys[i]-y))
        j=min(range(len(xs)),key=lambda j:abs(xs[j]-x))
        if abs(xs[j]-x)>tol or abs(ys[i]-y)>tol or board[i][j] is not None:return None
        board[i][j]=t["text"].upper()
    if any(v is None for row in board for v in row):return None
    return {"board":board,"x":xs,"y":ys,"size":size}

def word_candidates(tokens,size,bent=False):
    grid=word_grid(tokens,size)
    if not grid:return {"status":"GRID_UNRESOLVED","moves":[]}
    # Visible words outside the grid are only potential target labels, not a dictionary.
    words=[]
    for t in tokens:
        if t.get("confidence",0)<85 or not re.fullmatch("[A-Za-z]{3,20}",t.get("text","")):continue
        if len(t.get("box",[]))!=4:continue
        x,y,w,h=t["box"]
        if grid["x"][0]<=x+w/2<=grid["x"][-1] and grid["y"][0]<=y+h/2<=grid["y"][-1]:continue
        words.append(t["text"].upper())
    moves=[]
    for word in dict.fromkeys(words):
        result=word_paths(grid["board"],word,bent=bent)
        if result["budget_exhausted"]:continue
        for path in result["paths"][:3]:
            moves.append({"word":word,"path":path,
                "points":[[grid["x"][j]/size[0],grid["y"][i]/size[1]] for i,j in path]})
        if len(moves)>=40:break
    return {"status":"CANDIDATES_ONLY","grid":grid,"moves":moves[:40]}

def number_candidates(tokens):
    rows=[]
    for t in tokens:
        if t.get("confidence",0)<85:continue
        if re.fullmatch(r"[0-9][0-9,.]{0,15}",t.get("text","")):
            rows.append(t)
    return rows

def calibrated_grid(im,profile):
    # Reviewed exact viewport geometry and RGB reference palettes; ambiguity fails closed.
    if profile.get("reviewed") is not True or list(im.size)!=profile.get("size"):
        raise ValueError("Calibrated profile required")
    rect=profile["rect"];rows=profile["rows"];cols=profile["cols"]
    if not (type(rows) is int and type(cols) is int and 1<=rows<=30 and 1<=cols<=30):
        raise ValueError("Grid budget")
    x,y,w,h=rect
    if min(x,y)<0 or min(w,h)<=0 or x+w>im.width or y+h>im.height:
        raise ValueError("Grid bounds")
    colors=profile["colors"]
    if set(colors)!={"0","1"} or any(len(c)!=3 for c in colors.values()):raise ValueError("Palette")
    from PIL import ImageStat
    board=[]
    for i in range(rows):
        row=[]
        for j in range(cols):
            cx=x+(j+.5)*w/cols;cy=y+(i+.5)*h/rows
            dx=max(1,w/cols*.12);dy=max(1,h/rows*.12)
            mean=ImageStat.Stat(im.crop((int(cx-dx),int(cy-dy),int(cx+dx+1),int(cy+dy+1))).convert("RGB")).mean
            dist=sorted((math.dist(mean,v),k) for k,v in colors.items())
            if dist[0][0]>30 or dist[1][0]-dist[0][0]<20:return None
            row.append(int(dist[0][1]))
        board.append(row)
    return board

def self_test():
    from PIL import Image,ImageDraw
    tokens=[]
    for i,row in enumerate(["CATS","DOGS","BIRD","FISH"]):
        for j,c in enumerate(row):
            tokens.append({"text":c,"confidence":99,"box":[100+j*30,100+i*30,12,15]})
    tokens.append({"text":"CATS","confidence":99,"box":[20,20,50,15]})
    result=word_candidates(tokens,[400,400])
    assert result["moves"][0]["word"]=="CATS"
    assert word_grid(tokens[1:],[400,400]) is None
    assert len(number_candidates([{"text":"123","confidence":90}]))==1
    im=Image.new("RGB",(80,80),"black")
    ImageDraw.Draw(im).rectangle((40,0,79,39),fill="white")
    profile={"reviewed":True,"size":[80,80],"rect":[0,0,80,80],"rows":2,"cols":2,
             "colors":{"0":[0,0,0],"1":[255,255,255]}}
    assert calibrated_grid(im,profile)==[[0,1],[0,0]]
    assert block_moves(calibrated_grid(im,profile),[[1]])
    print("PASS: complete OCR lattice, word solver, number and calibrated block fixtures")
if __name__=="__main__":self_test()
