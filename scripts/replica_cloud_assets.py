#!/usr/bin/env python3
"""Public-checkout asset/atlas/ dependency counts. No raw data leaves the runner."""
from __future__ import annotations
import collections
import json
import math
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

IMAGE_EXT = {".png",".jpg",".jpeg",".webp",".gif",".svg",".avif",".bmp",".ktx",".ktx2",".dds"}
AUDIO_EXT = {".mp3",".wav",".ogg",".m4a",".aac",".flac",".opus",".webm"}
MAX_JSON = 12_000_000
MAX_FILES = 50_000

def files_under(root):
    root=root.resolve()
    result=[]
    for p in root.rglob("*"):
        if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root):
            result.append(p)
            if len(result)>MAX_FILES:raise ValueError("Asset analysis file budget exceeded")
    return result

def analyze(entry, phase):
    root=entry.parent.resolve()
    files=files_under(root)
    counts=collections.Counter()
    if phase=="media":
        for p in files:
            ext=p.suffix.lower()
            if ext in IMAGE_EXT:counts["image_files"]+=1
            elif ext in AUDIO_EXT:counts["audio_candidates"]+=1
            elif ext in {".ttf",".otf",".woff",".woff2"}:counts["font_files"]+=1
            else:counts["other_files"]+=1
        return dict(counts)
    if phase=="atlas":
        for p in files:
            if p.suffix.lower()!=".json":continue
            if p.stat().st_size>MAX_JSON:
                counts["json_over_budget"]+=1;continue
            try:data=json.loads(p.read_text(encoding="utf-8-sig"))
            except (OSError,UnicodeError,ValueError):
                counts["json_unreadable"]+=1;continue
            if not isinstance(data,dict):continue
            frames=data.get("frames")
            if isinstance(frames,dict):values=frames.values()
            elif isinstance(frames,list):values=frames
            else:continue
            counts["atlas_candidates"]+=1
            for frame in values:
                counts["frame_candidates"]+=1
                rect=frame.get("frame",frame) if isinstance(frame,dict) else {}
                if not isinstance(rect,dict):rect={}
                ns=[rect.get(k) for k in ("x","y","w","h")]
                if all(type(n) in (int,float) and math.isfinite(n) for n in ns) and ns[0]>=0 and ns[1]>=0 and ns[2]>0 and ns[3]>0:
                    counts["valid_rect_candidates"]+=1
                else:counts["unresolved_rects"]+=1
        return dict(counts)
    if phase=="dependencies":
        from html.parser import HTMLParser
        class Parser(HTMLParser):
            def handle_starttag(self,tag,attrs):
                for key,value in attrs:
                    if key not in ("src","href") or not value:continue
                    u=urlsplit(value)
                    if u.scheme or u.netloc:
                        counts["external_reference_candidates"]+=1
                    elif u.path and not value.startswith("#"):
                        p=(entry.parent/unquote(u.path)).resolve()
                        counts["local_reference_candidates"]+=1
                        if not p.is_relative_to(root) or not p.is_file():
                            counts["unresolved_local_reference_candidates"]+=1
        if entry.stat().st_size>MAX_JSON:raise ValueError("HTML budget exceeded")
        Parser().feed(entry.read_text(encoding="utf-8",errors="replace"))
        for p in files:
            if p.suffix.lower() in {".js",".mjs",".wasm"}:counts["script_or_wasm_files"]+=1
        return dict(counts)
    raise ValueError("Unknown analysis phase")

def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);e=p/"index.html";e.write_text('<script src="ok.js"></script><img src="missing.png">')
        (p/"ok.js").write_text("")
        (p/"atlas.json").write_text('{"frames":{"a":{"frame":{"x":0,"y":0,"w":1,"h":2}}}}')
        assert analyze(e,"atlas")["valid_rect_candidates"]==1
        assert analyze(e,"dependencies")["unresolved_local_reference_candidates"]==1
        assert analyze(e,"media")["other_files"]==3
    print("PASS: sanitized asset phase fixtures")

if __name__=="__main__":self_test()
