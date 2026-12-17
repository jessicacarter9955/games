"""Deterministic handoff. No model inference, scheduler, asset transfer, or untrusted execution."""
import collections,hashlib,json,math,sys,unittest
def digest(d):
    return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def state(r,run):
    if r.get("scope")!="INPUT_RESPONSE_PROBE_ONLY" or str(r.get("run_id"))!=str(run) or r.get("source_run")!="49951975011" or r.get("predecessor")!="49956709858":raise ValueError("LINEAGE")
    if r.get("tested")!=4 or r.get("certified")!=0 or r.get("gameplay_verified")!=0:raise ValueError("SCOPE")
    rows=r["probes"]
    if len(rows)!=4 or dict(collections.Counter(p["status"] for p in rows))!=r["counts"]:raise ValueError("COUNT")
    if not set(r["counts"])<={"NO_CONFIRMED_INPUT_RESPONSE","INPUT_RESPONSE_CANDIDATE","PROBE_FAILED"}:raise ValueError("STATUS")
    for p in rows:
        if p.get("gameplay_certified") is not False:raise ValueError("CERTIFICATION")
        if len(p["input_probes"])>2 or len(p["idle_deltas"])>3:raise ValueError("PROBE")
        for n in p["idle_deltas"]+[x["delta"] for x in p["input_probes"]]:
            if isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n) or not 0<=n<=255:raise ValueError("METRIC")
        if p["status"]=="INPUT_RESPONSE_CANDIDATE" and (len(p["input_probes"])!=2 or p["page_errors"] or not all(x["delta"]>max(p["idle_deltas"]+[.5])*1.5 for x in p["input_probes"])):raise ValueError("FALSE_POSITIVE")
    data={"schema":1,"scope":"PUBLIC_AGGREGATE_HANDOFF_ONLY","source_run":str(run),"source_digest":digest(r),"counts":r["counts"],"input_observations":sum(len(p["input_probes"]) for p in rows),"certified":0,"route":"MODEL_DECISION_REQUIRED","hold_reasons":["GPU_HARD_BUDGET_UNVERIFIED","PRIVATE_EXECUTOR_AUTHORIZATION_UNVERIFIED","ASSET_RIGHTS_UNVERIFIED"],"no_repeat_source":True,"dispatch_gpu":False}
    return {"data":data,"digest":digest(data)}
class Test(unittest.TestCase):
    def setUp(self):
        p={"status":"NO_CONFIRMED_INPUT_RESPONSE","gameplay_certified":False,"idle_deltas":[0],"input_probes":[{"delta":0}],"page_errors":0}
        self.r={"scope":"INPUT_RESPONSE_PROBE_ONLY","run_id":"1","source_run":"49951975011","predecessor":"49956709858","tested":4,"certified":0,"gameplay_verified":0,"probes":[p.copy() for i in range(4)],"counts":{"NO_CONFIRMED_INPUT_RESPONSE":4}}
    def test_digest(self):self.assertEqual(state(self.r,1),state(self.r,1))
    def test_hold(self):self.assertFalse(state(self.r,1)["data"]["dispatch_gpu"])
    def test_stale(self):self.assertRaises(ValueError,state,self.r,2)
    def test_certification(self):self.assertRaises(ValueError,state,dict(self.r,certified=1),1)
    def test_count(self):self.assertRaises(ValueError,state,dict(self.r,counts={}),1)
    def test_false_positive(self):
        self.r["probes"][0]["status"]="INPUT_RESPONSE_CANDIDATE";self.r["counts"]={"NO_CONFIRMED_INPUT_RESPONSE":3,"INPUT_RESPONSE_CANDIDATE":1}
        self.assertRaises(ValueError,state,self.r,1)
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--receipt":
        d=state(json.load(open(sys.argv[2])),sys.argv[3])
        with open(sys.argv[4],"w") as f:json.dump(d,f,sort_keys=True)
        print("CVP_NATIVE_HANDOFF",json.dumps(d,sort_keys=True),flush=True)
    else:unittest.main()
