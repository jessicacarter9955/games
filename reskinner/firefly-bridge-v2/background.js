importScripts("core.js");
const K="2night-v2-state";let tail=Promise.resolve();
async function state(){return (await chrome.storage.local.get(K))[K]||{jobs:{},lease:null,arm:null}}
function tx(fn){const run=tail.then(async()=>{const s=await state(),v=await fn(s);await chrome.storage.local.set({[K]:s});return v});tail=run.catch(()=>{});return run}
function need(s,id,tab){const j=s.jobs[id];if(!j||s.lease?.id!==id||s.lease?.tab!==tab)throw Error("No matching active lease");return j}
function uuid(){return crypto.randomUUID()}
async function handle(m,sender){
 const tab=sender.tab?.id,ff=fireflyOrigin(sender.url),studio=studioOrigin(sender.url),popup=sender.id===chrome.runtime.id&&!sender.tab;
 if(m.type==="QUEUE"&&(studio||popup))return tx(s=>{const j=jobOf(m.job);if(s.jobs[j.id])throw Error("Duplicate job ID");if(Object.keys(s.jobs).length>=50)throw Error("Queue limit 50; remove finished jobs");j.sourceTab=studio?tab:null;s.jobs[j.id]=j;return j.id});
 if(m.type==="LIST"&&(ff||popup))return Object.values((await state()).jobs).map(({refs,...v})=>({...v,refs:refs.map(({name,role})=>({name,role}))}));
 if(m.type==="GET"&&ff){const s=await state();return need(s,m.id,tab)}
 if(m.type==="REMOVE"&&popup)return tx(s=>{if(s.lease?.id===m.id)throw Error("Job active");delete s.jobs[m.id];return true});
 if(m.type==="CLAIM"&&ff)return tx(s=>{if(s.lease)throw Error("Another job is active; resolve interrupted lease first");const j=s.jobs[m.id];if(!j||j.status!=="QUEUED")throw Error("Job is not queued");s.lease={id:j.id,tab,at:Date.now()};j.status="RUNNING";return j});
 if(m.type==="STATUS"&&ff)return tx(s=>{const j=need(s,m.id,tab);j.stage=String(m.stage||"").slice(0,200);return true});
 if(m.type==="SUBMIT_EVIDENCE"&&ff)return tx(s=>{const j=need(s,m.id,tab);if(j.uiEvidence||!zeroCredits(m.creditText)||!m.fields||!["model","ratio","resolution","quality",...(j.kind==="video"?["duration"]:[])].every(k=>String(m.fields[k])===String(j[k])))throw Error("Selection/credit evidence invalid");j.uiEvidence={creditText:m.creditText,fields:m.fields,observedAt:new Date().toISOString()};j.stage="SUBMIT_INTENT";return true});
 if(m.type==="ARM"&&ff)return tx(s=>{need(s,m.id,tab);if(s.arm)throw Error("Download already armed");const token=uuid();s.arm={token,jobId:m.id,tab,at:Date.now(),ids:[],pageURL:sender.url,url:typeof m.url==="string"&&adobeDownload(m.url)?m.url:null};return token});
 if(m.type==="DIRECT_DOWNLOAD"&&ff){
  const st=await state(),j=need(st,m.id,tab),a=st.arm;
  if(!a||a.token!==m.token||!a.url||!a.url.startsWith("https://")||a.ids.length)throw Error("Direct download not safely bound");
  await tx(v=>{need(v,m.id,tab);if(v.arm?.token!==m.token)throw Error("Lease changed");v.arm.direct=true;return true});
  const id=await chrome.downloads.download({url:a.url,saveAs:false,conflictAction:"uniquify"});
  await tx(v=>{need(v,m.id,tab);if(v.arm?.token!==m.token)throw Error("Lease changed");v.arm.ids=[id];return true});return id;
 }
 if(m.type==="CHECK_DOWNLOAD"&&ff){const s=await state();const j=need(s,m.id,tab),a=s.arm;if(!a||a.token!==m.token)throw Error("Download lease missing");if(a.ids.length>1)throw Error("Ambiguous downloads; stopped");if(!a.ids.length)return {status:"WAIT"};const [d]=await chrome.downloads.search({id:a.ids[0]});if(!d||d.state==="interrupted")throw Error("Download interrupted");if(d.state!=="complete")return {status:"WAIT"};if(!validResult(j.kind,d.filename))throw Error("Unexpected output file type");return {status:"COMPLETE",id:d.id,filename:d.filename,bytes:(d.fileSize>0?d.fileSize:d.totalBytes)}}
 if(m.type==="RECEIPT"&&ff){
  const s=await state(),j=need(s,m.id,tab),a=s.arm;if(!a||a.token!==m.token||a.ids.length!==1||!j.uiEvidence)throw Error("Download receipt not bound to verified submission");
  const [d]=await chrome.downloads.search({id:a.ids[0]});if(!d||d.state!=="complete"||!validResult(j.kind,d.filename))throw Error("Download not complete");
  const references=await Promise.all(j.refs.map(async ({name,role,data})=>({name,role,sha256:Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",Uint8Array.from(atob(data.split(",")[1]),c=>c.charCodeAt(0))))).map(x=>x.toString(16).padStart(2,"0")).join("")})));const n=uuid(),receipt={schemaVersion:1,generationId:n,jobId:j.id,kind:j.kind,provider:"Adobe Firefly Web",model:j.model,prompt:j.prompt,settings:{resolution:j.resolution,quality:j.quality,ratio:j.ratio,duration:j.duration},references,target:j.target,rights:{referencesAuthorized:j.rightsConfirmed},entitlement:"UI_ZERO_CREDITS_OBSERVED_NOT_API_VERIFIED",uiEvidence:j.uiEvidence,review:"pending",createdAt:new Date().toISOString(),localFilename:d.filename,downloadId:d.id,downloadBytes:(d.fileSize>0?d.fileSize:d.totalBytes)};
  const u="data:application/json;base64,"+btoa(Array.from(new TextEncoder().encode(JSON.stringify(receipt)),x=>String.fromCharCode(x)).join(""));
  const receiptId=await chrome.downloads.download({url:u,filename:"2night-firefly/receipts/"+n+".json",saveAs:false,conflictAction:"uniquify"});let saved=false;for(let i=0;i<30;i++){const [f]=await chrome.downloads.search({id:receiptId});if(f?.state==="complete"){saved=true;break}if(f?.state==="interrupted")throw Error("Receipt download interrupted");await new Promise(r=>setTimeout(r,500))}if(!saved)throw Error("Receipt not confirmed saved");
  await tx(v=>{const k=need(v,m.id,tab);if(v.arm?.token!==m.token)throw Error("Lease changed");k.receipts=[...(k.receipts||[]),{generationId:n,receiptId,downloadId:d.id}];v.arm=null;return true});return {generationId:n,receiptId}
 }
 if(m.type==="END"&&ff)return tx(s=>{const j=need(s,m.id,tab);j.status=m.ok?"DOWNLOADED_PENDING_ARCHIVE":"BLOCKED";j.error=String(m.error||"").slice(0,400);s.lease=null;s.arm=null;return true});
 if(m.type==="ABANDON"&&popup)return tx(async s=>{if(!s.lease)return false;if(await chrome.tabs.get(s.lease.tab).catch(()=>null))throw Error("Close the old Firefly tab before releasing the interrupted lease");const j=s.jobs[s.lease.id];if(j){j.status="BLOCKED";j.error="Interrupted; do not retry before checking existing Firefly results"}s.lease=null;s.arm=null;return true});
 throw Error("Unsupported message/origin");
}
chrome.runtime.onMessage.addListener((m,s,reply)=>{handle(m,s).then(value=>reply({ok:true,value}),e=>reply({ok:false,error:e.message}));return true});
chrome.downloads.onCreated.addListener(d=>{tx(s=>{const a=s.arm;if(!a||a.direct||Date.now()-a.at>120000)return;const exact=a.url&&(d.url===a.url||d.finalUrl===a.url);const fromFirefly=d.referrer===a.pageURL&&fireflyOrigin(d.referrer)&&adobeDownload(d.url);if(exact||fromFirefly)a.ids.push(d.id)}).catch(()=>{})});