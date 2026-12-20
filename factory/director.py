"""One coordinator, six isolated process lanes. Run from repository root."""
import csv, hashlib, importlib, json, os, re, shutil, subprocess, sys
import tempfile, time
from quality import level
from decisions import decide
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
REV = 'f7ac7767a44c0ad75e7d120ea5089da53a5cadf4'
REMOTE = 'https://raw.githubusercontent.com/jessicacarter9955/games/' + REV + '/'
WORKERS = {'w1': '1', 'w2': '2', 'w3': '23', 'w4': '1234', 'w5': '5', 'w6': '16'}
def compact(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def sha(v):
    return hashlib.sha256(compact(v).encode()).hexdigest()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix('.tmp')
    t.write_text(compact(v)+'\n',encoding='utf-8')
    os.replace(t,p)
def read(p,default):
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else default

def manifest():
    rows=read(BASE/'manifest.json',[])
    if not rows or sorted(x['id'] for x in rows)!=list(range(1,len(rows)+1)):
        raise ValueError('Non-unique or unassigned ids')
    if len(set(r['path'] for r in rows))!=len(rows):
        raise ValueError('Duplicate paths')
    for r in rows:
        path=Path(r['path'])
        if (path.is_absolute() or '..' in path.parts or path.suffix!='.zip'
            or not re.fullmatch('[a-z0-9-]+',r['slug'])
            or not 0<r['size']<=128*1024**2 or not re.fullmatch('[a-f0-9]{64}',r['sha256'])):
            raise ValueError('Invalid source')
    return rows

def obtain(row,root,local):
    path=root/row['path']
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Invalid source path')
    if not path.exists():
        if local:
            raise FileNotFoundError()
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix('.part')
        subprocess.run(['curl','-fsS','--proto','=https','--connect-timeout','12',
          '--max-time','90','--retry','2','--max-filesize',str(row['size']),
          '-o',str(tmp),REMOTE+quote(row['path'],safe='/')],check=True,
          timeout=285,capture_output=True)
        if tmp.stat().st_size!=row['size'] or digest(tmp)!=row['sha256']:
            raise ValueError('Source mismatch')
        tmp.replace(path)
    elif path.stat().st_size!=row['size'] or digest(path)!=row['sha256']:
        raise ValueError('Source mismatch')
    return path

def classify(row):
    if row.get('error'):
        return 'L0','Ripetere il controllo fallito • '+row['error']
    a,b,c,d,e,f=[row[k] for k in WORKERS]
    dim=a['dimension']
    if c['crc']!='ok' or not c['safe'] or c['count_ok'] is False:
        return 'L0','Isolare e controllare integrità e percorsi'
    if dim=='3d':
        return 'L0','Escludere dalla coda 2D'
    if dim=='review':
        return 'L0','Verificare identità e dimensione del gameplay'
    if row.get('overlay',{}).get('missing'):
        return 'L0','Recuperare la dipendenza mancante da una fonte autorizzata'
    if not b['entry']:
        return 'L0', ('Verificare player e build Unity' if b.get('unity') else
          'Reperire HTML di avvio documentato' if b.get('expected') else 'Identificare ingresso o build originale')
    if c.get('missing'):
        return 'L0','Controllare riferimenti locali mancanti'
    if d['status']=='responsive':
        return 'L0','Verificare una mossa con punteggio e un riavvio'
    if d['status']=='rendered':
        return 'L0','Confermare che la schermata sia giocabile'
    return 'L0','Diagnosticare avvio e dipendenze del browser'

def codes():
    # Tool versions affect the browser and signature tests, not editorial decisions.
    import importlib.metadata as md
    def version(n):
        try:return md.version(n)
        except md.PackageNotFoundError:return 'missing'
    core=[digest(BASE/'director.py'),sys.version_info[:2]]
    extra={'w4':[version('playwright'),version('Pillow'),os.getenv('BROWSER_VERSION','local')],
           'w5':[shutil.which('apksigner')]}
    return {w:sha([core,extra.get(w),[digest(BASE/f'w{i}.py') for i in deps]]) for w,deps in WORKERS.items()}

def one(w,row,path):
    try:
        if w=='w4':
            import w1,w2,w3
            if w1.analyze(row,path)['dimension']=='3d':
                return {'status':'skipped','reason':'Esclusione prudenziale 3D'}
            if not w2.analyze(row,path)['entry']:
                return {'status':'skipped','reason':'Ingresso giocabile non identificato'}
            with ZipFile(path) as z:
                if w3._paths(z.infolist())[0]:
                    return {'status':'skipped','reason':'Percorsi ZIP in quarantena'}
            # Hard timeout separate from the page-level deadlines.
            proc=subprocess.run([sys.executable,str(BASE/'director.py'),'--probe',compact(row),str(path)],
                 timeout=48,check=True,capture_output=True,text=True,
                 env={k:os.environ[k] for k in ('PATH','LANG','TMPDIR','HOME','PYTHONPATH','FACTORY_CHROME') if k in os.environ})
            res=json.loads(proc.stdout)
        else:
            res=importlib.import_module(w).analyze(row,path)
        if not isinstance(res,dict) or len(compact(res))>8192:raise ValueError('Unexpected response')
        return res
    except Exception as exc:
        return {'fault':type(exc).__name__}

def lane(w,tasks,folder,ready):
    output=folder/(w+'.json')
    ledger={}
    start=time.monotonic()
    (folder/(w+'.ready')).touch()
    for _ in range(500):
        if ready.exists():break
        time.sleep(.02)
    def single(t):
        result=one(w,t['item'],Path(t['path']))
        return str(t['item']['id']),result
    with ThreadPoolExecutor(2 if w=='w4' else 1) as pool:
        for i,res in pool.map(single,tasks):
            ledger[i]=res
            save(output,ledger)
    save(output,ledger)
    save(folder/(w+'.stats'),{'seconds':round(time.monotonic()-start,2),'jobs':len(tasks),'pid':os.getpid()})

def run_lanes(tasks,folder):
    ready=folder/'go'
    processes={}
    for w in WORKERS:
        file=folder/(w+'.in')
        save(file,tasks[w])
        processes[w]=subprocess.Popen([sys.executable,str(BASE/'director.py'),'--lane',w,str(folder)])
    deadline=time.monotonic()+12
    while time.monotonic()<deadline and len(list(folder.glob('*.ready')))<6:
        time.sleep(.04)
    ready.touch()
    stats={}
    deadline=time.monotonic()+1150
    for w,p in processes.items():
        try:p.wait(timeout=max(1,deadline-time.monotonic()))
        except subprocess.TimeoutExpired:p.kill();p.wait()
        stats[w]=read(folder/(w+'.stats'),{'exit':p.returncode})
    return {w:read(folder/(w+'.json'),{}) for w in WORKERS},stats

def build(source,local,out,overlay_root=None,refresh=()):
    begin=time.monotonic()
    rows=manifest()
    codeset=codes()
    previous=read(out/'state.json',{})
    known=previous.get('records',{})
    source=source.resolve()
    overlays={}
    if overlay_root:
        import overlay
        with (overlay_root/'dependencies.csv').open() as f:
            for r in csv.DictReader(f):
                overlays.setdefault(r['game'],[]).append(r)
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        def plan(row):
            rid=str(row['id'])
            prior=known.get(rid,{})
            sig=[REV,row]
            if row['slug'] in overlays:
                pkg=overlay_root/'packages'/(row['slug']+'.zip')
                sig.extend([overlays[row['slug']],digest(pkg) if pkg.exists() else None,digest(BASE/'overlay.py')])
            base=sha(sig)
            item={**row,'key':base,'versions':codeset}
            pending=[]
            for w in WORKERS:
                if (prior.get('key')==base and w in prior and not prior[w].get('fault')
                    and prior[w].get('status')!='error'
                    and prior.get('versions',{}).get(w)==codeset[w]
                    and w not in refresh and 'all' not in refresh):
                    item[w]=prior[w]
                else:pending.append(w)
            if not pending:
                for k in ('overlay','effective_sha256','effective_files'):
                    if k in prior:item[k]=prior[k]
                return item,None,[]
            try:
                path=obtain(row,source,local)
                if row['slug'] in overlays:
                    pkg=overlay_root/'packages'/(row['slug']+'.zip')
                    target=folder/(rid+'.zip')
                    result=overlay.rebuild(row,path,overlay_root,target)
                    item['overlay']={k:result[k] for k in ('verified','missing','added')}
                    if result['added']:path=target
                    if not pkg.exists():raise FileNotFoundError()
                    item['effective_sha256']=digest(path)
                    with ZipFile(path) as z:item['effective_files']=sum(not n.is_dir() for n in z.infolist())
                return item,{'path':str(path),'item':{**row,'files':item.get('effective_files',row['files'])}},pending
            except Exception as e:
                item['error']='input/'+type(e).__name__
                return item,None,pending
        with ThreadPoolExecutor(6) as pool:plans=list(pool.map(plan,rows))
        tasks={w:[t for _,t,p in plans if t and w in p] for w in WORKERS}
        data,stats=run_lanes(tasks,folder)
    records={};changes=[]
    proofs=read(BASE/'proofs.json',{})
    annotations=read(BASE/'observations.json',{})
    for item,t,pending in plans:
        i=str(item['id'])
        if t:
            for w in pending:
                res=data[w].get(i,{'fault':'WorkerIncomplete'})
                item[w]=res
                if res.get('fault') or res.get('status')=='error':
                    item['error']=w+'/'+res.get('fault',res.get('reason','error'))
        _,item['next']=classify(item)
        item['level']=level(item,proofs)
        decide(item,annotations)
        if item!=known.get(i):changes.append(int(i))
        records[i]=item
    failures=[int(i) for i,r in records.items() if r.get('error')]
    summary={'count':len(rows),'unique':len({r['sha256'] for r in rows}),
      'changed':changes,'errors':failures,'workers':stats,
      'cache_hits':sum(6-len(k) for _,_,k in plans),
      'loaded':sum(t is not None for _,t,_ in plans),'seconds':round(time.monotonic()-begin,3)}
    save(out/'state.json',{'source':REV,'records':records})
    save(out/'metrics.json',summary)
    save(out/'changes.json',[records[str(i)] for i in changes])
    print('FACTORY',compact(summary),flush=True)
    import report
    report.write(list(records.values()),summary,out/'Inventario-69.xlsx')
    return summary

if __name__=='__main__':
    if sys.argv[1:2]==['--probe']:
        import w4
        print(compact(w4.analyze(json.loads(sys.argv[2]),Path(sys.argv[3]))))
    elif sys.argv[1:2]==['--lane']:
        w=sys.argv[2];folder=Path(sys.argv[3])
        lane(w,read(folder/(w+'.in'),[]),folder,folder/'go')
    else:
        import argparse
        ap=argparse.ArgumentParser()
        ap.add_argument('--archives',type=Path,required=True)
        ap.add_argument('--local',action='store_true')
        ap.add_argument('--overlay',type=Path)
        ap.add_argument('--out',type=Path,default=Path('factory-results'))
        ap.add_argument('--refresh',nargs='*',choices=(*WORKERS,'all'),default=[])
        args=ap.parse_args()
        refresh=args.refresh or read(BASE/'request.json',{}).get('refresh',[])
        if set(refresh)-set(WORKERS)-{'all'}:raise ValueError('Unknown lane')
        build(args.archives,args.local,args.out,args.overlay,refresh)
