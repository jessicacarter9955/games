"""Positive and adversarial end-to-end report/portal fixture; never deploys."""
import json
import tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from validate_replica_gate import PREASSEMBLY,sha256
from replica_portal import assemble,verify
from replica_portal_publisher import preflight
def put(path,obj):path.write_text(json.dumps(obj),encoding="utf-8")
def fixture(root,game):
    g=root/game;g.mkdir()
    build="synthetic-"+game
    im=Image.new("RGB",(640,360),"#334455");im.save(g/"native.png")
    ImageDraw.Draw(im).rectangle((30,30,140,100),outline="yellow",width=4);im.save(g/"annotated.png")
    put(g/"inventory.json",{"synthetic":True,"assets":[]})
    (g/"inventory.csv").write_text("id,path\n",encoding="utf-8")
    (g/"spec.md").write_text("# Synthetic fixture only\n",encoding="utf-8")
    put(g/"graph.json",{"reference_build_id":build,"nodes":[{"id":"menu"}],"transitions":[]})
    kinds=[("native","native.png","original_png"),("annotation","annotated.png","annotated_png"),
        ("json","inventory.json","inventory_json"),("csv","inventory.csv","inventory_csv"),
        ("spec","spec.md","defold_md"),("graph","graph.json","state_graph_json")]
    files=[]
    for ident,name,kind in kinds:
        row={"id":ident,"file":name,"kind":kind,"sha256":sha256(g/name),"approved_for_private_publication":True}
        if name.endswith(".png"):row["dimensions"]=[640,360]
        files.append(row)
    evidence=[{"file":x["file"],"sha256":x["sha256"]} for x in files]
    put(g/"gate-checkpoint.json",{"schema_version":2,"reference_build_id":build,"gates":[
        {"id":name,"reference_build_id":build,"status":"PASS","missing":[],"evidence":evidence} for name in PREASSEMBLY]})
    put(g/"publication-manifest.json",{"schema":1,"game":game,"title":"SYNTHETIC TEST ONLY "+game,
        "reference_build_id":build,"publication_reviewed":True,"revision":"a"*40,"files":files,
        "states":[{"id":"menu","label":"Synthetic menu","navigation":"Fixture","reviewed":True,"original":"native","annotated":"annotation"}]})
    return {"game":game,"checkpoint":game+"/gate-checkpoint.json","manifest":game+"/publication-manifest.json"}
def reject(fn):
    try:fn()
    except (ValueError,OSError,KeyError):return
    raise AssertionError("Invalid package accepted")
def main():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)/"evidence";root.mkdir()
        roster=root/"roster.json"
        games=[fixture(root,"fixtureold"),fixture(root,"fixturenew")]
        data={"schema":1,"reviewed":True,"revision":"a"*40,"games":games,"previous_games":["fixtureold"]}
        put(roster,data)
        assert preflight(root,roster)["status"]=="READY_FOR_ASSEMBLY"
        out=Path(d)/"package";idx=assemble(root,roster,out);assert len(idx["games"])==2
        assert verify(root,roster,out)["files"]==idx["files"]
        page=out/".vercel/output/static/index.html"
        assert "audits/fixtureold/index.html" in page.read_text()
        assert "audits/fixturenew/index.html" in page.read_text()
        native=out/".vercel/output/static/audits/fixtureold/evidence/native.png"
        assert sha256(native)==sha256(root/"fixtureold/native.png")
        original=native.read_bytes();native.write_bytes(b"tamper")
        reject(lambda:verify(root,roster,out));native.write_bytes(original)
        cp=root/"fixtureold/gate-checkpoint.json";doc=json.loads(cp.read_text());doc["gates"][0]["status"]="PARTIAL";put(cp,doc)
        assert preflight(root,roster)["status"]=="BLOCKED_GATES"
        reject(lambda:verify(root,roster,out))
        print("PASS: two synthetic complete reports, native image integrity, roster, tamper rejection and blocked-gate rejection")
if __name__=="__main__":main()
