"""Separate Qwen 9B reviewer evaluates synthetic board repairs; counterexamples are verified."""
import argparse,json,time
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
from replica_v4_agent import NoRedirect
from replica_compact_coding import compile_candidate,evaluate,CASES,holdout
CASES_CODE={
 "a":"def fits(board,row,col):\n return 0 <= row < len(board) and 0 <= col < len(board[row]) and type(board[row][col]) is int and board[row][col] == 0",
 "b":"def fits(board,row,col):\n return 0 <= row < len(board) and 0 <= col < len(board[row]) and isinstance(board[row][col],int) and board[row][col] == 0",
 "c":"def fits(board,row,col):\n return row < len(board) and col < len(board[row]) and type(board[row][col]) is int and board[row][col] == 0",
 "d":"def fits(board,row,col):\n if not (0 <= row < len(board) and 0 <= col < len(board[row])): return False\n cell = board[row][col]\n return type(cell) is int and cell == 0",
 "e":"def fits(board,row,col):\n return 0 <= row < len(board) and 0 <= col < len(board[0]) and type(board[row][col]) is int and board[row][col] == 0",
 "f":"def fits(board,row,col):\n return 0 <= row < len(board) and 0 <= col < len(board[row]) and board[row][col] == 0"
}
SCHEMA={"type":"object","properties":{"verdict":{"type":"string","enum":["accept","reject"]},
 "board":{"type":"array","items":{"type":"array","items":{"type":["integer","number","boolean","null","string"]}}},
 "row":{"type":"integer"},"col":{"type":"integer"},"reason":{"type":"string"}},
 "required":["verdict","board","row","col","reason"],"additionalProperties":False}
def infer(source):
    prompt=("Review this function independently. Required: True only for an existing exact int zero, "
        "negative indices invalid, ragged and empty boards valid inputs, False and 0.0 are not int zero. "
        "Inspect index guards, ragged row lengths, exact type checks versus subclasses, and Python equality semantics before deciding. If correct, accept with empty board and indices 0. Otherwise reject and provide ONE concrete board,row,col "
        "where actual output is wrong or raises. Return only JSON.\n"+source)
    req=Request("http://127.0.0.1:11434/api/chat",data=json.dumps({"model":"qwen3.5:9b","messages":[{"role":"user","content":prompt}],
        "format":SCHEMA,"stream":False,"think":False,"options":{"temperature":0,"num_ctx":4096,"num_predict":350},"keep_alive":"5m"}).encode(),
        headers={"Content-Type":"application/json"})
    start=time.monotonic()
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=240) as r:
        raw=r.read(1000001)
    if len(raw)>1000000:raise ValueError("response budget")
    d=json.loads(raw)
    if d.get("model")!="qwen3.5:9b":raise ValueError("model identity")
    return json.loads(d["message"]["content"]),round(time.monotonic()-start,2)
def expected(board,row,col):
    return 0<=row<len(board) and 0<=col<len(board[row]) and type(board[row][col]) is int and board[row][col]==0
def check(source,proposal):
    fn=compile_candidate(source)
    truth="reject" if evaluate(fn,CASES+holdout()) else "accept"
    verdict=proposal.get("verdict")
    if verdict!=truth:return False,truth,"WRONG_VERDICT"
    if verdict=="accept":return True,truth,"CORRECT_ACCEPT"
    board,row,col=(proposal.get(k) for k in ("board","row","col"))
    if not isinstance(board,list) or len(board)>8 or any(not isinstance(x,list) or len(x)>8 or any(type(v) not in (int,float,bool,str,type(None)) for v in x) for x in board) or type(row) is not int or type(col) is not int:
        return False,truth,"BAD_COUNTEREXAMPLE"
    failures=evaluate(fn,[(board,row,col,expected(board,row,col))])
    return bool(failures),truth,"VERIFIED_COUNTEREXAMPLE" if failures else "INVALID_COUNTEREXAMPLE"
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:
        assert check(CASES_CODE["a"],{"verdict":"accept"})[0]
        assert check(CASES_CODE["b"],{"verdict":"reject","board":[[False]],"row":0,"col":0})[0]
        assert not check(CASES_CODE["b"],{"verdict":"accept"})[0]
        assert not check(CASES_CODE["b"],{"verdict":"reject","board":[[0]],"row":0,"col":0})[0]
        print("PASS: verified counterexamples and incorrect acceptance rejection");return
    if not a.out:p.error("out required")
    a.out.mkdir(parents=True,exist_ok=False);rows=[]
    for ident,source in CASES_CODE.items():
        row={"id":ident,"correct":False}
        try:
            proposal,seconds=infer(source)
            good,truth,status=check(source,proposal)
            row.update({"correct":good,"expected":truth,"observed":proposal.get("verdict"),"seconds":seconds,"status":status,"proposal":proposal})
        except Exception as e:row["error"]=type(e).__name__;row["detail"]=str(e)[:200]
        rows.append(row)
        (a.out/"metrics.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print("REVIEWER9B",json.dumps(rows),flush=True)
    if not all(x["correct"] for x in rows):raise SystemExit(1)
if __name__=="__main__":main()
