"""Reconcile historical QA and test applicability of the known Guess Their Answer repair.
No downloading game assets, no applying changes to tracked source, no SDK bypass."""
import ast,collections,hashlib,json,pathlib,re,sys,zipfile
HIST=pathlib.Path("historical")
ID=lambda p:re.sub("[^a-z0-9]","",str(pathlib.PurePosixPath(p).with_suffix("")).lower())
def load(path):return json.loads(path.read_text())
def repair_spec():
    tree=ast.parse((HIST/"scripts/repair_known_local_game_errors.py").read_text())
    node=next(x.value for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="REPAIRS" for t in x.targets))
    item=next(v for k,v in zip(node.keys,node.values) if ast.literal_eval(k)=="triviaguesstheiranswers")
    return {ast.literal_eval(k):ast.literal_eval(v) for k,v in zip(item.keys,item.values) if ast.literal_eval(k) in ("old","new")}
def main():
    receipt=load(pathlib.Path(sys.argv[1]))
    assert receipt["scope"]=="OFFLINE_BOOTSTRAP_SMOKE_ONLY" and receipt["run_id"]=="49951975011"
    history=HIST/"reskinner/gameplay-qa"
    counts=collections.Counter();known={}
    for row in receipt["archives"]:
        ident=ID(row["path"])
        f=history/(ident+".json")
        if not f.is_file():counts["no_prior_receipt"]+=1;continue
        d=load(f);assert d["id"]==ident
        counts["prior_receipt_found"]+=1
        if d.get("gameplayVerified") is True:counts["historically_gameplay_verified"]+=1
        if d.get("latestGameplayRetest",{}).get("gameplayVerified") is True:counts["historical_interaction_retest"]+=1
        if row["status"]!="HTML_LOADED_INCOMPLETE":continue
        counts["incomplete_with_prior_receipt"]+=1
        if d.get("binaryRepairRetest"):counts["prior_binary_repair"]+=1
        if d.get("assetRecoveryRetest"):counts["prior_asset_recovery"]+=1
        errors=d.get("diagnostics",{}).get("pageErrors",[])
        if isinstance(errors,list) and any("crazygames" in str(e).lower() for e in errors):counts["prior_sdk_error"]+=1
        known[ident]=d
    r=next(x for x in receipt["archives"] if ID(x["path"])=="triviaguesstheiranswers")
    p=pathlib.Path(r["path"]);assert p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==r["sha256"]
    spec=repair_spec();old=spec["old"].encode();new=spec["new"].encode()
    report=known["triviaguesstheiranswers"]["binaryRepairRetest"]
    base=report["baseline"]["sha256"];fixed=report["repair"]["sha256"]
    outcome={"patch":"SOURCE_FILE_ABSENT","wasm":"SOURCE_FILE_ABSENT","private_repaired_binary_available":False}
    host=r["entry"].split("/",1)[0]+"/"
    with zipfile.ZipFile(p) as z:
        names=[i.filename for i in z.infolist() if i.filename.startswith(host)]
        js=[n for n in names if n.endswith("/__game-scripts.js")]
        if len(js)==1:
            raw=z.read(js[0])
            if raw.count(old)==1 and raw.count(new)==0:
                candidate=raw.replace(old,new,1)
                assert candidate.count(old)==0 and candidate.count(new)==1 and candidate.replace(new,old,1)==raw
                outcome["patch"]="EXACT_PRIOR_FIX_APPLICABLE_IN_MEMORY"
            elif raw.count(old)==0 and raw.count(new)==1:outcome["patch"]="ALREADY_APPLIED"
            else:outcome["patch"]="SOURCE_VARIANT_NOT_MATCHED"
        elif len(js)>1:outcome["patch"]="AMBIGUOUS_SOURCE"
        binary=[n for n in names if n.endswith("/"+report["repair"]["path"])]
        if len(binary)==1:
            raw=z.read(binary[0]);sha=hashlib.sha256(raw).hexdigest()
            outcome["wasm"]="KNOWN_BAD_ORIGINAL" if sha==base else "KNOWN_REPAIRED_BINARY" if sha==fixed and raw.startswith(b"\0asm") else "OTHER_BINARY_VARIANT"
            outcome["private_repaired_binary_available"]=outcome["wasm"]=="KNOWN_REPAIRED_BINARY"
        elif len(binary)>1:outcome["wasm"]="AMBIGUOUS_SOURCE"
    print("CVP_HISTORICAL_REUSE_RECEIPT",json.dumps({"scope":"HISTORICAL_RECONCILIATION_AND_IN_MEMORY_PATCH_APPLICABILITY","counts":dict(counts),"guess_repair":outcome,"new_assets_recovered":0,"gameplay_certified":0,"modified_archives":0,"requires_authorized_private_source":not outcome["private_repaired_binary_available"]},sort_keys=True),flush=True)
if __name__=="__main__":main()
