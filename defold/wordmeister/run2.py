exec(open('test.py').read().split('try:')[0])
try:
 wait("armed")
 P("newtake").mkdir(exist_ok=True)
 marks={0,65,102,154,228,322,672,764,1050,1090,1130,1165,1220,1240}
 marks.update(range(154,161));marks.update(range(222,229));marks.update(range(228,261,4))
 for t in (371,431,492,552,612):marks.update(range(t,t+29))
 for n in range(196):
  cmd(n);wait('seen',n);shot().save(f'newtake/{n}.png',compress_level=1)
 cmd(1300);proc.wait(timeout=5)
finally:
 if proc.poll()==None:proc.kill()
