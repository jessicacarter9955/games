"""Read-only inventory of existing tracked capture manifests; output aggregates only."""
import collections,hashlib,json,pathlib,subprocess,sys
def readgit(ref,path):
    return subprocess.check_output(["git","show",ref+":"+path],timeout=20)
def inventory(receipt,ref):
    assert receipt["scope"]=="OFFLINE_BOOTSTRAP_SMOKE_ONLY" and receipt["run_id"]=="49951975011"
    rows=[r for r in receipt["archives"] if r["status"]=="HTML_LOADED_INCOMPLETE"]
    assert len(rows)==10
    counts=collections.Counter();host_files=0
    for r in rows:
        path=pathlib.PurePosixPath(r["path"])
        assert not path.is_absolute() and ".." not in path.parts
        manifest="extracted/"+str(path.with_suffix(""))+"/_game-capture-manifest.json"
        try:raw=readgit(ref,manifest)
        except subprocess.CalledProcessError:
            counts["MANIFEST_UNAVAILABLE"]+=1;continue
        d=json.loads(raw)
        if d.get("source_zip")!=r["path"] or d.get("zip_sha256")!=r["sha256"]:
            counts["MANIFEST_SOURCE_MISMATCH"]+=1;continue
        files=d.get("game_host_files")
        if type(files) is not int or files<0:raise ValueError("BAD_HOST_COUNT")
        host_files+=files
        counts["MATCHED_MANIFEST"]+=1
        counts["NONEMPTY_CAPTURE" if files else "EMPTY_CAPTURE"]+=1
        if d.get("capture_status")=="partial_or_unverified":counts["PARTIAL_OR_UNVERIFIED"]+=1
        elif d.get("capture_status")=="no_game_assets_captured":counts["NO_ASSETS_CAPTURED"]+=1
        else:counts["OTHER_CAPTURE_STATUS"]+=1
        # The manifest is from the same ZIP, so never claim it supplies missing files.
    assert sum(counts[k] for k in ("MANIFEST_UNAVAILABLE","MANIFEST_SOURCE_MISMATCH","MATCHED_MANIFEST"))==len(rows)
    return {"scope":"EXISTING_MANIFEST_INVENTORY_ONLY","source_run":"49951975011","diagnostics_run":"49954073375","inspected":len(rows),"counts":dict(counts),"declared_host_files":host_files,"new_assets_recovered":0,"rights_verified":False,"gameplay_verified":0,"certified":False}
if __name__=="__main__":
    d=json.load(open(sys.argv[1]));r=inventory(d,sys.argv[2])
    print("CVP_SOURCE_INVENTORY_RECEIPT",json.dumps(r,sort_keys=True),flush=True)
