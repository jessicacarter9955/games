#!/usr/bin/env node
/* 2Night private creative archive uploader. Node >=20, gh CLI authenticated locally.
   No browser credential, no server, no external packages. */
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";
import assert from "node:assert/strict";
import {pathToFileURL} from "node:url";
const repo="jessicacarter9955/2night-replica-audits",branch="creative-assets",api="repos/"+repo;
const hash=b=>createHash("sha256").update(b).digest("hex");
const UUID=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
function fileType(bytes){
 if(bytes.length>=8&&bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])))return ["png","image/png"];
 if(bytes.length>=3&&bytes[0]===255&&bytes[1]===216&&bytes[2]===255)return ["jpg","image/jpeg"];
 if(bytes.length>=12&&bytes.toString("ascii",0,4)==="RIFF"&&bytes.toString("ascii",8,12)==="WEBP")return ["webp","image/webp"];
 if(bytes.length>=12&&bytes.toString("ascii",4,8)==="ftyp")return ["mp4","video/mp4"];
 if(bytes.length>=4&&bytes.subarray(0,4).equals(Buffer.from([0x1a,0x45,0xdf,0xa3])))return ["webm","video/webm"];
 throw Error("Unsupported media signature");
}
function bounded(x,n){return typeof x==="string"&&x.length>0&&x.length<=n}
function isInside(root,p){const rel=path.relative(root,p);return rel!==""&&rel!==".."&&!rel.startsWith(".."+path.sep)&&!path.isAbsolute(rel)}
export function validateReceipt(receipt,downloadRoot){
 const j=receipt;
 if(!j||j.schemaVersion!==1||!UUID.test(j.generationId)||!/^[A-Za-z0-9_-]{1,80}$/.test(j.jobId)||!["image","video"].includes(j.kind)||j.provider!=="Adobe Firefly Web"||!bounded(j.model,120)||!bounded(j.prompt,5000)||!j.settings||!["resolution","quality","ratio"].every(k=>bounded(j.settings[k],40)))throw Error("Invalid receipt metadata");
 if(j.entitlement!=="UI_ZERO_CREDITS_OBSERVED_NOT_API_VERIFIED"||!j.uiEvidence||!["uses 0 credits","utilizza 0 crediti"].includes(String(j.uiEvidence.creditText).trim().toLowerCase())||!j.uiEvidence.fields||!["model","ratio","resolution","quality",...(j.kind==="video"?["duration"]:[])].every(k=>String(j.uiEvidence.fields[k])===String(k==="model"?j.model:j.settings[k])))throw Error("Invalid credit/selection evidence");
 if(j.kind==="video"&&(!Number.isFinite(j.settings.duration)||j.settings.duration<1||j.settings.duration>60))throw Error("Invalid duration");
 if(!Array.isArray(j.references)||j.references.length>12||j.references.length&&j.rights?.referencesAuthorized!==true)throw Error("Reference rights unconfirmed");
 const refs=j.references.map(x=>{if(!bounded(x.name,180)||!bounded(x.role,100)||!(x.sha256===null||/^[a-f0-9]{64}$/.test(x.sha256||"")))throw Error("Invalid reference metadata");return {name:x.name,role:x.role,sha256:x.sha256}});
 let target=null;if(j.target){const t=j.target;if(!bounded(t.gameId,200)||!bounded(t.path,800)||!bounded(t.version,200))throw Error("Invalid target");target={gameId:t.gameId,path:t.path,version:t.version,assetId:bounded(t.assetId,200)?t.assetId:null,screenId:bounded(t.screenId,200)?t.screenId:null}}
 if(typeof j.localFilename!=="string"||!path.isAbsolute(j.localFilename))throw Error("Missing local file");
 const root=fs.realpathSync(downloadRoot),filename=fs.realpathSync(j.localFilename);if(!isInside(root,filename)||!isInside(root,path.resolve(j.localFilename)))throw Error("File outside approved Downloads folder");
 const st=fs.statSync(filename),max=(j.kind==="video"?50:20)*1024*1024;if(!st.isFile()||st.size<=0||st.size>max)throw Error("Media size limit exceeded");
 if(!Number.isFinite(j.downloadBytes)||j.downloadBytes!==st.size)throw Error("Download byte count mismatch");
 const bytes=fs.readFileSync(filename);if(bytes.length!==st.size)throw Error("File changed during read");const [ext,mime]=fileType(bytes);if(!mime.startsWith(j.kind+"/")||!new RegExp("\\."+(ext==="jpg"?"jpe?g":ext)+"$","i").test(filename))throw Error("Kind or extension mismatch");
 const sha256=hash(bytes),mediaPath="creative/media/"+sha256+"."+ext;
 const record={schemaVersion:1,generationId:j.generationId,jobId:j.jobId,kind:j.kind,provider:j.provider,model:j.model,prompt:j.prompt,settings:{resolution:j.settings.resolution,quality:j.settings.quality,ratio:j.settings.ratio,duration:j.kind==="video"?j.settings.duration:null},references:refs,target,rights:{referencesAuthorized:j.rights?.referencesAuthorized===true},entitlement:j.entitlement,uiEvidence:{creditText:j.uiEvidence.creditText,fields:{model:j.model,...j.settings},observedAt:String(j.uiEvidence.observedAt||"").slice(0,50)},review:"pending",createdAt:bounded(j.createdAt,50)?j.createdAt:new Date().toISOString(),output:{path:mediaPath,sha256,bytes:bytes.length,mime}};
 return {record,bytes};
}
export function catalogWith(catalog,record){
 if(catalog.schemaVersion!==1||!Array.isArray(catalog.generations))throw Error("Invalid existing catalog");
 const old=catalog.generations.find(x=>x.generationId===record.generationId);
 if(old){if(old.output?.sha256!==record.output.sha256||old.jobId!==record.jobId)throw Error("Generation ID collision");return null}
 const item={generationId:record.generationId,jobId:record.jobId,kind:record.kind,model:record.model,settings:record.settings,target:record.target,review:record.review,createdAt:record.createdAt,recordPath:"creative/records/"+record.generationId+".json",output:record.output};
 return {...catalog,generations:[...catalog.generations,item]};
}
function gh(method,endpoint,body){
 const args=["api","-X",method,endpoint];if(body!==undefined)args.push("--input","-");
 const r=spawnSync("gh",args,{input:body===undefined?undefined:JSON.stringify(body),encoding:"utf8",maxBuffer:128*1024*1024,timeout:180000,windowsHide:true});
 if(r.error)throw Error("gh CLI: "+r.error.message);
 if(r.status!==0)throw Error("GitHub API "+method+" failed: "+String(r.stderr).trim().slice(0,400));
 return JSON.parse(r.stdout);
}
function get(endpoint){return gh("GET",endpoint)}
function post(endpoint,body){return gh("POST",endpoint,body)}
function assertPrivate(){const r=get(api);if(r.full_name!==repo||r.private!==true)throw Error("Destination is not the expected private repository")}
function blob(content,encoding="utf-8"){return post(api+"/git/blobs",{content,encoding}).sha}
function readCatalog(head){const b=get(api+"/contents/creative/catalog.json?ref="+head);if(b.encoding!=="base64"||typeof b.content!=="string")throw Error("Catalog not readable");return JSON.parse(Buffer.from(b.content,"base64").toString("utf8"))}
export function archive(input){
 assertPrivate();const {record,bytes}=input;const recordPath="creative/records/"+record.generationId+".json";
 for(let attempt=0;attempt<2;attempt++){
  const head=get(api+"/git/ref/heads/"+branch).object.sha;
  const catalog=readCatalog(head),next=catalogWith(catalog,record);
  if(!next){const f=get(api+"/contents/"+recordPath+"?ref="+head);const stored=JSON.parse(Buffer.from(f.content,"base64").toString("utf8"));if(JSON.stringify(stored)!==JSON.stringify(record))throw Error("Existing receipt differs");return {already:true,commit:head,path:recordPath}}
  const baseTree=get(api+"/git/commits/"+head).tree.sha;
  const media=blob(bytes.toString("base64"),"base64"),rec=blob(JSON.stringify(record,null,2)+"\n"),idx=blob(JSON.stringify(next,null,2)+"\n");
  const tree=post(api+"/git/trees",{base_tree:baseTree,tree:[[record.output.path,media],[recordPath,rec],["creative/catalog.json",idx]].map(([path,sha])=>({path,mode:"100644",type:"blob",sha}))}).sha;
  const commit=post(api+"/git/commits",{message:"creative: archive "+record.kind+" "+record.generationId,tree,parents:[head]}).sha;
  try{const ref=gh("PATCH",api+"/git/refs/heads/"+branch,{sha:commit,force:false});if(ref.object?.sha!==commit)throw Error("Unexpected branch update result")}
  catch(e){if(attempt===0&&get(api+"/git/ref/heads/"+branch).object.sha!==head)continue;throw e}
  const check=get(api+"/contents/"+recordPath+"?ref="+commit),mediaCheck=get(api+"/git/trees/"+tree+"?recursive=1");if(check.sha!==rec||mediaCheck.truncated||!mediaCheck.tree.some(x=>x.path===record.output.path&&x.sha===media))throw Error("Archive readback failed");
  return {already:false,commit,path:recordPath};
 }throw Error("Concurrent branch update; retry later without force");
}
function tests(){
 const d=fs.mkdtempSync(path.join(os.tmpdir(),"2night-archive-test-"));let n=0;try{
 const f=path.join(d,"sample.png");const bytes=Buffer.from([137,80,78,71,13,10,26,10,0,1,2]);fs.writeFileSync(f,bytes);
 const j={schemaVersion:1,generationId:"12345678-1234-1234-1234-123456789abc",jobId:"job-1",kind:"image",provider:"Adobe Firefly Web",model:"GPT Image test",prompt:"original asset",settings:{ratio:"1:1",resolution:"2K",quality:"High",duration:null},references:[],target:{gameId:"demo",path:"button.png",version:"02"},rights:{referencesAuthorized:true},entitlement:"UI_ZERO_CREDITS_OBSERVED_NOT_API_VERIFIED",uiEvidence:{creditText:"Uses 0 credits",fields:{model:"GPT Image test",ratio:"1:1",resolution:"2K",quality:"High"},observedAt:"2026-12-02T00:00:00Z"},createdAt:"2026-12-02T00:00:00Z",localFilename:f,downloadBytes:bytes.length};
 const a=validateReceipt(j,d);assert.equal(a.record.output.sha256,hash(bytes));n++;assert.equal(a.record.output.mime,"image/png");n++;assert(!("localFilename" in a.record));n++;assert.equal(a.record.target.path,"button.png");n++;
 const c=catalogWith({schemaVersion:1,generations:[]},a.record);assert.equal(c.generations.length,1);n++;assert.equal(catalogWith(c,a.record),null);n++;assert.throws(()=>catalogWith(c,{...a.record,jobId:"different"}));n++;
 for(const bad of [{...j,downloadBytes:1},{...j,kind:"video",settings:{...j.settings,duration:5}},{...j,entitlement:"UNKNOWN"},{...j,generationId:"../x"},{...j,references:[{name:"a",role:"style",sha256:null}],rights:{referencesAuthorized:false}},{...j,localFilename:process.execPath}]){assert.throws(()=>validateReceipt(bad,d));n++}
 console.log(n+"/"+n+" local tests passed; no GitHub upload");
 }finally{fs.rmSync(d,{recursive:true,force:true})}
}
function main(){
 if(process.argv.includes("--self-test")){tests();return}
 const idx=process.argv.indexOf("--downloads"),root=path.resolve(idx>=0?process.argv[idx+1]:path.join(os.homedir(),"Downloads"));
 if(!fs.existsSync(root))throw Error("Downloads folder not found; pass --downloads <path>");
 assertPrivate();const inbox=path.join(root,"2night-firefly","receipts"),done=path.join(root,"2night-firefly","archived");fs.mkdirSync(inbox,{recursive:true});fs.mkdirSync(done,{recursive:true});
 console.log("Private archive ready: "+repo+" / "+branch+"\nWatching "+inbox);const failures=new Map();
 function scan(){for(const name of fs.readdirSync(inbox).filter(n=>/^[a-f0-9-]+\.json$/i.test(n)).sort()){
  const f=path.join(inbox,name);if(Date.now()-fs.statSync(f).mtimeMs<1500||Date.now()-(failures.get(name)||0)<60000)continue;
  try{const st=fs.statSync(f);if(!st.isFile()||st.size>128*1024||!isInside(fs.realpathSync(inbox),fs.realpathSync(f)))throw Error("Invalid receipt file");const r=JSON.parse(fs.readFileSync(f,"utf8"));if(name!==r.generationId+".json")throw Error("Receipt filename mismatch");const result=archive(validateReceipt(r,root));console.log("ARCHIVED "+r.generationId+" "+result.commit);fs.renameSync(f,path.join(done,name));failures.delete(name)}
  catch(e){failures.set(name,Date.now());console.error("BLOCKED "+name+": "+e.message)}
 }}
 scan();if(process.argv.includes("--watch"))setInterval(scan,3000);
}
if(process.argv[1]&&pathToFileURL(path.resolve(process.argv[1])).href===import.meta.url){try{main()}catch(e){console.error(e.message);process.exitCode=1}}
