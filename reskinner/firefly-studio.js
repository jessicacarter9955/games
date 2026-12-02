// Firefly Studio: local job preparation, explicit web handoff, import.
// No credentials, unofficial endpoints, or automatic paid requests.
const KEY='2night.firefly.jobs.v1';
const PRESETS={
  'Icona':'Create an original premium casual game icon, sculpted glossy cartoon material, clean silhouette, centered, isolated, no lettering.',
  'Pulsante':'Create an original rounded casual game button, clear readable silhouette, polished cartoon material, front view, no lettering.',
  'Sfondo':'Create an original seamless-looking casual arcade background, clean composition, low visual clutter, no UI or text.',
  'Sprite':'Create an original game sprite, crisp silhouette, front view, isolated, preserve target proportions, no text.'
};
const el=(tag,text,parent)=>{const e=document.createElement(tag);if(text!==null)e.textContent=text;if(parent)parent.append(e);return e;};
function safeURL(raw){try{const u=new URL(raw,location.href);return u.origin===location.origin&&/^\/(extracted|local-mirror)\//.test(u.pathname)?u.href:null;}catch{return null;}}
function download(blob,name){const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),6000);}
function readJobs(){try{const x=JSON.parse(localStorage.getItem(KEY)||'[]');return Array.isArray(x)?x.filter(j=>j&&typeof j.id==='string'&&typeof j.prompt==='string'):[];}catch{return [];}}
function storeJob(job){const jobs=readJobs().filter(x=>x.id!==job.id);localStorage.setItem(KEY,JSON.stringify([job,...jobs].slice(0,100)));}
function imageFile(f){return f&&/^image\/(png|jpeg|webp)$/.test(f.type)&&f.size<=20*1024*1024;}
function dimension(blob){return createImageBitmap(blob).then(b=>{const size=[b.width,b.height];b.close();return size;});}
export function mountFirefly({getTarget,applyTarget}={}){
 const d=el('dialog',null,document.body);d.className='global-library';d.style.maxWidth='1100px';
 const head=el('header',null,d);el('h2','2Night · Firefly Studio',head);const close=el('button','Chiudi ×',head);close.onclick=()=>d.close();
 const info=el('p','Firefly Bridge V2: job locali, sessione Adobe esistente, solo zero crediti visibili. Generazioni archiviate nel repository privato tramite watcher locale. Modalità assistita sempre disponibile.',d);
 const status=el('p','Pronto.',d);status.setAttribute('role','status');
 const targetLabel=el('p','Nessun asset target.',d);
 const toolbar=el('div',null,d);toolbar.className='ga-toolbar';
 const field=(label,tag)=>el(tag,null,el('label',label,toolbar));
 const preset=field('Preset','select');for(const p of Object.keys(PRESETS))el('option',p,preset);
 const model=field('Modello desiderato (verifica sul sito)','input');model.value='GPT Image 2.6';
 const kind=field('Tipo asset','select');for(const p of ['image','video'])el('option',p,kind);
 const quality=field('Qualità esatta (label Firefly)','input');quality.value='High';
 const duration=field('Durata video (secondi)','input');duration.type='number';duration.min='1';duration.max='60';duration.value='5';duration.disabled=true;
 kind.onchange=()=>{duration.disabled=kind.value!=='video';};
 const ratio=field('Aspect ratio desiderato','select');for(const p of ['1:1','9:16','16:9','4:3','3:2'])el('option',p,ratio);
 const resolution=field('Risoluzione desiderata','select');for(const p of ['1K','2K','4K','480p','720p','1080p'])el('option',p,resolution);
 const unlimited=field('Politica crediti','select');for(const p of ['Solo combinazioni illimitate verificate sul sito','Verifica crediti prima di generare'])el('option',p,unlimited);
 const prompt=el('textarea',null,d);prompt.rows=4;prompt.style.width='100%';prompt.setAttribute('aria-label','Prompt');prompt.value=PRESETS.Icona;
 preset.onchange=()=>{prompt.value=PRESETS[preset.value];};
 const refActions=el('div',null,d);refActions.className='ga-actions';
 const add=el('button','Aggiungi screenshot / reference',refActions),clear=el('button','Svuota reference',refActions);
 const upload=el('input',null,refActions);upload.type='file';upload.accept='image/png,image/jpeg,image/webp';upload.multiple=true;upload.hidden=true;add.onclick=()=>upload.click();
 const grid=el('div',null,d);grid.className='ga-grid';
 const actions=el('div',null,d);actions.className='ga-actions';
 const copy=el('button','Copia prompt',actions),launch=el('button','Apri Firefly Web',actions),exportJob=el('button','Esporta job JSON',actions);
 const rightsLabel=el('label',null,d),rights=el('input',null,rightsLabel);rights.type='checkbox';rightsLabel.append(document.createTextNode(' Confermo di poter usare le reference selezionate con Adobe Firefly.'));
 const bridgeQueue=el('button','Invia a Firefly Bridge V2',actions),bundle=el('button','Esporta job completo V2',actions);
 const archiveLink=el('a','Apri catalogo GitHub privato',actions);archiveLink.href='https://github.com/jessicacarter9955/2night-replica-audits/blob/creative-assets/creative/catalog.json';archiveLink.target='_blank';archiveLink.rel='noopener noreferrer';
 const resultsTitle=el('h3','Risultati · archivio privato e importazione manuale',d);
 const resultActions=el('div',null,d);resultActions.className='ga-actions';
 const load=el('button','Importa risultati Firefly',resultActions);
 const resultFile=el('input',null,resultActions);resultFile.type='file';resultFile.accept='image/png,image/jpeg,image/webp';resultFile.multiple=true;resultFile.hidden=true;load.onclick=()=>resultFile.click();
 const results=el('div',null,d);results.className='ga-grid';
 const historyTitle=el('h3','Cronologia job (metadati locali)',d);const history=el('div',null,d);
 let refs=[],outputs=[],target=null,jobId=null;
 const tell=t=>{status.textContent=t;};
 function resetOutputs(){for(const r of outputs)URL.revokeObjectURL(r.url);outputs=[];results.replaceChildren();}
 function renderRefs(){
   grid.replaceChildren();
   for(const r of refs){const card=el('article',null,grid);card.className='ga-card';
     const pic=el('div',null,card);pic.className='ga-preview';const img=el('img',null,pic);img.src=r.url;img.alt=r.name;
     el('strong',r.name,card);const role=el('select',null,card);for(const p of ['Stile','Composizione','Asset originale','Screenshot'])el('option',p,role);role.value=r.role;role.onchange=()=>r.role=role.value;
     const dl=el('a','Scarica reference',card);dl.href=r.url;dl.download=r.name;const rem=el('button','Rimuovi',card);rem.onclick=()=>{if(r.local)URL.revokeObjectURL(r.url);refs=refs.filter(x=>x!==r);renderRefs();};
   }
 }
 function addAssets(assets){let skipped=0;for(const a of assets||[]){const url=safeURL(a.url);if(!url||a.kind!=='image'){skipped++;continue;}if(refs.length>=30){skipped++;continue;}if(!refs.some(r=>r.url===url))refs.push({url,name:String(a.name||'asset'),role:'Asset originale',local:false});}renderRefs();if(skipped)tell(skipped+' elementi non immagine, non locali o oltre il limite ignorati.');}
 upload.onchange=()=>{let skipped=0;for(const f of upload.files){if(!imageFile(f)||refs.length>=30){skipped++;continue;}refs.push({url:URL.createObjectURL(f),name:f.name,role:'Stile',local:true});}upload.value='';renderRefs();tell(skipped?skipped+' file ignorati (PNG/JPEG/WebP, max 20 MB, 30 reference).':'Reference aggiunte.');};
 clear.onclick=()=>{for(const r of refs)if(r.local)URL.revokeObjectURL(r.url);refs=[];renderRefs();};
 function renderHistory(){history.replaceChildren();for(const j of readJobs()){const row=el('div',null,history);row.className='ga-actions';el('span',j.createdAt+' · '+j.status+' · '+j.model+' · '+j.prompt.slice(0,60),row);const b=el('button','Riprendi impostazioni',row);b.onclick=()=>{prompt.value=j.prompt;model.value=j.model;ratio.value=j.ratio;resolution.value=j.resolution;kind.value=j.kind||'image';quality.value=j.quality||'High';duration.value=j.duration||5;duration.disabled=kind.value!=='video';unlimited.value=j.creditPolicy;jobId=null;tell('Impostazioni ripristinate. Reseleziona le reference; nessun file viene ripristinato automaticamente.');};}}
 function config(state){if(!prompt.value.trim())throw Error('Inserisci un prompt.');return {schemaVersion:1,id:jobId||crypto.randomUUID(),createdAt:new Date().toISOString(),status:state,provider:'firefly-web-assisted',kind:kind.value,quality:quality.value,duration:kind.value==='video'?Number(duration.value):null,prompt:prompt.value.trim(),model:model.value,ratio:ratio.value,resolution:resolution.value,creditPolicy:unlimited.value,refs:refs.map(r=>({name:r.name,role:r.role,url:r.local?null:r.url})),target:target?{gameId:target.gameId,path:target.path,version:target.version}:null};}
 function persist(state){const job=config(state);storeJob(job);jobId=job.id;renderHistory();return job;}
 copy.onclick=async()=>{try{await navigator.clipboard.writeText(prompt.value);tell('Prompt copiato.');}catch{prompt.focus();prompt.select();tell('Copia manualmente il testo selezionato.');}};
 launch.onclick=()=>{try{persist('handoff');const win=window.open('https://firefly.adobe.com/','_blank','noopener,noreferrer');tell('Firefly aperto/richiesto in una nuova scheda. Incolla il prompt, carica le reference scaricate e controlla modello, risoluzione e crediti prima di Generate.');}catch(e){tell(e.message);}};
 exportJob.onclick=()=>{try{const job=persist('prepared');download(new Blob([JSON.stringify(job,null,2)],{type:'application/json'}),'firefly-job-'+job.id+'.json');tell('Job esportato. Le immagini locali vanno scaricate separatamente.');}catch(e){tell(e.message);}};
 async function completeJob(){
   if(refs.length>12)throw Error('Massimo 12 reference per job Bridge.');
   if(refs.length&&!rights.checked)throw Error('Conferma i diritti delle reference.');
   let total=0;const images=[];
   for(const r of refs){if(!r.local&&!safeURL(r.url))throw Error('Reference non locale.');const response=await fetch(r.url);if(!response.ok)throw Error('Reference non disponibile: '+r.name);const blob=await response.blob();if(!imageFile(blob))throw Error('Reference non valida: '+r.name);total+=blob.size;if(total>4*1024*1024)throw Error('Massimo 4 MB complessivi: riduci le reference.');const data=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=no;reader.readAsDataURL(blob)});images.push({name:r.name,role:r.role,data})}
   jobId=null;const job={...config('prepared'),schemaVersion:2,provider:'firefly-web-bridge-v2',creditPolicy:'UI_ZERO_CREDITS_ONLY',rightsConfirmed:rights.checked,refs:images};
   if(!job.model.trim()||!job.quality.trim()||(job.kind==='video'&&(!Number.isFinite(job.duration)||job.duration<1||job.duration>60)))throw Error('Modello, qualità o durata non validi.');
   if(job.target){const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(job.target.gameId+'\u0000'+job.target.path));job.target.assetId='asset-'+Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,'0')).join('');job.target.screenId=target?.screenId||null}
   storeJob({...job,refs:images.map(({name,role})=>({name,role}))});jobId=job.id;renderHistory();return job;
 }
 bridgeQueue.onclick=async()=>{try{bridgeQueue.disabled=true;const job=await completeJob();const ack=await new Promise((ok,no)=>{const listener=e=>{if(e.source!==window||e.origin!==location.origin||e.data?.channel!=='2night-firefly-v2'||e.data?.type!=='QUEUE_ACK'||e.data?.id!==job.id)return;clearTimeout(timer);window.removeEventListener('message',listener);if(e.data.ok)ok(e.data);else no(Error(e.data.error||'Bridge error'))};const timer=setTimeout(()=>{window.removeEventListener('message',listener);no(Error('Nessuna conferma dal Bridge. Non reinviare alla cieca: controlla il popup o esporta JSON.'))},5000);window.addEventListener('message',listener);window.postMessage({channel:'2night-firefly-v2',type:'QUEUE',job},location.origin)});storeJob({...job,status:'queued',refs:job.refs.map(({name,role})=>({name,role}))});renderHistory();tell('Job '+job.id+' in coda. Apri Firefly e avvia Run selected/Run queue. I risultati saranno archiviati dal watcher GitHub.') }catch(e){tell(e.message)}finally{bridgeQueue.disabled=false}};
 bundle.onclick=async()=>{try{const job=await completeJob();download(new Blob([JSON.stringify(job,null,2)],{type:'application/json'}),'firefly-job-'+job.id+'.json');tell('Job V2 esportato, incluse reference autorizzate. Non condividerlo pubblicamente.')}catch(e){tell(e.message)}};
 function renderOutputs(){results.replaceChildren();for(const r of outputs){const card=el('article',null,results);card.className='ga-card';const box=el('div',null,card);box.className='ga-preview';const img=el('img',null,box);img.src=r.url;img.alt=r.file.name;el('strong',r.file.name,card);el('small',r.size.join(' × ')+' px',card);const a=el('a','Scarica risultato',card);a.href=r.url;a.download=r.file.name;
 const b=el('button','Applica alla variante selezionata',card);b.disabled=!target||target.locked||!applyTarget||r.file.type!=='image/png';b.onclick=async()=>{try{const now=getTarget?.();if(!now||now.gameId!==target.gameId||now.path!==target.path||now.version!==target.version||now.locked)throw Error('Seleziona lo stesso asset in una variante modificabile.');await applyTarget(r.file);d.close();}catch(e){tell(e.message);}};
 const remove=el('button','Rimuovi',card);remove.onclick=()=>{URL.revokeObjectURL(r.url);outputs=outputs.filter(x=>x!==r);renderOutputs();};
 }}
 resultFile.onchange=async()=>{let n=0;for(const f of resultFile.files){if(!imageFile(f)||outputs.length>=30)continue;try{const size=await dimension(f);outputs.push({file:f,size,url:URL.createObjectURL(f)});n++;}catch{}}resultFile.value='';renderOutputs();if(n){try{persist('imported');}catch(e){tell('Importati '+n+' file; cronologia non salvata: '+e.message);return;}}tell(n+' risultati importati. L’applicazione usa la validazione dimensionale del Reskinner.');};
 function open(assets=[]){const nextTarget=getTarget?.()||null;const changed=JSON.stringify([target?.gameId,target?.path,target?.version])!==JSON.stringify([nextTarget?.gameId,nextTarget?.path,nextTarget?.version]);target=nextTarget;targetLabel.textContent=target?'Target: '+target.name+' · '+target.version+(target.locked?' · originale protetto':''):'Nessun asset target: genera/importa, poi scegli una variante e un asset.';if(changed){jobId=null;resetOutputs();}addAssets(assets);if(target)addAssets([{...target,kind:'image'}]);renderOutputs();renderHistory();if(!d.open)d.showModal();}
 return {open};
}
