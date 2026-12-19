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
    env=dict(os.environ, HOME=str(out.resolve()), LIBGL_ALWAYS_SOFTWARE='1', ALSOFT_DRIVERS='null')
    engine_log=out/'engine.log'
    with engine_log.open('wb') as stream:
        proc=sp.Popen([str(exe.resolve())],cwd=exe.parent,env=env,stdout=stream,stderr=sp.STDOUT)
    try:
        until=time.monotonic()+15
        while time.monotonic()<until:
            if proc.poll() is not None: raise RuntimeError('engine exited '+str(proc.returncode))
            try:
                win=get('search','--onlyvisible','--pid',proc.pid).splitlines()[-1]
                break
            except (sp.CalledProcessError,IndexError):
                try:
                    win=get('search','--onlyvisible','--name',config['name']).splitlines()[-1]
                    break
                except (sp.CalledProcessError,IndexError): time.sleep(.2)
        else: raise RuntimeError('window missing')
        get('windowmove',win,0,0)
        get('windowfocus',win)
        time.sleep(1)
        w,h=config['size']
        assert get('getwindowgeometry',win).find(f'{w}x{h}')>=0
        frames={}
        for name,*xy in config['steps']:
            if xy:
                get('mousemove',*xy)
                time.sleep(.15)
                get('mousedown',1)
                time.sleep(.16)
                get('mouseup',1)
            time.sleep(.45)
            im=ImageGrab.grab(bbox=(0,0,w,h),xdisplay=os.environ['DISPLAY']).convert('RGB')
            im.save(out/(name+'.png'))
            frames[name]=np.asarray(im)
        if project.name=='demo' and out.name=='run1':
            import base64
            data=base64.b64encode((out/'start.png').read_bytes()).decode()
            for i in range(0,len(data),3000): print('PREVIEW',i,data[i:i+3000])
        for key in ['same','different']:
            for a,b in config[key]:
                if np.array_equal(frames[a],frames[b])!=(key=='same'):
                    raise ValueError(f'{key} assertion failed {a} -> {b}')
        return frames
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=10)
        print([l for l in engine_log.read_text(errors='replace').splitlines() if 'INPUT' in l])
        errors=[line for line in engine_log.read_text(errors='replace').splitlines() if 'ERROR:SCRIPT:' in line or 'ERROR:GAMESYS:' in line]
        if errors: raise RuntimeError(errors[:4])
if __name__=='__main__':
    project,bundle,out=map(Path,sys.argv[1:4])
    config=json.loads((project/'qa.json').read_text())
    import re
    names=[s[0] for s in config['steps']]
    if len(set(names))!=len(names) or not all(re.fullmatch(r'[A-Za-z0-9_-]+',n) for n in names): raise ValueError('invalid state names')
    if not config['different'] or not config['same'] or min(config['grid'])<1: raise ValueError('missing assertions or invalid grid')
    exe=next(p for p in bundle.rglob(config['name']+'.x86_64') if p.is_file() and os.access(p,os.X_OK))
    control=np.full((256,256,3),64,dtype=np.uint8)
    altered=control.copy()
    altered[:64,:64]=164
    negative=measure(control,altered,[4,4])
    assert negative['whole']>0.95 and not negative['passed']
    print('NEGATIVE_QA',json.dumps(dict(whole=negative['whole'],worst=min(negative['regions']),rejected=True)))
    a=capture(exe,config,out/'run1')
    b=capture(exe,config,out/'run2')
    scores={k:measure(a[k],b[k],config['grid']) for k in a}
    report=dict(project=config['name'],binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),mode='repeatability',reference_verified=False,scores=scores)
    if config.get('reference'):
        manifest=json.loads((project/config['reference']).read_text())
        if set(manifest['frames'])!=set(a): raise ValueError('incomplete reference')
        comparisons={}
        for name,digest in manifest['frames'].items():
            png=project/'reference'/(name+'.png')
            if hashlib.sha256(png.read_bytes()).hexdigest()!=digest: raise ValueError('reference digest mismatch')
            ref=np.asarray(Image.open(png).convert('RGB'))
            if ref.shape!=a[name].shape: raise ValueError('resolution mismatch')
            comparisons[name]=measure(ref,a[name],config['grid'])
        report.update(mode='regression',reference_verified=all(v['passed'] for v in comparisons.values()),comparisons=comparisons)
        print('REFERENCE_QA',json.dumps(dict(frames=len(comparisons),passed=report['reference_verified'],minimum=min(min([v['whole']]+v['regions']) for v in comparisons.values()))))
    (out/'report.json').write_text(json.dumps(report,indent=2))
    print("NATIVE_QA",json.dumps(dict(frames=len(scores),min_ssim=min(v['whole'] for v in scores.values()),regions=sum(len(v['regions']) for v in scores.values()),assertions=2*(len(config['same'])+len(config['different'])),reference_verified=False)))
    if config.get('reference') and not report['reference_verified']: raise ValueError('reference regression')
    assert all(v['passed'] for v in scores.values())

    if project.name=='demo':
        import base64
        for png in sorted((out/'run1').glob('*.png')):
            data=base64.b64encode(png.read_bytes()).decode()
            for i in range(0,len(data),3000): print('QA_PNG',png.stem,i,data[i:i+3000])
            print('QA_HASH',png.stem,hashlib.sha256(png.read_bytes()).hexdigest())
