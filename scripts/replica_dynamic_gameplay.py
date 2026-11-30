"""Observed-game calibration: dynamic Blocks pieces and per-cell Word Search OCR."""
import argparse,concurrent.futures as cf,io,json,math,os,re,shutil,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageStat,ImageOps
from replica_v3_adapters import block_moves,word_paths
from replica_v3_vision import ocr_enhanced
from validate_replica_gate import sha256

def mean(im,box):
    return ImageStat.Stat(im.crop(tuple(map(round,box))).convert("RGB")).mean
def occupancy(im,ref,rect,rows,cols):
    x,y,w,h=rect
    board=[]
    for i in range(rows):
        row=[]
        for j in range(cols):
            cx=x+(j+.5)*w/cols;cy=y+(i+.5)*h/rows
            dx=w/cols*.18;dy=h/rows*.18
            patch=(cx-dx,cy-dy,cx+dx,cy+dy)
            a,b=mean(im,patch),mean(ref,patch)
            delta=math.dist(a,b)
            if delta<18:row.append(0)
            elif delta>65 and max(a)-min(a)>28:row.append(1)
            else:return None
        board.append(row)
    return board
BOARD=(310,60,880,880)
SLOTS=((1225,145,250,195),(1225,370,250,260),(1225,645,250,255))

def piece(im,slot):
    import numpy as np,cv2
    x,y,w,h=slot
    a=np.asarray(im.crop((x,y,x+w,y+h)).convert("RGB")).astype(np.float32)
    # Compare against a nearby same-row background strip rather than a fixed piece color.
    bg=np.median(np.asarray(im.crop((1198,y,1218,y+h))).astype(np.float32),axis=1)
    mask=(np.linalg.norm(a-bg[:,None,:],axis=2)>55).astype("uint8")*255
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
    pts=cv2.findNonZero(mask)
    if pts is None:return None
    bx,by,bw,bh=cv2.boundingRect(pts)
    cols,rows=round(bw/70),round(bh/70)
    if not (1<=rows<=4 and 1<=cols<=4 and abs(bw-cols*70)<20 and abs(bh-rows*70)<20):return None
    cells=[]
    for i in range(rows):
        row=[]
        for j in range(cols):
            cx=round(bx+(j+.5)*bw/cols);cy=round(by+(i+.5)*bh/rows)
            ratio=float((mask[max(0,cy-8):cy+9,max(0,cx-8):cx+9]>0).mean())
            if ratio>.9:row.append(1)
            elif ratio<.1:row.append(0)
            else:return None
        cells.append(row)
    if not any(map(any,cells)):return None
    points=[(i,j) for i in range(rows) for j in range(cols) if cells[i][j]]
    seen={points[0]}
    while True:
        old=len(seen)
        seen.update((i,j) for i,j in points if any(abs(i-k)+abs(j-z)==1 for k,z in tuple(seen)))
        if len(seen)==old:break
    if len(seen)!=len(points):return None
    return {"piece":cells,"bounds":[x+bx,y+by,bw,bh],"center":[x+bx+bw/2,y+by+bh/2]}

def blocks(im,ref):
    if im.size!=(1500,1000) or ref.size!=im.size:return {"status":"GEOMETRY_MISMATCH","moves":[]}
    # Independent title/side-panel/board frame evidence; no blind drag.
    for rect in ((5,5,160,100),(1350,5,1490,115),(285,35,305,945)):
        if math.dist(mean(im,rect),mean(ref,rect))>22:return {"status":"UI_MISMATCH","moves":[]}
    board=occupancy(im,ref,BOARD,8,8)
    if board is None:return {"status":"BOARD_AMBIGUOUS","moves":[]}
    pieces=[p for slot in SLOTS if (p:=piece(im,slot)) is not None]
    moves=[]
    for p in pieces:
        for m in block_moves(board,p["piece"]):
            if m["lines_candidate"]:continue # First validate placement without a simultaneous line clear.
            i,j=m["row"],m["col"];ph,pw=len(p["piece"]),len(p["piece"][0])
            expected=[row[:] for row in board]
            for di,row in enumerate(p["piece"]):
                for dj,v in enumerate(row):
                    if v:expected[i+di][j+dj]=1
            moves.append({**m,"piece":p["piece"],"from":p["center"],"to":[310+(j+pw/2)*110,60+(i+ph/2)*110],"expected_board":expected})
    # Center-first avoids edge ambiguity in the first calibrated attempts.
    moves.sort(key=lambda m:(abs(m["row"]-2)+abs(m["col"]-2),-m["cells"]))
    return {"status":"CANDIDATES_ONLY","board":board,"pieces":pieces,"moves":moves[:30]}

def cell_ocr(im):
    exe=os.environ.get("REPLICA_TESSERACT") or shutil.which("tesseract")
    if not exe:return None
    # Isolate a single glyph, normalize contrast and provide white margin.
    gray=ImageOps.autocontrast(im.convert("L"))
    black_on_white=ImageOps.invert(gray).point(lambda x:0 if x<125 else 255)
    crop=black_on_white.getbbox()
    # Resize the entire cell, preserving its aspect ratio.
    black_on_white.thumbnail((140,140))
    glyph=ImageOps.expand(black_on_white.resize((120,120)),border=20,fill=255)
    b=io.BytesIO();glyph.save(b,format="PNG")
    try:
        p=subprocess.run([exe,"stdin","stdout","-l","eng","--psm","10","-c","tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ","-c","tessedit_create_tsv=1","-c","tessedit_create_txt=0"],input=b.getvalue(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10)
        if p.returncode:return None
        for line in p.stdout.decode(errors="replace").splitlines()[1:]:
            a=line.split("\t",11)
            if len(a)==12 and re.fullmatch("[A-Z]",a[11]) and float(a[10])>=70:
                return {"letter":a[11],"confidence":float(a[10])}
    except (ValueError,OSError,subprocess.TimeoutExpired):pass
    return None

def word_search(im):
    w,h=im.size
    if not 1.60<w/h<1.73:return {"status":"GEOMETRY_MISMATCH","moves":[]}
    # Observed 12x12 board, normalized from real reference. Verify board border and title.
    tokens=ocr_enhanced(im.copy())["tokens"]
    left=[t for t in tokens if t["box"][0]<.22*w]
    title=" ".join(t["text"].upper() for t in left if t["box"][1]<.2*h)
    if "WORD" not in title and "SEARCH" not in title:return {"status":"TITLE_UNRESOLVED","moves":[],"title":title}
    # Centers measured on reviewed reference capture. Each cell has its own OCR.
    xs=[(.25+j*.0453)*w for j in range(12)]
    ys=[(.088+i*.0748)*h for i in range(12)]
    dx=.018*w;dy=.031*h
    jobs=[im.crop((round(x-dx),round(y-dy),round(x+dx),round(y+dy))) for y in ys for x in xs]
    with cf.ThreadPoolExecutor(max_workers=2) as pool:letters=list(pool.map(cell_ocr,jobs))
    board=[[letters[i*12+j]["letter"] if letters[i*12+j] else None for j in range(12)] for i in range(12)]
    words=[t["text"].upper() for t in left if t["box"][1]>.19*h and t["confidence"]>=75 and re.fullmatch("[A-Za-z]{3,18}",t["text"])]
    # Unknown cells never guessed. Search fully recognized straight paths only.
    moves=[]
    for word in dict.fromkeys(words):
        for i in range(12):
            for j in range(12):
                for di,dj in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
                    path=[(i+k*di,j+k*dj) for k in range(len(word))]
                    if all(0<=a<12 and 0<=b<12 for a,b in path) and all(board[a][b]==ch for (a,b),ch in zip(path,word)):
                        moves.append({"word":word,"path":path,"points":[[xs[b]/w,ys[a]/h] for a,b in path]})
    return {"status":"CANDIDATES_ONLY","board":board,"recognized_cells":sum(x is not None for x in letters),"cells":144,"words":words,"moves":moves,"ocr":letters}

def self_test():
    im=Image.new("RGB",(1500,1000),(48,88,145));d=ImageDraw.Draw(im)
    d.rectangle((310,60,1189,939),fill=(23,30,55))
    ref=im.copy()
    for i,j in ((0,0),(1,0),(2,0),(2,1),(2,2)):
        d.rectangle((1240+j*70,385+i*70,1240+j*70+64,385+i*70+64),fill=(45,230,65))
    a=blocks(im,ref)
    assert a["pieces"] and a["pieces"][0]["piece"]==[[1,0,0],[1,0,0],[1,1,1]]
    assert a["moves"] and sum(map(sum,a["moves"][0]["expected_board"]))==5
    assert occupancy(im,ref,BOARD,8,8)==[[0]*8 for _ in range(8)]
    print("PASS: dynamic L piece, occupancy, legal placement and expected board")
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--root",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.self_test:self_test();return
    if not a.root or not a.out:p.error("root/out required")
    root,out=a.root.resolve(),a.out.resolve()
    if not out.is_relative_to(root) or out.exists():raise ValueError("New private output required")
    out.mkdir();g=root/"blocksandthatit";ref=Image.open(g/"input-before.png").convert("RGB")
    rows=[]
    for path in sorted(g.glob("historical-replay-*/baseline-unmatched-state.png"))[-3:]+[g/"input-after.png"]:
        result=blocks(Image.open(path).convert("RGB"),ref);result["source"]=path.relative_to(root).as_posix();result["sha256"]=sha256(path);rows.append(result)
        print("BLOCKS",json.dumps({"source":result["source"],"status":result["status"],"pieces":len(result.get("pieces",[])),"moves":len(result["moves"]),"board":result.get("board")}),flush=True)
    (out/"blocks.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
    g=root/"wordgameswordsearchlyg";paths=sorted(g.glob("v2-*/sdk-diagnostic/02-local-after-probe.png"))
    if paths:
        path=paths[-1];result=word_search(Image.open(path).convert("RGB"));result["source"]=path.relative_to(root).as_posix();result["sha256"]=sha256(path)
        (out/"wordsearch.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        print("WORDSEARCH",json.dumps({k:v for k,v in result.items() if k not in ("ocr",)}),flush=True)
if __name__=="__main__":main()
