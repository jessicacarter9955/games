"""Native Defold smoke and SSIM replay. Only run trusted public test projects."""
from pathlib import Path
import subprocess as sp, json, os, time, sys, hashlib
import numpy as np
from PIL import Image,ImageGrab
from skimage.metrics import structural_similarity as ssim

def measure(a,b,grid):
    def score(u,v):
        return float(ssim(u,v,channel_axis=2,data_range=255))
    rows,cols=grid
    H,W=a.shape[:2]
    regions=[]
    for r in range(rows):
        for c in range(cols):
            y=slice(r*H//rows,(r+1)*H//rows)
            x=slice(c*W//cols,(c+1)*W//cols)
            regions.append(score(a[y,x],b[y,x]))
    return dict(whole=score(a,b),regions=regions,passed=min([score(a,b)]+regions)>0.95)

def get(*args):
    return sp.check_output(['xdotool',*map(str,args)],text=True).strip()
def capture(exe,config,out):
    out.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ, HOME=str(out.resolve()), LIBGL_ALWAYS_SOFTWARE='1')
    proc=sp.Popen([str(exe.resolve())],cwd=exe.parent,env=env)
    try:
        until=time.monotonic()+15
        while time.monotonic()<until:
            if proc.poll() is not None: raise RuntimeError('engine exited '+str(proc.returncode))
            try:
                win=get('search','--onlyvisible','--pid',proc.pid).splitlines()[-1]
                break
            except (sp.CalledProcessError,IndexError):time.sleep(.2)
        else: raise RuntimeError('window missing')
        get('windowmove',win,0,0)
        get('windowfocus',win)
        time.sleep(1)
        w,h=config['size']
        assert get('getwindowgeometry',win).find(f'{w}x{h}')>=0
        frames={}
        for name,*xy in config['steps']:
            if xy:
                get('mousemove','--window',win,*xy)
                get('mousedown',1)
                time.sleep(.08)
                get('mouseup',1)
            time.sleep(.45)
            im=ImageGrab.grab(bbox=(0,0,w,h),xdisplay=os.environ['DISPLAY']).convert('RGB')
            im.save(out/(name+'.png'))
            frames[name]=np.asarray(im)
        for key in ['same','different']:
            for a,b in config[key]:
                if np.array_equal(frames[a],frames[b])!=(key=='same'):
                    raise ValueError(f'{key} assertion failed {a} -> {b}')
        return frames
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=10)
if __name__=='__main__':
    project,bundle,out=map(Path,sys.argv[1:4])
    config=json.loads((project/'qa.json').read_text())
    exe=next(p for p in bundle.rglob(config['name']) if p.is_file() and os.access(p,os.X_OK))
    a=capture(exe,config,out/'run1')
    b=capture(exe,config,out/'run2')
    scores={k:measure(a[k],b[k],config['grid']) for k in a}
    report=dict(project=config['name'],binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),mode='repeatability',reference_verified=False,scores=scores)
    (out/'report.json').write_text(json.dumps(report,indent=2))
    print("NATIVE_QA",json.dumps(dict(frames=len(scores),min_ssim=min(v['whole'] for v in scores.values()),regions=sum(len(v['regions']) for v in scores.values()),assertions=2*(len(config['same'])+len(config['different'])),reference_verified=False)))
    assert all(v['passed'] for v in scores.values())
