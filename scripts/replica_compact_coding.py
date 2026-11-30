"""Minimal Ollama coding repair loop without CLI tool-schema overhead."""
import argparse
import json
import time
from pathlib import Path
from replica_v4_agent import call
from replica_v4_coding import BUG,verify_source

FORMAT={"type":"object","properties":{"source":{"type":"string"}},"required":["source"],"additionalProperties":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--model",choices=("qwen3.5:4b","qwen3.5:9b"),required=True)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    prompt=("Repair this Python function: return True only for an existing integer-zero cell. "
            "Reject negative indices, out-of-bounds indices, ragged rows, empty boards and Boolean False. "
            "Return one function in JSON source, no imports, tests or prose. Only calls len and type are permitted. Use boolean comparisons and short-circuit guards; no isinstance, assignments, loops, exceptions or attributes.\n"+BUG)
    history=[{"role":"system","content":"You are a Python repair agent. Return only the requested JSON source."},
             {"role":"user","content":prompt}]
    rows=[]
    for i in range(3):
        try:
            proposal,seconds=call(a.model,history,fmt=FORMAT)
            source=proposal["source"]
            if not isinstance(source,str) or len(source)>4000:raise ValueError("Source budget")
            (a.out/f"proposal-{i+1}.txt").write_text(source,encoding="utf-8")
            tests=verify_source(source)
            rows.append({"attempt":i+1,"seconds":seconds,"passed":sum(tests),"total":len(tests)})
            (a.out/f"proposal-{i+1}.txt").write_text(source,encoding="utf-8")
            if all(tests):break
            feedback="Independent checks failed at case indices "+str([j for j,x in enumerate(tests) if not x])
        except Exception as e:
            rows.append({"attempt":i+1,"error":type(e).__name__,"detail":str(e)[:200]})
            feedback="Rejected by restricted source validator: "+type(e).__name__+": "+str(e)[:200]+". Only len and type calls are allowed"
        history=[history[0],history[1],{"role":"user","content":feedback+". Retry the original repair; do not modify tests."}]
    good=any(x.get("passed")==10 for x in rows)
    d={"model":a.model,"agent":"DIRECT_OLLAMA","status":"PASS" if good else "FAILED","attempts":rows}
    (a.out/"metrics.json").write_text(json.dumps(d,indent=2),encoding="utf-8")
    print("DIRECT_CODING",json.dumps(d),flush=True)
    if not good:raise SystemExit(1)
if __name__=="__main__":main()
