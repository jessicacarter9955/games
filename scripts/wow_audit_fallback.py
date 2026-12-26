from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,argparse
parser=argparse.ArgumentParser(description='Install explicitly temporary audit graphics for missing WoW v119 assets; no overwrite')
parser.add_argument('entry_root',type=Path)
d=parser.parse_args().entry_root.resolve()
assert (d/'game.js').is_file() and (d/'assets').is_dir(), 'Pass the local version 119 entry directory'
a=d/'assets';spec={}
def rounded(fill,outline):
 im=Image.new('RGBA',(128,128));ImageDraw.Draw(im).rounded_rectangle((3,3,124,124),radius=13,fill=fill,outline=outline,width=4);return im
spec['BoxBg.png']=rounded((35,42,48,180),(255,255,255,90))
spec['boxBackgroundFrame.png']=rounded((0,0,0,0),(255,255,255,210))
im=Image.new('RGBA',(256,256));dr=ImageDraw.Draw(im);dr.line((70,210,170,95),fill='#94653e',width=36);dr.rounded_rectangle((104,48,224,103),radius=8,fill='#a9b4c0',outline='#454e56',width=5);spec['hammer.png']=im
im=Image.new('RGBA',(256,256));ImageDraw.Draw(im).ellipse((12,12,244,244),outline='#ffcc66',width=12);spec['hammerRing.png']=im
im=Image.new('RGB',(1024,1366),(61,73,80));dr=ImageDraw.Draw(im);dr.text((20,20),'AUDIT - ORIGINAL BACKGROUND MISSING',fill='white');spec['backgrounds/egypt_01.jpg']=im
rows=[]
for n,im in spec.items():
 f=a/n
 if f.exists():print('PRESERVED',n);continue
 f.parent.mkdir(parents=True,exist_ok=True)
 with f.open('xb') as out:im.save(out,format='JPEG' if n.endswith('.jpg') else 'PNG')
 rows.append({'file':n,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'kind':'temporary generated audit placeholder'})
 print('FALLBACK',n,im.size,flush=True)
m=d/'_2night_audit_placeholders.json'
if rows:
 old=json.loads(m.read_text()) if m.exists() else []
 m.write_text(json.dumps(old+rows,indent=2),encoding='utf8')
print('ORIGINAL ZIP UNCHANGED; five missing images only',flush=True)
