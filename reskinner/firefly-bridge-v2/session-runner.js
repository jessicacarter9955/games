/* 2Night Firefly session runner. Uses the user's original Prompt Studio selectors.
 * Only visible, exact UI selections. Never alters provider credits or disabled state.
 * Nuii Firefly Bulk (MIT) informed the picker/batch selector choices; see README.
 */
(()=>{
 if(document.getElementById("twoNightFireflyV2"))return;
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 const panel=document.createElement("aside");panel.id="twoNightFireflyV2";Object.assign(panel.style,{position:"fixed",right:"12px",bottom:"12px",width:"340px",padding:"12px",background:"#181c24",color:"#fff",zIndex:2147483647,border:"1px solid #596275",borderRadius:"10px",font:"13px system-ui",boxShadow:"0 4px 18px #0008"});
 const title=document.createElement("strong");title.textContent="2Night Firefly · V2";panel.append(title);
 const status=document.createElement("pre");Object.assign(status.style,{whiteSpace:"pre-wrap",overflowWrap:"anywhere",maxHeight:"180px",overflow:"auto",margin:"8px 0"});status.textContent="Importa i job dal popup o dal Reskinner.";
 const actions=document.createElement("div");const button=(name,fn)=>{const b=document.createElement("button");b.type="button";b.textContent=name;Object.assign(b.style,{margin:"4px",padding:"6px 9px",color:"white",background:"#303b4e",border:"1px solid #617089",borderRadius:"5px",cursor:"pointer"});b.onclick=fn;actions.append(b);return b};
 const select=document.createElement("select");Object.assign(select.style,{display:"block",width:"100%",marginTop:"8px",color:"white",background:"#303b4e"});panel.append(select,actions,status);document.body.append(panel);
 let busy=false,stop=false,queueRunning=false;
 const say=s=>{status.textContent=String(s)};
 async function send(m){const r=await chrome.runtime.sendMessage(m);if(!r?.ok)throw Error(r?.error||"Bridge unavailable");return r.value}
 function roots(root=document){const out=[root];for(let i=0;i<out.length;i++)for(const e of out[i].querySelectorAll("*"))if(e.shadowRoot)out.push(e.shadowRoot);return out}
 function deep(s,root=document){return roots(root).flatMap(r=>Array.from(r.querySelectorAll(s)))}
 function visible(e){if(!e||panel.contains(e)||!e.getClientRects().length)return false;const c=getComputedStyle(e);return c.display!=="none"&&c.visibility!=="hidden"}
 function enabled(e){return visible(e)&&!e.disabled&&!e.hasAttribute("disabled")&&e.getAttribute("aria-disabled")!=="true"}
 function label(e){return (e?.getAttribute("aria-label")||e?.getAttribute("label")||e?.getAttribute("title")||e?.textContent||"").trim()}
 function unique(xs,what){const a=[...new Set(xs)];if(a.length!==1)throw Error(what+": expected one visible match, found "+a.length);return a[0]}
 function one(s,what){return unique(deep(s).filter(visible),what)}
 function gen(){return one("#generate-button,sp-button[data-testid='generate-image-generate-button']","Generate")}
 function pending(){const b=gen();return b.hasAttribute("pending")||normalize(b.getAttribute("aria-label"))==="pending"||b.getAttribute("aria-busy")==="true"}
 function cost(){return one("#credit-status","Credit status").textContent.trim()}
 function assertFree(){const s=cost();if(!zeroCredits(s))throw Error("STOP: Firefly does not explicitly show zero credits: "+s);return s}
 const defs={
 model:{selector:'sp-picker[data-testid*="model" i],select[aria-label="Model"],sp-picker[aria-label="Model"],sp-picker[label="Model"],[role="combobox"][aria-label="Model"],select[aria-label="Modello"],sp-picker[aria-label="Modello"]',aliases:["model","modello"]},
 ratio:{selector:'sp-picker[data-testid*="aspect" i],select[aria-label="Aspect ratio"],sp-picker[aria-label="Aspect ratio"],sp-picker[label="Aspect ratio"],[role="combobox"][aria-label="Aspect ratio"],sp-picker[aria-label="Proporzioni"]',aliases:["aspect ratio","ratio","proporzioni"]},
 resolution:{selector:'sp-picker[data-testid="firefly-picker-output-resolution"],sp-picker[aria-label="Resolution"],sp-picker[label="Resolution"],select[aria-label="Resolution"],sp-picker[aria-label="Risoluzione"]',aliases:["resolution","risoluzione"]},
 quality:{selector:'sp-picker[data-testid*="quality" i],sp-picker[aria-label="Quality"],sp-picker[label="Quality"],select[aria-label="Quality"],sp-picker[aria-label="Qualità"]',aliases:["quality","qualità"]},
 duration:{selector:'sp-picker[data-testid*="duration" i],sp-picker[aria-label="Duration"],sp-picker[label="Duration"],select[aria-label="Duration"],sp-picker[aria-label="Durata"]',aliases:["duration","durata"]}};
 function control(k){const d=defs[k];const a=deep(d.selector).filter(enabled);if(!a.length)a.push(...deep("select,sp-picker,[role=combobox]").filter(e=>enabled(e)&&d.aliases.includes(normalize(e.getAttribute("aria-label")||e.getAttribute("label")||e.labels?.[0]?.textContent))));return unique(a,k+" control")}
 function values(e){const a=[e.value,e.getAttribute("value"),e.getAttribute("aria-valuetext")];if(e instanceof HTMLSelectElement)a.push(e.selectedOptions[0]?.textContent);if(e.shadowRoot){for(const x of e.shadowRoot.querySelectorAll('[part="label"],[part="value"],#label,#button')){if(!x.querySelector("sp-menu-item,[role=option]"))a.push(x.textContent)}}return a.filter(v=>typeof v==="string"&&v.trim())}
 const durationValue=(k,v)=>k==="duration"?normalize(v).replace(/\s*(seconds?|secondi|secs?|s)$/,""):normalize(v);
 function matches(k,e,wanted){return values(e).some(v=>durationValue(k,v)===durationValue(k,wanted))}
 async function setField(k,wanted){let e=control(k);if(matches(k,e,wanted))return;
  if(e instanceof HTMLSelectElement){const o=unique([...e.options].filter(o=>!o.disabled&&(durationValue(k,o.value)===durationValue(k,wanted)||durationValue(k,o.textContent)===durationValue(k,wanted))),k+" option");e.value=o.value;e.dispatchEvent(new Event("input",{bubbles:true}));e.dispatchEvent(new Event("change",{bubbles:true}));}
  else {e.click();await sleep(350);const opts=deep('sp-menu-item,[role="option"],[role="menuitemradio"]').filter(x=>enabled(x)&&[x.getAttribute("value"),label(x),x.textContent].some(v=>durationValue(k,v)===durationValue(k,wanted)));unique(opts,k+" exact option").click();}
  await sleep(k==="model"?1200:450);e=control(k);if(!matches(k,e,wanted))throw Error("Cannot verify "+k+" = "+wanted);
 }
 function fields(j){return [["model",j.model],["ratio",j.ratio],["resolution",j.resolution],["quality",j.quality],...(j.kind==="video"?[["duration",j.duration]]:[])]}
 function verifyFields(j){for(const [k,v] of fields(j))if(!matches(k,control(k),v))throw Error(k+" changed or unverifiable")}
 function promptControl(){return one('textarea[aria-label="Prompt"],textarea[aria-label="Prompt" i],textarea[placeholder="Describe your image"]',"Prompt")}
 function fill(j){const e=promptControl();if(!(e instanceof HTMLTextAreaElement))throw Error("Prompt is not textarea");Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,"value").set.call(e,j.prompt);e.dispatchEvent(new InputEvent("input",{bubbles:true,composed:true}));e.dispatchEvent(new Event("change",{bubbles:true,composed:true}));if(e.value!==j.prompt)throw Error("Prompt readback failed")}
 function refEvidence(name){return deep('img[alt],[aria-label],[title]').filter(e=>visible(e)&&[e.getAttribute("alt"),e.getAttribute("aria-label"),e.getAttribute("title")].some(v=>normalize(v)===normalize(name))).length}
 async function uploadRefs(j){if(!j.refs.length)return;
  if(new Set(j.refs.map(r=>normalize(r.role))).size!==1)throw Error("Multiple reference roles: provider input mapping needs verified adapter");
  const input=unique(deep('input[type="file"]').filter(e=>!e.disabled&&/image|png|jpe?g|webp/i.test(e.accept||"")),"Reference input");
  if(j.refs.length>1&&!input.multiple)throw Error("Reference control accepts one file");
  if(j.refs.some(r=>refEvidence(r.name)))throw Error("Existing same-name reference: clear or inspect first");
  const transfer=new DataTransfer();for(const r of j.refs){const [header,data]=r.data.split(","),raw=atob(data),bytes=Uint8Array.from(raw,c=>c.charCodeAt(0)),mime=header.slice(5).split(";")[0];transfer.items.add(new File([bytes],r.name,{type:mime}))}
  input.files=transfer.files;input.dispatchEvent(new Event("input",{bubbles:true,composed:true}));input.dispatchEvent(new Event("change",{bubbles:true,composed:true}));
  const until=Date.now()+20000;while(Date.now()<until){if(j.refs.every(r=>refEvidence(r.name)>0))return;await sleep(500)}throw Error("References not independently visible by filename; do not generate");
 }
 const cardSelector='firefly-collapsible-batch-grid,[data-testid="batch-grid-0"]';
 function cards(){const a=deep(cardSelector).filter(visible);return a.filter(e=>!a.some(other=>other!==e&&other.contains(e)))}
 function media(c,kind){return deep(kind==="video"?"video":"img",c).filter(e=>visible(e)&& (kind==="video"?e.readyState>=1&&e.videoWidth>0:e.complete&&e.naturalWidth>=128&&e.naturalHeight>=128))}
 function mediaKey(e){return e.currentSrc||e.getAttribute("src")||""}
 function signature(c,kind){return media(c,kind).map(mediaKey).filter(Boolean).join("|")}
 function alerts(){return deep('[role="alert"],[aria-live="assertive"]').filter(visible).map(label).filter(s=>/failed to generate|unable to generate|quota exceeded|insufficient credits|rate limit|content policy|try again later/i.test(s))}
 async function waitResult(j,before){const start=Date.now(),limit=j.kind==="video"?900000:240000;let sawBusy=false,last="",stable=0;
  while(Date.now()-start<limit){
   if(alerts().length)throw Error("Provider reported error: "+alerts()[0]);
   const p=pending();sawBusy=sawBusy||p;
   const fresh=cards().filter(c=>{const s=signature(c,j.kind);return s&&!before.nodes.has(c)&&s.split("|").every(k=>!before.keys.has(k))&&!before.signatures.has(s)});
   if(fresh.length===1){const c=fresh[0],s=signature(c,j.kind);stable=s===last?stable+1:0;last=s;
    const loading=deep('[aria-busy="true"],sp-progress-circle,sp-progress-bar,[role="progressbar"]',c).some(visible);
    if(sawBusy&&!p&&!loading&&stable>=4&&Date.now()-start>5000)return c;
   }else{last="";stable=0}
   await sleep(600);
  }throw Error("Completion not uniquely verified; inspect Firefly history, do not retry automatically")
 }
 function downloadControls(card,j){const tiles=deep("firefly-thumbnail",card).filter(visible);const contexts=tiles.length?tiles:[card];const result=[];
  for(const scope of contexts){const a=deep('a[download],button,sp-action-button,sp-button,[role="button"]',scope).filter(e=>enabled(e)&&(/^(download|download image|download video|scarica|scarica immagine|scarica video)$/i.test(label(e))||e.tagName==="A"&&e.hasAttribute("download"))).filter(e=>e.tagName!=="A"||e.hasAttribute("download"));const distinct=a.filter(e=>!a.some(x=>x!==e&&x.contains(e)));if(distinct.length!==1)throw Error("Expected one official Download control in new result; found "+distinct.length);result.push(distinct[0])}
  if(!result.length||result.length>8)throw Error("Unexpected result count");return result
 }
 async function collect(j,card){const buttons=[...new Set(downloadControls(card,j))];let count=0;for(const b of buttons){if(!enabled(b))throw Error("Result control changed");const url=b.tagName==="A"?b.href:null;const token=await send({type:"ARM",id:j.id,url});if(url&&url.startsWith("https://")&&adobeDownload(url)){await send({type:"DIRECT_DOWNLOAD",id:j.id,token})}else{b.click()}const end=Date.now()+120000;let d;while(Date.now()<end){d=await send({type:"CHECK_DOWNLOAD",id:j.id,token});if(d.status==="COMPLETE")break;await sleep(700)}if(d?.status!=="COMPLETE")throw Error("Download not uniquely attributed");await sleep(700);const receipt=await send({type:"RECEIPT",id:j.id,token});count++;say("Download "+count+"/"+buttons.length+" · "+receipt.generationId)}return count}
 async function run(id){if(busy)return;busy=true;stop=false;let j=null;try{
  j=await send({type:"CLAIM",id});say("Preparing "+j.id);
  if(pending())throw Error("Firefly already generating");const route=location.pathname.toLowerCase();if(j.kind==="video"&&!/(?:^|[\/-])video(?:[\/-]|$)/.test(route))throw Error("Open the Firefly video generation screen first");if(j.kind==="image"&&!/(?:^|[\/-])(?:image|images|text-to-image)(?:[\/-]|$)/.test(route))throw Error("Open the Firefly image generation screen first");
  for(const [k,v] of fields(j)){if(stop)throw Error("Stopped before submit");await setField(k,v)}
  await uploadRefs(j);fill(j);await sleep(500);verifyFields(j);if(promptControl().value!==j.prompt)throw Error("Prompt changed");
  const b=gen();if(stop||!enabled(b)||pending())throw Error("Generate not ready");
  const before={nodes:new Set(cards()),signatures:new Set(cards().map(c=>signature(c,j.kind))),keys:new Set(cards().flatMap(c=>deep(j.kind==="video"?"video":"img",c).map(mediaKey)).filter(Boolean))};
  verifyFields(j);const creditText=assertFree();await send({type:"SUBMIT_EVIDENCE",id,creditText,fields:Object.fromEntries(fields(j))});verifyFields(j);assertFree();if(promptControl().value!==j.prompt||pending()||!enabled(b)||gen()!==b||stop)throw Error("UI changed before submit");
  b.click();say("Generation submitted · waiting for a unique new result");
  const card=await waitResult(j,before);await send({type:"STATUS",id,stage:"Downloading verified new result"});const n=await collect(j,card);
  await send({type:"END",id,ok:true});say("Downloaded "+n+" outputs + archive receipts. GitHub uploader will catalog them.");
 }catch(e){if(j)await send({type:"END",id,ok:false,error:e.message}).catch(()=>{});say("BLOCKED: "+e.message)}finally{busy=false;await refresh(false).catch(()=>{})}}
 async function refresh(show=true){const rows=await send({type:"LIST"}),prev=select.value;select.replaceChildren(...rows.filter(j=>j.status==="QUEUED").map(j=>{const o=document.createElement("option");o.value=j.id;o.textContent=j.model+" · "+j.id;return o}));if(rows.some(j=>j.id===prev&&j.status==="QUEUED"))select.value=prev;if(show)say(rows.length+" jobs · "+rows.filter(j=>j.status==="QUEUED").length+" queued")}
 button("Refresh",()=>refresh().catch(e=>say(e.message)));
 button("Run selected",()=>{if(!queueRunning&&select.value)run(select.value)});
 button("Run queue",async()=>{if(busy||queueRunning)return;queueRunning=true;stop=false;try{const rows=await send({type:"LIST"});for(const j of rows.filter(j=>j.status==="QUEUED")){if(stop)break;await run(j.id);const after=(await send({type:"LIST"})).find(x=>x.id===j.id);if(after?.status!=="DOWNLOADED_PENDING_ARCHIVE")break}}catch(e){say(e.message)}finally{queueRunning=false}});
 button("Stop after current",()=>{stop=true;say("Stop requested; no next submission")});
 button("Inspect controls",()=>{const info={credit:deep("#credit-status").filter(visible).map(e=>e.textContent.trim()),controls:deep("sp-picker,select,[role=combobox]").filter(visible).map(e=>({label:e.getAttribute("aria-label")||e.getAttribute("label"),testid:e.getAttribute("data-testid"),values:values(e)})).slice(0,40),batchCount:cards().length};say(JSON.stringify(info,null,2))});
 refresh().catch(e=>say(e.message));
})();