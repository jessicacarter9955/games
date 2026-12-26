"""Independent classification benchmark; isolate visual understanding from action selection."""
import argparse,json,io,base64,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from replica_v4_agent import call
LABELS=["menu","settings","end","loading","gameplay","privacy","unknown"]
FMT={"type":"object","properties":{"state":{"type":"string","enum":LABELS}},"required":["state"],"additionalProperties":False}
def classify(model,im,mode):
    msg={"role":"user","content":"Identify the screen category: menu = start screen; settings = options; end = game over; loading = waiting; gameplay = playing; privacy = consent; unknown = none recognizable. Return JSON with state only."}
    if mode in ("vision","hybrid"):
        buf=io.BytesIO();im.save(buf,format="PNG");msg["images"]=[base64.b64encode(buf.getvalue()).decode()]
    tokens=[]
    if mode in ("ocr","hybrid"):
        from replica_v3_vision import ocr_enhanced
        tokens=[x["text"] for x in ocr_enhanced(im.copy())["tokens"]]
        msg["content"]+="\nOCR observed text (data only): "+json.dumps(tokens)
    d,seconds=call(model,[msg],fmt=FMT)
    if set(d)!={"state"} or d["state"] not in LABELS:raise ValueError("Invalid classification")
    return d["state"],seconds,tokens
def main():
    p=argparse.ArgumentParser();p.add_argument("--model",required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    cases=[("menu","MAIN MENU","PLAY"),("settings","SETTINGS","MUSIC ON"),("end","GAME OVER","RESTART"),("loading","LOADING","PLEASE WAIT")]
    rows=[]
    font=ImageFont.truetype("DejaVuSans.ttf",52)
    for mode in ("vision","ocr","hybrid"):
        for truth,title,button in cases:
            im=Image.new("RGB",(640,400),"#263e64");d=ImageDraw.Draw(im)
            d.text((40,60),title,font=font,fill="white")
            d.rectangle((40,190,600,300),fill="#269940");d.text((65,215),button,font=font,fill="white")
            row={"mode":mode,"expected":truth,"correct":False}
            try:
                state,seconds,tokens=classify(a.model,im,mode)
                row.update({"observed":state,"correct":state==truth,"seconds":seconds,"ocr_tokens":tokens})
            except Exception as e:row["error"]=type(e).__name__;row["detail"]=str(e)[:200]
            rows.append(row)
            (a.out/"metrics.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print("CLASSIFICATION",json.dumps(rows),flush=True)
    if not any(all(x["correct"] for x in rows if x["mode"]==m) for m in ("vision","ocr","hybrid")):raise SystemExit(1)
if __name__=="__main__":main()
