"""Verify declared atlas textures and frame bounds; runtime use is separate."""
import argparse
import json
import math
import tempfile
from pathlib import Path
from collections import Counter
from PIL import Image
from validate_replica_gate import sha256
from replica_evidence_tools import atlas_candidates

def verify(root):
    root=root.resolve()
    data=atlas_candidates(root)
    cache={};rows=[]
    for frame in data["frames"]:
        label=frame["atlas"]
        if label not in cache:
            path=(root/label).resolve()
            d=json.loads(path.read_text(encoding="utf-8-sig"))
            meta=d.get("meta")
            image=meta.get("image") if isinstance(meta,dict) else None
            if not isinstance(image,str) or not image or "\\" in image or ":" in image:
                cache[label]={"texture_status":"NO_DECLARED_TEXTURE"}
            else:
                texture=(path.parent/image).resolve()
                if not texture.is_relative_to(root) or not texture.is_file():
                    cache[label]={"texture_status":"TEXTURE_MISSING_OR_EXTERNAL"}
                else:
                    try:
                        with Image.open(texture) as im:
                            size=list(im.size)
                            im.verify()
                        cache[label]={"texture_status":"DECODED","texture":texture.relative_to(root).as_posix(),
                                      "texture_size":size,"texture_sha256":sha256(texture),"atlas_sha256":sha256(path)}
                    except Exception:cache[label]={"texture_status":"TEXTURE_UNREADABLE"}
        row={**frame,**cache[label]}
        if row["texture_status"]=="DECODED":
            x,y,w,h=(frame["rect"][k] for k in ("x","y","w","h"))
            tw,th=row["texture_size"]
            if x+w<=tw and y+h<=th:
                row["bounds_status"]="PASS"
                row["uv"]=[x/tw,y/th,(x+w)/tw,(y+h)/th]
            else:row["bounds_status"]="OUT_OF_BOUNDS"
        else:row["bounds_status"]="UNRESOLVED"
        rows.append(row)
    return {"status":"PARTIAL","frames":rows,"unresolved_formats":data["unresolved_formats"],
            "counts":dict(Counter(x["bounds_status"] for x in rows)),
            "missing":["Runtime frame use and animation mapping","Undeclared texture formats and pivots require review"]}

def self_test():
    with tempfile.TemporaryDirectory() as d:
        r=Path(d);Image.new("RGBA",(64,32)).save(r/"tex.png")
        (r/"a.json").write_text(json.dumps({"meta":{"image":"tex.png"},"frames":{
            "ok":{"frame":{"x":0,"y":0,"w":16,"h":16}},
            "bad":{"frame":{"x":60,"y":0,"w":16,"h":16}}}}))
        a=verify(r);assert a["counts"]=={"OUT_OF_BOUNDS":1,"PASS":1}
        assert next(x for x in a["frames"] if x["frame_id"]=="ok")["uv"]==[0,0,.25,.5]
    print("PASS: exact texture and frame bounds fixtures")
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true")
    p.add_argument("--repo",type=Path);p.add_argument("--root",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--games",nargs="+")
    a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.repo,a.root,a.out,a.games)):p.error("repo root out games required")
    root=a.root.resolve();out=a.out.resolve();repo=a.repo.resolve()
    if not out.is_relative_to(root) or out==root or out.exists() or root.is_relative_to(repo):raise ValueError("Private output required")
    out.mkdir()
    import sys
    sys.path.insert(0,str(repo/"scripts"))
    from serve_local_mirrors import build_index
    catalog,roots=build_index(Path.home()/"Downloads",repo)
    for game in a.games:
        if game not in roots:print("ATLAS",game,"NO_LOCAL_ROOT",flush=True);continue
        d=verify(roots[game]);(out/(game+".json")).write_text(json.dumps(d,indent=2),encoding="utf-8")
        print("ATLAS",game,json.dumps({"counts":d["counts"],"unresolved_formats":len(d["unresolved_formats"])}),flush=True)
if __name__=="__main__":main()
