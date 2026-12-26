"""Bounded generation, independent regression and transactional rollback of pure repair policies.

Generated Python is parsed, NOT executed. A restricted interpreter recognizes a
single pure boolean function, bounded string/list operators, and any() over
provided path lists. No imports, attributes, filesystem, network or shell.
"""
import argparse,ast,difflib,hashlib,json,os,tempfile
from pathlib import Path
from replica_sdk_policy import sdk_dependency
from replica_repair_tests import visible,holdout,trace_cases,failures,regression

MODEL="qwen3.5:9b"
BASELINE='def sdk_dependency(failed_paths, http_error_paths):\n    return any("/crazygames-sdk-v" in path or "/sdk_bundle/" in path for path in failed_paths)\n'
FORMAT={"type":"object","properties":{"source":{"type":"string"}},"required":["source"],"additionalProperties":False}
def digest(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()

def compile_policy(source):
    if not isinstance(source,str) or len(source)>2500:raise ValueError("Source budget")
    tree=ast.parse(source)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise ValueError("One function required")
    f=tree.body[0];args=f.args
    if (f.name!="sdk_dependency" or f.decorator_list or f.returns or f.type_comment or
        getattr(f,"type_params",[]) or args.defaults or args.kwonlyargs or args.posonlyargs or args.vararg or args.kwarg or
        [x.arg for x in args.args]!=["failed_paths","http_error_paths"] or any(x.annotation for x in args.args) or
        len(f.body)!=1 or not isinstance(f.body[0],ast.Return)):
        raise ValueError("Only sdk_dependency(failed_paths, http_error_paths) with one return")
    if len(list(ast.walk(tree)))>120:raise ValueError("AST budget")
    # Validate all branches before evaluation; no Python eval/exec.
    def check(n,names):
        if isinstance(n,ast.Name) and n.id in names:return
        if isinstance(n,ast.Constant) and (type(n.value) is bool or type(n.value) is str and len(n.value)<=100):return
        if isinstance(n,ast.BoolOp) and isinstance(n.op,(ast.And,ast.Or)):
            for x in n.values:check(x,names)
            return
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not):check(n.operand,names);return
        if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Add):
            check(n.left,names);check(n.right,names);return
        if isinstance(n,ast.Compare) and len(n.ops)==1 and isinstance(n.ops[0],(ast.In,ast.NotIn,ast.Eq,ast.NotEq)):
            check(n.left,names);check(n.comparators[0],names);return
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="any" and not n.keywords and len(n.args)==1 and isinstance(n.args[0],ast.GeneratorExp):
            gen=n.args[0]
            if len(gen.generators)!=1:raise ValueError("One generator only")
            g=gen.generators[0]
            if not isinstance(g.target,ast.Name) or g.target.id in names or g.is_async or g.ifs:raise ValueError("Simple generator required")
            check(g.iter,names);check(gen.elt,names|{g.target.id});return
        raise ValueError("Disallowed expression: "+type(n).__name__)
    check(f.body[0].value,{"failed_paths","http_error_paths"})
    def run(failed_paths,http_error_paths):
        for paths in (failed_paths,http_error_paths):
            if not isinstance(paths,list) or len(paths)>40000 or any(type(p) is not str or len(p)>4096 for p in paths):raise ValueError("Input budget")
        budget=[600000]
        def interpret(n,env):
            budget[0]-=1
            if budget[0]<0:raise ValueError("Execution budget")
            if isinstance(n,ast.Name):return env[n.id]
            if isinstance(n,ast.Constant):return n.value
            if isinstance(n,ast.BoolOp):
                values=(bool(interpret(x,env)) for x in n.values)
                return all(values) if isinstance(n.op,ast.And) else any(values)
            if isinstance(n,ast.UnaryOp):return not interpret(n.operand,env)
            if isinstance(n,ast.BinOp):
                x,y=interpret(n.left,env),interpret(n.right,env)
                if type(x) is not list or type(y) is not list or len(x)+len(y)>80000:raise ValueError("List concatenation only")
                return x+y
            if isinstance(n,ast.Compare):
                x,y=interpret(n.left,env),interpret(n.comparators[0],env);op=n.ops[0]
                if isinstance(op,(ast.In,ast.NotIn)):
                    if type(x) is not str or type(y) is not str:raise ValueError("String membership only")
                    return (x in y) if isinstance(op,ast.In) else (x not in y)
                return (x==y) if isinstance(op,ast.Eq) else (x!=y)
            if isinstance(n,ast.Call):
                gen=n.args[0];g=gen.generators[0];seq=interpret(g.iter,env)
                if type(seq) is not list or len(seq)>80000:raise ValueError("Path list required")
                return any(bool(interpret(gen.elt,{**env,g.target.id:p})) for p in seq)
            raise ValueError("Unexpected expression")
        result=interpret(f.body[0].value,{"failed_paths":failed_paths,"http_error_paths":http_error_paths})
        if type(result) is not bool:raise ValueError("Boolean required")
        return result
    return run

def propose(history):
    from replica_v4_agent import call
    return call(MODEL,history,fmt=FORMAT)[0]["source"]

def atomic(path,source):
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
        f.write(source);tmp=Path(f.name)
    try:os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()

def transact(out,candidate,postcheck=regression):
    """Activate only in an isolated runtime policy file, never in the repository."""
    active=out/"active-policy.py"
    previous=active.read_text(encoding="utf-8")
    fn=compile_policy(candidate)
    if regression(fn):return "REJECTED_BEFORE_ACTIVATION"
    try:
        atomic(active,candidate)
        installed=active.read_text(encoding="utf-8")
        if digest(installed)!=digest(candidate) or postcheck(compile_policy(installed)):
            raise ValueError("Post-activation regression")
    except Exception:
        atomic(active,previous)
        if digest(active.read_text(encoding="utf-8"))!=digest(previous):raise RuntimeError("Rollback integrity failure")
        return "ROLLED_BACK"
    return "ACTIVATED_IN_ISOLATION"

def repair(out,infer=propose,real_repo=None):
    out.mkdir(parents=True,exist_ok=False)
    # Stable production policy is the rollback baseline, not the known broken version.
    import inspect
    stable=inspect.getsource(sdk_dependency)
    active=out/"active-policy.py";atomic(active,stable)
    if regression(compile_policy(stable)):raise RuntimeError("Stable policy regression")
    baseline_errors=failures(compile_policy(BASELINE),visible())
    if not baseline_errors:raise RuntimeError("Original defect not reproduced")
    base=[{"role":"system","content":"Repair a pure Python function. Return JSON source only. No imports, attributes, assignments, extra functions or side effects."},
        {"role":"user","content":"This is a real SDK diagnostic defect. A failed request OR an HTTP error response containing either known SDK path marker must be recognized. Return exactly one function sdk_dependency(failed_paths, http_error_paths) with one boolean return. Allowed syntax: any(generator over a supplied path list), string membership, list concatenation, and/or/not. Preserve old behavior and handle both lists. Existing code:\n"+BASELINE+"\nCounterexamples:\n"+json.dumps(baseline_errors)}]
    history=base[:];rows=[];status="FAILED"
    archive_rows=[]
    def postcheck(fn):
        bad=regression(fn)
        if bad or real_repo is None:return bad
        from replica_real_archive_regression import probe,ARCHIVES
        for game in ARCHIVES:
            row=probe(real_repo.resolve(),game,fn)
            archive_rows.append(row)
            atomic(out/"archive-metrics.json",json.dumps(archive_rows,indent=2))
            if row["http_status"]!=200 or row["request_events"]==0 or not row["real_trace_regression_passed"]:
                return [{"archive":game,"failure":"Missing actual runtime evidence"}]
        return []
    for i in range(1,5):
        candidate=None
        try:
            candidate=infer(history)
            fn=compile_policy(candidate)
            (out/f"proposal-{i}.txt").write_text(candidate,encoding="utf-8")
            bad=failures(fn,visible())
            row={"attempt":i,"visible_passed":len(visible())-len(bad),"visible_total":len(visible())}
            if bad:
                feedback="Failing public cases: "+json.dumps(bad)
            else:
                # Holdout stays out of the model conversation.
                bad_holdout=failures(fn,holdout())
                row["holdout_passed"]=len(holdout())-len(bad_holdout)
                row["holdout_total"]=len(holdout())
                if bad_holdout:
                    row["status"]="HOLDOUT_FAILED";rows.append(row);break
                status=transact(out,candidate,postcheck=postcheck)
                row["status"]=status;rows.append(row)
                if status=="ACTIVATED_IN_ISOLATION":
                    (out/"candidate.diff").write_text("".join(difflib.unified_diff(BASELINE.splitlines(True),candidate.splitlines(True),fromfile="before.py",tofile="candidate.py")),encoding="utf-8")
                break
            rows.append(row)
        except Exception as e:
            feedback=type(e).__name__+": "+str(e)[:200]
            rows.append({"attempt":i,"error":feedback})
        history=base+([{"role":"assistant","content":json.dumps({"source":candidate})}] if isinstance(candidate,str) and len(candidate)<=2500 else [])+[{"role":"user","content":feedback+". Return complete revised function."}]
    result={"model":MODEL,"target":"SDK_HTTP_ERROR_DIAGNOSIS","baseline_failures":len(baseline_errors),
            "status":status,"attempts":rows,"active_sha256":digest(active.read_text(encoding="utf-8")),
            "trace_regression_cases":len(trace_cases()),"real_archive_requested":real_repo is not None,"real_archive_probes":len(archive_rows),"production_modified":False,"audit_certified":False}
    atomic(out/"metrics.json",json.dumps(result,indent=2))
    print("SOURCE_REPAIR",json.dumps(result),flush=True)
    return result

def self_test():
    import inspect
    stable=inspect.getsource(sdk_dependency)
    assert failures(compile_policy(BASELINE),visible())
    assert not regression(compile_policy(stable))
    for bad in ("def sdk_dependency(failed_paths,http_error_paths):\n return __import__('os')",
                "def sdk_dependency(failed_paths,http_error_paths):\n return failed_paths.__class__",
                "def sdk_dependency(failed_paths,http_error_paths):\n return any(x for x in failed_paths for y in http_error_paths)"):
        try:compile_policy(bad)
        except ValueError:pass
        else:raise AssertionError("Unsafe source accepted")
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"repair"
        result=repair(out,infer=lambda _:stable)
        assert result["status"]=="ACTIVATED_IN_ISOLATION"
        active=out/"active-policy.py";before=active.read_bytes()
        alternative='def sdk_dependency(failed_paths,http_error_paths):\n return any("/sdk_bundle/" in s or "/crazygames-sdk-v" in s for s in http_error_paths+failed_paths)\n'
        assert transact(out,alternative,postcheck=lambda _:[{"forced":"regression"}])=="ROLLED_BACK"
        assert active.read_bytes()==before
        assert transact(out,BASELINE)=="REJECTED_BEFORE_ACTIVATION"
        assert active.read_bytes()==before
    print("PASS: real diagnostic regression, restricted interpreter, activation, rejection and byte-identical rollback")
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--out",type=Path);p.add_argument("--real-repo",type=Path);a=p.parse_args()
    if a.self_test:self_test();return
    if not a.out:p.error("out required")
    if repair(a.out,real_repo=a.real_repo)["status"]!="ACTIVATED_IN_ISOLATION":raise SystemExit(1)
if __name__=="__main__":main()
