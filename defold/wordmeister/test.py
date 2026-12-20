from pathlib import Path as P
import os,subprocess as sp,time,sys
from PIL import ImageGrab
def wait(f,n=None):
 start=time.monotonic()
 while not (P(f).exists() and (n==None or P(f).read_text().strip()==str(n))):
  if proc.poll()!=None or time.monotonic()-start>10:raise RuntimeError((f,n))
  time.sleep(.007)
for f in ('seen','armed','frame'):P(f).unlink(missing_ok=True)
def cmd(n):
 P('frame.tmp').write_text(str(n));P('frame.tmp').replace('frame')
def shot():
 return ImageGrab.grab(xdisplay=os.environ['DISPLAY']).crop((0,0,960,540))
proc=sp.Popen([str(next(P("out").rglob("*.x86_64")).resolve()),'--config=qa.scenario='+os.environ.get('SCENARIO','1')],env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE='1'),stdout=open('engine.log','w'),stderr=sp.STDOUT)
try:
 wait("armed")
 P('frames').mkdir(exist_ok=True)
 for i in [30,85,120,190,256,345,399,460,529,585,648,716,824,1050,1090,1130,1165,1220,1240]:
  cmd(i);wait('seen',i);shot().save('frames/%s.png'%i)
 cmd(1300);proc.wait(timeout=5)
finally:
 if proc.poll()==None:proc.kill()
