"""Receipt-bound decision envelope; no network, inference, or automatic authorization."""
import hashlib,json,sys,unittest
IDENTITY={"provider":"modal-self-hosted","model":"ggml-org/GLM-5.3-Flash-GGUF","revision":"93ae818df1f051c6ae901ca798baf5e13be654b3","quantization":"Q2_K_S"}
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def count(x):
    if type(x) is not int or x<0 or x>1000000:raise ValueError("COUNT")
    return x
def envelope(r,run):
    if r["scope"]!="RUNTIME_DIAGNOSTIC_AGGREGATE_ONLY" or r["run_id"]!=str(run) or r["tested"]!=10 or r["certified"]!=0 or r["gameplay_verified"]!=0 or r["diagnostic_failures"]!=0:raise ValueError("RECEIPT_SCOPE")
    if sum(count(v) for v in r["counts"].values())!=10:raise ValueError("COUNT")
    missing={k:count(v) for k,v in r["missing_classes"].items()}
    errors={k:count(v) for k,v in r["error_classes"].items()}
    if not set(missing)<={"NOT_FOUND_IN_HOST_ARCHIVE","UNIQUE_CASE_MISMATCH","UNIQUE_BASENAME_CANDIDATE","AMBIGUOUS_BASENAME","SIZE_LIMIT"}:raise ValueError("MISSING_ENUM")
    if not set(errors)<={"WEBGL_OR_GPU","WASM_OR_ENGINE","NETWORK_OR_FETCH","UNDEFINED_OR_NULL","TYPE_OR_SYNTAX","CSP_OR_ORIGIN","OTHER_RUNTIME"}:raise ValueError("ERROR_ENUM")
    if sum(missing.values())!=count(r["request_classes"].get("missing",0)) or sum(errors.values())>count(r["page_errors"]):raise ValueError("COUNT_MISMATCH")
    choices=[]
    if missing.get("NOT_FOUND_IN_HOST_ARCHIVE",0):choices.append({"action":"AUTHORIZED_SOURCE_INVENTORY","priority":0,"observations":missing["NOT_FOUND_IN_HOST_ARCHIVE"]})
    if missing.get("UNIQUE_CASE_MISMATCH",0):choices.append({"action":"VERIFY_CASE_PATH_MAPPING","priority":0,"observations":missing["UNIQUE_CASE_MISMATCH"]})
    if errors:choices.append({"action":"ENGINE_DIAGNOSTIC_REVIEW","priority":0,"observations":sum(errors.values())})
    ledger={"scope":"AGGREGATE_ONLY","source_run":str(run),"source_digest":digest(r),"choices":choices,"model_identity":IDENTITY,"gameplay_certified":0}
    return {"ledger":ledger,"ledger_digest":digest(ledger),"dispatch":False,"state":"HOLD_GPU_HARD_BUDGET_UNVERIFIED","certified":False}
def validate_plan(e,plan,identity,authorization):
    if identity!=IDENTITY:raise ValueError("MODEL_IDENTITY")
    if set(plan)!={"ledger_digest","action"} or plan["ledger_digest"]!=e["ledger_digest"] or digest(e["ledger"])!=e["ledger_digest"]:raise ValueError("STALE_OR_SCHEMA")
    if plan["action"] not in [x["action"] for x in e["ledger"]["choices"]]:raise ValueError("ACTION")
    required=("authenticated_model_receipt","hard_budget_verified","executor_authorized","source_rights_verified","destination_verified")
    if any(authorization.get(k) is not True for k in required):raise ValueError("AUTHORIZATION")
    return {"action":plan["action"],"ledger_digest":plan["ledger_digest"],"eligible":True,"dispatch":False,"certified":False}
class Test(unittest.TestCase):
    def setUp(self):
        self.r={"scope":"RUNTIME_DIAGNOSTIC_AGGREGATE_ONLY","run_id":"1","tested":10,"certified":0,"gameplay_verified":0,"diagnostic_failures":0,"counts":{"HTML_LOADED_INCOMPLETE":10},"missing_classes":{"NOT_FOUND_IN_HOST_ARCHIVE":390},"error_classes":{"OTHER_RUNTIME":110},"request_classes":{"missing":390},"page_errors":110}
        self.e=envelope(self.r,1)
        self.p={"ledger_digest":self.e["ledger_digest"],"action":"AUTHORIZED_SOURCE_INVENTORY"}
        self.a={k:True for k in ("authenticated_model_receipt","hard_budget_verified","executor_authorized","source_rights_verified","destination_verified")}
    def test_receipt(self):self.assertEqual(len(self.e["ledger"]["choices"]),2)
    def test_hold(self):self.assertFalse(self.e["dispatch"])
    def test_good(self):self.assertTrue(validate_plan(self.e,self.p,IDENTITY,self.a)["eligible"])
    def test_no_budget(self):self.assertRaises(ValueError,validate_plan,self.e,self.p,IDENTITY,dict(self.a,hard_budget_verified=False))
    def test_no_rights(self):self.assertRaises(ValueError,validate_plan,self.e,self.p,IDENTITY,dict(self.a,source_rights_verified=False))
    def test_stale(self):self.assertRaises(ValueError,validate_plan,self.e,dict(self.p,ledger_digest="old"),IDENTITY,self.a)
    def test_wrong_model(self):self.assertRaises(ValueError,validate_plan,self.e,self.p,{},self.a)
    def test_injected_action(self):self.assertRaises(ValueError,validate_plan,self.e,dict(self.p,action="shell"),IDENTITY,self.a)
    def test_false_count(self):self.assertRaises(ValueError,envelope,dict(self.r,page_errors=2),1)
    def test_no_certification(self):self.assertFalse(validate_plan(self.e,self.p,IDENTITY,self.a)["certified"])
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--receipt":
        r=json.load(open(sys.argv[2]));e=envelope(r,sys.argv[3])
        print("CVP_DECISION_ENVELOPE",json.dumps(e,sort_keys=True),flush=True)
        if len(sys.argv)>4:
            with open(sys.argv[4],"w") as f:json.dump(e,f,sort_keys=True)
    else:unittest.main()
