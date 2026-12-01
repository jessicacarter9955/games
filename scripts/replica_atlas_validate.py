"""Verify declared atlas textures and frame bounds; runtime use is separate."""
import argparse
import json
import math
import tempfile
from pathlib import Path
from collections import Counter
from PIL import Image
import struct
from validate_replica_gate import sha256
from replica_evidence_tools import atlas_candidates

def read_texture(texture,root,expected=None):
    if not texture.is_relative_to(root) or not texture.is_file():
        return None
    try:
        with Image.open(texture) as im:
            size=list(im.size)
            if min(size)<1 or size[0]*size[1]>25_000_000:return None
            im.load()
        decode="PIXELS_DECODED"
    except Exception:
        if texture.suffix.lower()!=".ktx":return None
        with texture.open("rb") as f:header=f.read(64)
        if len(header)!=64 or header[:12]!=b"\xabKTX 11\xbb\r\n\x1a\n":return None
        order={b"\x01\x02\x03\x04":"<",b"\x04\x03\x02\x01":">"}.get(header[12:16])
        if order is None:return None
        size=list(struct.unpack_from(order+"II",header,36))
        if min(size)<1 or size[0]*size[1]>25_000_000:return None
        decode="KTX_HEADER_ONLY"
    if expected is not None and size!=expected:return None
    return {"texture":texture.relative_to(root).as_posix(),"texture_size":size,
            "texture_sha256":sha256(texture),"texture_decode":decode}

def declared_size(meta):
    size=meta.get("size",{})
    if isinstance(size,dict) and all(type(size.get(k)) is int and size[k]>0 for k in ("w","h")):
        return [size["w"],size["h"]]
    return None

def resolve_atlas(path,root,d):
    meta=d.get("meta")
    if not isinstance(meta,dict):meta={}
    size=declared_size(meta)
    name=meta.get("image")
    if isinstance(name,str) and name and "\\" not in name and ":" not in name:
        target=(path.parent/name).resolve()
        direct=read_texture(target,root,size)
        if direct:
            return {**direct,"texture_status":"DECODED" if direct["texture_decode"]=="PIXELS_DECODED" else "HEADER_ONLY",
                    "atlas_sha256":sha256(path),"binding":"DECLARED"}
        # Only sibling atlas variants with an exactly equivalent frame and animation map.
        if target.is_relative_to(root) and target.parent==path.parent and path.name==name+".json":
            for suffix in (".avif",".webp",".png"):
                alt=target.with_suffix(suffix)
                alt_json=alt.with_name(alt.name+".json")
                if alt==target or not alt_json.is_file() or not alt_json.resolve().is_relative_to(root):continue
                try:
                    other=json.loads(alt_json.read_text(encoding="utf-8-sig"))
                    om=other.get("meta",{})
                    if om.get("image")!=alt.name or declared_size(om)!=size or size is None:continue
                    if other.get("frames")!=d.get("frames") or other.get("animations")!=d.get("animations"):continue
                    verified=read_texture(alt.resolve(),root,size)
                    if verified and verified["texture_decode"]=="PIXELS_DECODED":
                        return {**verified,"texture_status":"VARIANT_EQUIVALENT",
                                "atlas_sha256":sha256(path),"variant_atlas_sha256":sha256(alt_json),
                                "binding":"EXACT_FRAME_ANIMATION_EQUIVALENCE","declared_texture_missing":name}
                except (ValueError,OSError,AttributeError):continue
        return {"texture_status":"TEXTURE_MISSING_OR_EXTERNAL"}
    # A same-stem DDS/KTX and declared dimensions are evidence of possible pairing,
    # not explicit binding. Keep candidates separate from declared PASS.
    if size is not None:
        candidates=[]
        for ext in (".dds",".ktx"):
            t=path.with_suffix(ext).resolve()
            found=read_texture(t,root,size)
            if found:candidates.append(found)
        if candidates:
            candidates.sort(key=lambda x:x["texture_decode"]!="PIXELS_DECODED")
            return {**candidates[0],"texture_status":"COMPRESSED_CANDIDATE",
                    "atlas_sha256":sha256(path),"binding":"STEM_AND_DECLARED_SIZE_ONLY",
                    "texture_candidates":candidates}
    return {"texture_status":"NO_DECLARED_TEXTURE"}

def verify(root):
    root=root.resolve()
    data=atlas_candidates(root)
    cache={};rows=[]
    for frame in data["frames"]:
        label=frame["atlas"]
        if label not in cache:
            path=(root/label).resolve()
            d=json.loads(path.read_text(encoding="utf-8-sig"))
            cache[label]=resolve_atlas(path,root,d)
        row={**frame,**cache[label]}
        if row["texture_status"] in ("DECODED","VARIANT_EQUIVALENT","COMPRESSED_CANDIDATE","HEADER_ONLY"):
            x,y,w,h=(frame["rect"][k] for k in ("x","y","w","h"))
            tw,th=row["texture_size"]
            if x+w<=tw and y+h<=th:
                row["bounds_status"]={"DECODED":"PASS","VARIANT_EQUIVALENT":"EQUIVALENT_VARIANT","COMPRESSED_CANDIDATE":"COMPRESSED_CANDIDATE","HEADER_ONLY":"HEADER_CANDIDATE"}[row["texture_status"]]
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
        Image.new("RGBA",(64,32)).save(r/"variant.png")
        frames={"a":{"frame":{"x":0,"y":0,"w":16,"h":16}}}
        for name in ("variant.png","variant.webp"):
            (r/(name+".json")).write_text(json.dumps({"meta":{"image":name,"size":{"w":64,"h":32}},"frames":frames}))
        b=verify(r);assert b["counts"]["EQUIVALENT_VARIANT"]==1
        Image.new("RGBA",(64,32)).save(r/"cover.dds")
        (r/"cover.json").write_text(json.dumps({"meta":{"size":{"w":64,"h":32}},"frames":frames}))
        c=verify(r);assert c["counts"]["COMPRESSED_CANDIDATE"]==1
    print("PASS: exact texture, equivalent variant and compressed candidate fixtures")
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
