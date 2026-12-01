"""Bounded graph exploration with reviewed state templates and action contracts.

A matching template is evidence of a candidate state, not semantic certification.
Never execute a coordinate unless its exact reviewed state and action match.
"""
import hashlib
import json
from collections import deque
from pathlib import Path
from replica_v3_vision import match,load
from validate_replica_gate import sha256

def recognize(im,states,root):
    found=[]
    for state in states:
        p=(root/state["template"]).resolve()
        if not p.is_relative_to(root.resolve()) or sha256(p)!=state["sha256"]:
            raise ValueError("Unverified template")
        hit=match(im,load(p))
        if hit:found.append((state["id"],hit))
    return found[0] if len(found)==1 else None

def validate_contract(doc,game,entry):
    if doc.get("reviewed") is not True or doc.get("game")!=game or doc.get("entry")!=entry:
        raise ValueError("Reviewed exact game contract required")
    states=doc.get("states",[]);edges=doc.get("edges",[])
    if not 1<=len(states)<=30 or len(edges)>60:raise ValueError("Graph budget")
    ids=[s["id"] for s in states]
    if len(set(ids))!=len(ids):raise ValueError("Duplicate state")
    for s in states:
        if not isinstance(s.get("template"),str) or not isinstance(s.get("sha256"),str):
            raise ValueError("Missing template binding")
    for e in edges:
        if e["from"] not in ids or e["to"] not in ids or e.get("reviewed") is not True:
            raise ValueError("Unreviewed edge")
        if e.get("kind") not in ("click","drag") or e.get("local_game_only") is not True:
            raise ValueError("Unapproved action")
        if not isinstance(e.get("expected"),str) or not e["expected"].strip():
            raise ValueError("Missing semantic expectation")
        for key in ("at","to_point") if e["kind"]=="drag" else ("at",):
            p=e.get(key)
            if not isinstance(p,list) or len(p)!=2 or any(type(v) not in (int,float) or not 0<=v<=1 for v in p):
                raise ValueError("Invalid relative coordinates")
    return doc

def explore(snapshot,act,contract,root,limit=12):
    current=recognize(snapshot(),contract["states"],root)
    seen=set();rows=[]
    for _ in range(min(limit,12)):
        if not current:break
        state=current[0]
        possible=[(i,e) for i,e in enumerate(contract["edges"]) if e["from"]==state and i not in seen]
        if not possible:break
        i,e=possible[0];seen.add(i)
        act(e)
        after=recognize(snapshot(),contract["states"],root)
        ok=after is not None and after[0]==e["to"]
        rows.append({"edge":i,"from":state,"expected":e["to"],"observed":after[0] if after else None,
                     "template_match":ok,"semantic_review_required":True})
        if not ok:break
        current=after
    return rows

def self_test():
    doc={"game":"g","entry":"/extracted/g/index.html","reviewed":True,
         "states":[{"id":"a","template":"a.png","sha256":"a"*64}],
         "edges":[]}
    assert validate_contract(doc,"g",doc["entry"])==doc
    try:validate_contract(doc,"wrong",doc["entry"])
    except ValueError:pass
    else:raise AssertionError("Wrong game accepted")
    print("PASS: graph identity and bounded contract fixture")
if __name__=="__main__":self_test()
