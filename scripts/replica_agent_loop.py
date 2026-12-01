"""Bounded model-selected execution of pre-reviewed local game transitions."""
import json
import os
import tempfile
from pathlib import Path

RAM_GIB={"qwen3.5:2b":5,"qwen3.5:4b":8,"qwen3.5:9b":12}

def memory_guard(model):
    if model not in RAM_GIB:raise ValueError("Unknown model")
    if os.name=="nt":
        import ctypes
        class Mem(ctypes.Structure):
            _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[
                (k,ctypes.c_ulonglong) for k in ("total","avail","page","availpage","virtual","availvirtual","ext")]
        m=Mem();m.length=ctypes.sizeof(m)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise RuntimeError("Memory preflight failed")
        available=m.avail
    else:
        lines=Path("/proc/meminfo").read_text().splitlines()
        available=int(next(x.split()[1] for x in lines if x.startswith("MemAvailable:")))*1024
    if available<RAM_GIB[model]*2**30:raise RuntimeError("Insufficient free RAM for V4 model")

def loop(snapshot,act,recognize,choose,edges,limit=4):
    """Only reviewed graph edges; fresh recognition after inference and after action."""
    if not 1<=limit<=8:raise ValueError("Action budget")
    rows=[];seen=set()
    for _ in range(limit):
        image=snapshot();before=recognize(image)
        if before is None:break
        state=before[0]
        possible={str(i):e for i,e in enumerate(edges) if e["from"]==state and i not in seen
                  and e.get("reviewed") is True and e.get("local_game_only") is True}
        if not possible:break
        proposal=choose(image,[{"id":i,"label":e["expected"],"reviewed":True} for i,e in possible.items()])
        plan=proposal["plan"];selected=plan["action_id"]
        row={"state":state,"proposal":proposal,"executed":False,"semantic_review_required":True}
        rows.append(row)
        if selected=="none" or selected not in possible or plan["state"] in ("unknown","privacy","loading"):break
        current=recognize(snapshot())
        if current is None or current[0]!=state:
            row["stop"]="STATE_CHANGED_DURING_INFERENCE";break
        edge=possible[selected];seen.add(int(selected));act(edge)
        row["executed"]=True
        after=recognize(snapshot());row["observed"]=after[0] if after else None
        row["expected"]=edge["to"];row["template_match"]=row["observed"]==edge["to"]
        if not row["template_match"]:break
    return rows

def run(model,snapshot,act,contract,root):
    from replica_v3_explorer import recognize
    from replica_v4_agent import inspect_image
    memory_guard(model)
    def choose(im,actions):
        memory_guard(model)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"frame.png";im.save(f)
            return inspect_image(model,f,actions)
    return loop(snapshot,act,lambda im:recognize(im,contract["states"],root),choose,contract["edges"])

def self_test():
    edge={"from":"a","to":"b","reviewed":True,"local_game_only":True,"expected":"Play"}
    plan=lambda action:{"plan":{"state":"menu","action_id":action}}
    actions=[]
    def choose(im,allowed):return plan("0")
    states=iter(["a","a","b","b"])
    rows=loop(lambda:next(states),actions.append,lambda x:(x,{}),choose,[edge],1)
    assert len(actions)==1 and rows[0]["template_match"]
    states=iter(["a","b"])
    actions=[]
    rows=loop(lambda:next(states),actions.append,lambda x:(x,{}),choose,[edge],1)
    assert not actions and rows[0]["stop"]=="STATE_CHANGED_DURING_INFERENCE"
    rows=loop(lambda:"a",actions.append,lambda x:(x,{}),lambda i,a:plan("99"),[edge],1)
    assert not actions and not rows[0]["executed"]
    print("PASS: reviewed action, stale-state stop and unapproved-action rejection")
if __name__=="__main__":self_test()
