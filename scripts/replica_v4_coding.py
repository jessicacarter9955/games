#!/usr/bin/env python3
"""Isolated OpenCode coding benchmark. Only synthetic fixture; no repo edits."""
import argparse
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BUG='def fits(board, row, col):\n    return board[row][col] == 0\n'
PROMPT=("Edit only candidate.py in this synthetic workspace. Fix fits(board,row,col) "
        "so it returns False for negative or out-of-bounds positions, including an empty "
        "board and ragged rows; return True only when an existing cell equals integer zero. "
        "No imports, shell commands, network, or changes to other files. Do not create tests. "
        "Keep a single pure function. Use only len() and type() calls; use comparisons and boolean operators. No isinstance, assignments, imports or try/except.")
# This intentionally tiny AST allowlist protects independent execution from arbitrary agent code.
ALLOWED=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.If,ast.BoolOp,
         ast.And,ast.Or,ast.UnaryOp,ast.Not,ast.Compare,ast.Lt,ast.LtE,ast.Gt,ast.GtE,
         ast.Eq,ast.NotEq,ast.Is,ast.IsNot,ast.Name,ast.Load,ast.Constant,ast.Subscript,
         ast.Call,ast.IfExp,ast.Expr,ast.USub,ast.BinOp,ast.Add,ast.Sub)
def verify_source(source):
    tree=ast.parse(source)
    if len(source)>4000 or len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):
        raise ValueError("Only one bounded function")
    fn=tree.body[0]
    if fn.name!="fits" or fn.decorator_list or fn.returns or [a.arg for a in fn.args.args]!=["board","row","col"]:
        raise ValueError("Unexpected signature")
    if fn.args.defaults or fn.args.kwonlyargs or fn.args.posonlyargs or fn.args.vararg or fn.args.kwarg or any(a.annotation for a in fn.args.args):
        raise ValueError("Unexpected arguments")
    for n in ast.walk(tree):
        if not isinstance(n,ALLOWED):raise ValueError("Disallowed syntax "+type(n).__name__)
        if isinstance(n,ast.Name) and n.id not in ("board","row","col","len","type","int"):
            raise ValueError("Disallowed name")
        if isinstance(n,ast.Call) and (not isinstance(n.func,ast.Name) or n.func.id not in ("len","type") or n.keywords):
            raise ValueError("Disallowed call")
    scope={"__builtins__":{"len":len,"type":type,"int":int}}
    exec(compile(tree,"<checked-fixture>","exec"),scope)
    checks=[([[0]],0,0,True),([[1]],0,0,False),([[0]],-1,0,False),
            ([[0]],0,-1,False),([[0]],1,0,False),([[0]],0,1,False),
            ([],0,0,False),([[],[0]],0,0,False),([[],[0]],1,0,True),
            ([[False]],0,0,False)]
    return [scope["fits"](b,r,c) is expected for b,r,c,expected in checks]

def main():
    a=argparse.ArgumentParser();a.add_argument("--config",type=Path);a.add_argument("--out",type=Path)
    a.add_argument("--context",type=int,choices=(4096,8192,16384),default=16384);a.add_argument("--self-test",action="store_true");a.add_argument("--model",choices=("qwen3.5:4b","qwen3.5:9b"),default="qwen3.5:4b");a.add_argument("--agent",choices=("opencode","qwen"),default="opencode");args=a.parse_args()
    if args.self_test:
        assert all(verify_source("def fits(board,row,col):\n    return 0 <= row < len(board) and 0 <= col < len(board[row]) and type(board[row][col]) is int and board[row][col] == 0\n"))
        try:verify_source("def fits(board,row,col):\n    return __import__('os')\n")
        except ValueError:pass
        else:raise AssertionError("Unsafe code accepted")
        print("PASS: independent coding verifier");return
    if not args.config or not args.out:a.error("config and out required")
    config=args.config.resolve();out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    exe=shutil.which(args.agent)
    if not exe:raise RuntimeError("Coding CLI missing")
    result={"status":"FAILED","tests":0,"total":10,"model":args.model,"agent":args.agent}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);work=root/"workspace";work.mkdir();home=root/"home";home.mkdir()
        p=work/"candidate.py";p.write_text(BUG,encoding="utf-8")
        cfg=json.loads(config.read_text(encoding="utf-8"))
        cfg["model"]="ollama/"+args.model
        (work/"opencode.json").write_text(json.dumps(cfg),encoding="utf-8")
        if args.agent=="qwen":
            settings=home/".qwen";settings.mkdir()
            (settings/"settings.json").write_text(json.dumps({
                "security":{"auth":{"selectedType":"openai"}},
                "modelProviders":{"openai":[{"id":args.model,"name":"Local Qwen",
                    "envKey":"OPENAI_API_KEY","baseUrl":"http://127.0.0.1:11434/v1",
                    "generationConfig":{"timeout":300000,"maxRetries":0,"contextWindowSize":args.context}}]},
                "tools":{"core":["read_file","edit","write_file"],"exclude":["run_shell_command","web_fetch","web_search"],"toolSearch":{"enabled":False}},"memory":{"enableManagedAutoMemory":False,"enableManagedAutoDream":False,"enableAutoSkill":False},
                "mcpServers":{},"telemetry":{"enabled":False}}),encoding="utf-8")
        before={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in work.iterdir()}
        env={k:v for k,v in os.environ.items() if k in ("PATH","LANG","LC_ALL","TMPDIR","SYSTEMROOT")}
        env.update({"HOME":str(home),"XDG_CONFIG_HOME":str(home/"config"),
                    "XDG_DATA_HOME":str(home/"data"),"XDG_CACHE_HOME":str(home/"cache"),
                    "OLLAMA_HOST":"127.0.0.1:11434","OPENCODE_DISABLE_AUTOSHARE":"true",
                    "OPENCODE_DISABLE_AUTOUPDATE":"true","OLLAMA_CONTEXT_LENGTH":str(args.context),"CI":"true","OPENAI_API_KEY":"ollama","OPENAI_BASE_URL":"http://127.0.0.1:11434/v1","OPENAI_MODEL":args.model})
        try:
            command=([exe,"run","--standalone","--format","json","--model","ollama/"+args.model,PROMPT]
                     if args.agent=="opencode" else [exe,"-p",PROMPT,"--approval-mode","auto-edit","--model",args.model,"--output-format","json"])
            proc=subprocess.run(command,
                cwd=work,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=720)
            result["exit_code"]=proc.returncode
            result["stderr_tail"]=proc.stderr.decode(errors="replace")[-800:]
            result["stdout_tail"]=proc.stdout.decode(errors="replace")[-1200:]
            if proc.returncode:raise RuntimeError("CLI failed")
            after={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in work.iterdir() if x.is_file() and not x.is_symlink()}
            if set(after)!=set(before) or after["opencode.json"]!=before["opencode.json"]:
                raise ValueError("Unexpected workspace changes")
            passed=verify_source(p.read_text(encoding="utf-8"))
            result.update({"tests":sum(passed),"status":"PASS" if all(passed) else "FAILED",
                           "changed":after["candidate.py"]!=before["candidate.py"]})
        except subprocess.TimeoutExpired as e:
            result["error"]="TimeoutExpired"
            result["stderr_tail"]=(e.stderr or b"").decode(errors="replace")[-1200:]
            result["stdout_tail"]=(e.stdout or b"").decode(errors="replace")[-1200:]
        except Exception as e:result["error"]=type(e).__name__;result["detail"]=str(e)[:250]
    (out/"coding-metrics.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("V4_CODING",json.dumps(result),flush=True)
    if result["status"]!="PASS":raise SystemExit(1)
if __name__=="__main__":main()
