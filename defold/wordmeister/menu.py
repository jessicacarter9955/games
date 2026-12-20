exec(open('test.py').read().split('try:')[0])
names=['title']+['avatar'+str(i) for i in range(8)]+['intro','turn','play','pause','resume','bag','closebag','swap','selected','cancel']+['help'+str(i) for i in range(9)]+['blank','assigned','reset','end']
d=P('menu'+os.environ['SCENARIO']);d.mkdir(exist_ok=True)
try:
 wait('armed')
 for i,n in enumerate(names):
  if i>19 and os.environ['SCENARIO']=='3':break
  cmd(i);wait('seen',i);shot().save(d/(n+'.png'))
 cmd(1300);proc.wait(timeout=5)
finally:
 if proc.poll()==None:proc.kill()
