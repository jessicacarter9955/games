from pathlib import Path as P
from PIL import Image,ImageDraw
import re,zipfile,sys,shutil
if len(sys.argv)>1:
 z=zipfile.ZipFile(sys.argv[1])
 P('raw').mkdir(exist_ok=True)
 for s in z.namelist():
  if '/wordmeister/6/' in s and s.endswith(('.png','.ttf','.js','.ogg','.mp3')):(P('raw')/P(s).name).write_bytes(z.read(s))
for s in ('dict','assets'):P(s).mkdir(exist_ok=True)
js=P('raw/game.js').read_text()
a=re.findall(r'(\d+): "([A-Z ]{100,})"',js);assert [int(n) for n,_ in a]==list(range(2,16))
P('dict/en.txt').write_text('\n'.join(w for n,w in a))
shutil.copy('raw/PatuaOne-Regular.ttf','assets/')
for s in ['main_title','bg','star','white','red','green','yellow','blue','arrow','tilesbag','titlebar','bt_pause','bt_play','bt_select','bt_shuffle','bt_swap','bt_skip','bt_reset','bt_tutorial','bt_home','bt_continue','bt_replay']:
 shutil.copy('raw/'+s+'.png','assets/')
for s,w,h,n,key in [('letters_gray',28,28,27,'gray'),('bt_step',26,26,2,'nav'),('letters',28,28,27,'rack'),('letters_green',28,28,27,'you'),('letters_blue',28,28,27,'cpu'),('bt_audio',36,36,2,'audio'),('bt_close',25,25,2,'close'),('avatar-small',44,44,8,'small'),('avatar-big',75,75,8,'large'),('bt_step2',32,32,2,'step')]:
 im=Image.open('raw/'+s+'.png')
 for i in range(n):
  x=i*w%im.width;y=i*w//im.width*h
  im.crop((x,y,x+w,y+h)).save('assets/'+key+str(i)+'.png')
def panel(name,size,color,border=None,r=8,stroke=1):
 a=Image.new('RGBA',size);ImageDraw.Draw(a).rounded_rectangle((0,0,size[0]-1,size[1]-1),r,fill=color,outline=border,width=stroke);a.save('assets/'+name+'.png')
panel('log',(330,250),(0,0,30,177))
panel('user',(220,60),(0,0,0,115),r=5)
panel('active',(222,62),(0,0,0,115),(234,225,10,145),5)
panel('prompt',(304,204),(0,0,30,214),'yellow',10,3)
panel('frame',(378,224),(7,8,30,235))
a=Image.new('RGB',(368,174))
for i in range(174):ImageDraw.Draw(a).line((0,i,367,i),fill=tuple(round(x+(y-x)*i/173) for x,y in zip((239,247,255),(124,187,223))))
a.save('assets/fill.png')
panel('paused',(420,300),(2,2,25,178),r=10)
panel('dialog',(378,326),(2,2,30,192),r=6)
panel('results',(398,284),(2,2,30,230),r=6)
for h in [135,250,260,400]:
 a=Image.new('RGB',(368,h))
 for i in range(h):ImageDraw.Draw(a).line((0,i,367,i),fill=tuple(round(255+(y-255)*i/h) for y in (124,188,222)))
 a.save('assets/grad'+str(h)+'.png')
for i,(w,h) in enumerate([(240,114),(220,89),(180,89),(180,89),(210,89),(230,114),(180,114),(190,114)]):
 panel('help'+str(i),(w+4,h+4),(247,246,176),(5,48,5),10,5)
for key in ('button','fail','match','result','notify'):
 shutil.copy('raw/'+key+'.ogg','assets/')
 P('main/'+key+'.sound').write_text('sound: "/assets/'+key+'.ogg"\ngain: 0.35\n')
P('assets/tiles.atlas').write_text(''.join('images { image: "/'+str(x)+'" }\n' for x in sorted(P('assets').glob('*.png')))+'extrude_borders: 2\n')
import subprocess
font=subprocess.check_output(['fc-match','Times New Roman','-f','%{file}'],text=True)
assert 'LiberationSerif-Regular' in font,font
shutil.copy(font,'assets/body.ttf')
