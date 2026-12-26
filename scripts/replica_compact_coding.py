"""Bounded local coding repair with concrete feedback and untouched holdout tests."""
import argparse
import ast
import json
import random
import re
from pathlib import Path
from replica_v4_agent import call
from replica_v4_coding import BUG,ALLOWED
SAFE_CALLS={"len":1,"type":1,"isinstance":2}
SAFE_NAMES={"board","row","col","len","type","isinstance","int","bool","float","str"}

FORMAT={"type":"object","properties":{"source":{"type":"string"}},"required":["source"],"additionalProperties":False}
CASES=[([[0]],0,0,True),([[1]],0,0,False),([[0]],-1,0,False),
       ([[0]],0,-1,False),([[0]],1,0,False),([[0]],0,1,False),
       ([],0,0,False),([[],[0]],0,0,False),([[],[0]],1,0,True),([[False]],0,0,False)]

def compile_candidate(source):
    if not isinstance(source,str) or len(source)>4000:raise ValueError("Source budget")
    tree=ast.parse(source)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):
        raise ValueError("Return one function named fits")
    fn=tree.body[0]
    if fn.name!="fits" or fn.decorator_list or fn.returns or [a.arg for a in fn.args.args]!=["board","row","col"]:
        raise ValueError("Signature must be fits(board, row, col)")
    if fn.args.defaults or fn.args.kwonlyargs or fn.args.posonlyargs or fn.args.vararg or fn.args.kwarg or any(a.annotation for a in fn.args.args):
        raise ValueError("Unexpected arguments")
    locals_=set()
    for n in ast.walk(fn):
        if isinstance(n,ast.Assign):
            if len(n.targets)!=1 or not isinstance(n.targets[0],ast.Name):raise ValueError("Only simple local assignments")
            name=n.targets[0].id
            if name in SAFE_NAMES or not re.fullmatch(r"[a-z][a-z0-9_]{0,30}",name):raise ValueError("Unsafe local name")
            locals_.add(name)
    if len(locals_)>8:raise ValueError("Local variable budget")
    for n in ast.walk(tree):
        if not isinstance(n,ALLOWED+(ast.Assign,ast.Store,ast.Tuple)) or (isinstance(n,ast.FunctionDef) and n is not fn):
            raise ValueError("Disallowed syntax "+type(n).__name__)
        if isinstance(n,ast.Name) and n.id not in SAFE_NAMES|locals_:
            raise ValueError("Disallowed name "+n.id)
        if isinstance(n,ast.Call) and (not isinstance(n.func,ast.Name) or n.func.id not in SAFE_CALLS or n.keywords or len(n.args)!=SAFE_CALLS[n.func.id]):
            raise ValueError("Disallowed call: "+ast.unparse(n.func)[:80])
    scope={"__builtins__":{"len":len,"type":type,"int":int,"bool":bool,"float":float,"str":str,"isinstance":isinstance}}
    exec(compile(tree,"<checked-fixture>","exec"),scope)
    return scope["fits"]

def evaluate(fn,cases):
    failures=[]
    for b,r,c,expected in cases:
        try:
            actual=fn(b,r,c)
            if actual is expected:continue
            observed=repr(actual)[:100]
        except Exception as e:observed=type(e).__name__
        failures.append({"board":b,"row":r,"col":c,"expected":expected,"actual":observed})
    return failures

def holdout():
    rng=random.Random(921771)
    rows=[]
    for _ in range(256):
        board=[[rng.choice([0,1,-1,False,True,0.0,None,"0"]) for _ in range(rng.randrange(0,7))] for _ in range(rng.randrange(0,7))]
        r,c=rng.randrange(-2,len(board)+2),rng.randrange(-2,9)
        expected=False
        if 0<=r<len(board) and 0<=c<len(board[r]):
            cell=board[r][c];expected=type(cell) is int and cell==0
        rows.append((board,r,c,expected))
    rows.extend([([[1,0],[0]],0,1,True),([[1],[0.0]],1,0,False),([[1],[0]],1,0,True)])
    return rows

def self_test():
    assert len(evaluate(compile_candidate(BUG),CASES))>0
    known="def fits(board,row,col):\n return 0 <= row < len(board) and 0 <= col < len(board[row]) and type(board[row][col]) is int and board[row][col] == 0"
    assert not evaluate(compile_candidate(known),CASES+holdout())
    assigned="def fits(board,row,col):\n if not (0 <= row < len(board) and 0 <= col < len(board[row])): return False\n cell = board[row][col]\n return isinstance(cell,int) and type(cell) is int and cell == 0"
    assert not evaluate(compile_candidate(assigned),CASES+holdout())
    for bad in ("def fits(board,row,col):\n len = 0\n return True","def fits(board,row,col):\n board[0] = 0\n return True"):
        try:compile_candidate(bad)
        except ValueError:pass
        else:raise AssertionError("Unsafe mutation accepted")
    try:compile_candidate("def fits(board,row,col):\n return __import__('os')")
    except ValueError:pass
    else:raise AssertionError("Unsafe source accepted")
    print("PASS: counterexamples, independent holdout and AST rejection")

def main():
    p=argparse.ArgumentParser();p.add_argument("--model",choices=("qwen3.5:4b","qwen3.5:9b"))
    p.add_argument("--out",type=Path);p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:self_test();return
    if not a.model or not a.out:p.error("model and out required")
    a.out.mkdir(parents=True,exist_ok=False)
    prompt=("Repair this Python function: return a bool; True only for an existing cell whose exact type is int and value is zero. "
            "Rows may have different lengths. Negative indices are invalid even though Python normally accepts them. "
            "Bounds must be checked before accessing the board or row. Boolean False and floating point 0.0 are not integer zero. "
            "Return JSON source containing only def fits(board,row,col). Allowed calls: len, type, isinstance. Simple local assignments are permitted. "
            "Use short-circuit comparisons, no imports, loops, exceptions or attributes.\n"+BUG)
    base=[{"role":"system","content":"You are a Python repair agent. Return only requested JSON source."},
          {"role":"user","content":prompt}]
    history=base[:];rows=[];status="FAILED"
    for i in range(5):
        source=None
        try:
            proposal,seconds=call(a.model,history,fmt=FORMAT)
            source=proposal["source"]
            if not isinstance(source,str) or len(source)>4000:raise ValueError("Source budget")
            (a.out/f"proposal-{i+1}.txt").write_text(source,encoding="utf-8")
            fn=compile_candidate(source)
            failures=evaluate(fn,CASES)
            row={"attempt":i+1,"seconds":seconds,"passed":len(CASES)-len(failures),"total":len(CASES),"counterexamples":failures}
            rows.append(row)
            if not failures:
                unseen=holdout()
                remaining=evaluate(fn,unseen)
                row.update({"holdout_passed":len(unseen)-len(remaining),"holdout_total":len(unseen)})
                status="PASS" if not remaining else "HOLDOUT_FAILED"
                break
            feedback="Your function failed these concrete calls: "+json.dumps(failures)+". Fix all causes, retaining correct behavior."
        except Exception as e:
            rows.append({"attempt":i+1,"error":type(e).__name__,"detail":str(e)[:250]})
            feedback="Your proposal was rejected: "+type(e).__name__+": "+str(e)[:250]+". Use len, type, isinstance, local assignments and short-circuit comparisons only."
        history=base[:]+([{"role":"assistant","content":json.dumps({"source":source})}] if isinstance(source,str) and len(source)<=4000 else [])+[{"role":"user","content":feedback+" Return the complete revised function as JSON."}]
    result={"model":a.model,"agent":"DIRECT_OLLAMA","status":status,"attempts":rows}
    (a.out/"metrics.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("DIRECT_CODING",json.dumps(result),flush=True)
    if status!="PASS":raise SystemExit(1)
if __name__=="__main__":main()
