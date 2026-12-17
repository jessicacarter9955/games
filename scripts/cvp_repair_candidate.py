"""Build a transient candidate from already tracked inputs. No asset publishing or execution."""
import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
from cvp_reuse_historical_repairs import repair_spec,load,ID
def sha(data):return hashlib.sha256(data).hexdigest()
def run(args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    return p.returncode==0
def main():
    receipt=load(pathlib.Path(sys.argv[1]))
    assert receipt["run_id"]=="49951975011" and receipt["scope"]=="OFFLINE_BOOTSTRAP_SMOKE_ONLY"
    row=next(x for x in receipt["archives"] if ID(x["path"])=="triviaguesstheiranswers")
    archive=pathlib.Path(row["path"])
    assert sha(archive.read_bytes())==row["sha256"]
    report=load(pathlib.Path("historical/reskinner/gameplay-qa/triviaguesstheiranswers.json"))["binaryRepairRetest"]
    spec=repair_spec();old=spec["old"].encode();new=spec["new"].encode()
    host=row["entry"].split("/",1)[0]+"/"
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp)
        names=[n for n in z.namelist() if n.startswith(host)]
        js=[n for n in names if n.endswith("/__game-scripts.js")]
        wasm=[n for n in names if n.endswith("/"+report["repair"]["path"])]
        assert len(js)==len(wasm)==1
        raw=z.read(js[0]);original=z.read(wasm[0])
        assert sha(original)==report["baseline"]["sha256"]
        assert raw.count(old)==1 and raw.count(new)==0
        patched=raw.replace(old,new,1)
        assert patched.replace(new,old,1)==raw
        (root/"baseline.js").write_bytes(raw);(root/"candidate.js").write_bytes(patched)
        baseline_ok=run(["node","--check",str(root/"baseline.js")])
        candidate_ok=run(["node","--check",str(root/"candidate.js")])
        (root/"input.wat").write_bytes(original)
        output=root/"candidate.wasm"
        converted=run(["wat2wasm",str(root/"input.wat"),"-o",str(output)])
        valid=False;matches=False;candidate_bytes=0
        if converted and output.is_file():
            data=output.read_bytes();candidate_bytes=len(data)
            valid=data.startswith(b"\0asm") and run(["wasm-validate",str(output)]) and run(["node","-e","if(!WebAssembly.validate(require('fs').readFileSync(process.argv[1])))process.exit(1)",str(output)])
            matches=valid and sha(data)==report["repair"]["sha256"]
        result={"scope":"TRANSIENT_STATIC_REPAIR_CANDIDATE_ONLY","js_original_parse":baseline_ok,"js_candidate_parse":candidate_ok,"js_exact_fix":True,"wasm_conversion":converted,"wasm_binary_independently_valid":valid,"wasm_matches_historical_repair":matches,"wasm_candidate_bytes":candidate_bytes,"original_archives_modified":False,"asset_publication":False,"gameplay_certified":0,"next":"OFFLINE_CANDIDATE_AB_ALLOWED_ONLY_WITH_VERIFIED_SOURCE_RIGHTS" if valid and candidate_ok else "HOLD_MISSING_AUTHORIZED_BINARY"}
        assert sha(archive.read_bytes())==row["sha256"]
        print("CVP_REPAIR_CANDIDATE_RECEIPT",json.dumps(result,sort_keys=True),flush=True)
if __name__=="__main__":main()
