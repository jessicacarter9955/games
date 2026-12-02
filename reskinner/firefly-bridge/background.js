importScripts("core.js");
function db(){return new Promise((ok,no)=>{const q=indexedDB.open("2night-firefly-bridge",1);q.onupgradeneeded=()=>q.result.createObjectStore("jobs",{keyPath:"id"});q.onsuccess=()=>ok(q.result);q.onerror=()=>no(q.error)})}
async function store(mode,fn){const d=await db();return new Promise((ok,no)=>{const t=d.transaction("jobs",mode),s=t.objectStore("jobs"),q=fn(s);t.oncomplete=()=>{d.close();ok(q?.result)};t.onerror=t.onabort=()=>{d.close();no(t.error||Error("Storage error"))}})}
async function handle(m,s){
 if(m.type==="QUEUE"){if(!s.tab||!originAllowed(s.url))throw Error("Origin denied");const j=normalizeJob(m.job);j.sourceTab=s.tab.id;j.sourceURL=s.url;await store("readwrite",o=>o.add(j));return j.id}
 if(s.id!==chrome.runtime.id||s.tab)throw Error("Popup only");
 if(m.type==="LIST")return (await store("readonly",o=>o.getAll())).map(({refs,...v})=>v);
 if(m.type==="GET")return store("readonly",o=>o.get(m.id));
 if(m.type==="IMPORT"){const j=normalizeJob(m.job);await store("readwrite",o=>o.add(j));return j.id}
 if(m.type==="REMOVE")return store("readwrite",o=>o.delete(m.id));
 if(m.type==="STATUS"){const j=await store("readonly",o=>o.get(m.id));if(!j||!["PREPARED","MANUAL_CONFIRMED","RESULT_LOCAL","RESULT_FORWARDED"].includes(m.status))throw Error("Invalid status");j.status=m.status;if(m.receipt)j.receipt=m.receipt;await store("readwrite",o=>o.put(j));return true}
 throw Error("Unknown request")
}
chrome.runtime.onMessage.addListener((m,s,reply)=>{handle(m,s).then(value=>reply({ok:true,value}),e=>reply({ok:false,error:e.message}));return true});