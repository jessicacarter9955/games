/* 2Night Firefly Bridge V2 — original implementation, based on the owner's Prompt Studio selectors. */
function normalize(s){return String(s??"").trim().replace(/\s+/g," ").toLowerCase()}
function jobOf(x){
 if(!x||typeof x!=="object")throw Error("Invalid job");
 const str=(v,n)=>{if(typeof v!=="string"||!v.trim()||v.length>n)throw Error("Invalid text field");return v.trim()};
 const id=str(x.id,80);if(!/^[A-Za-z0-9_-]+$/.test(id))throw Error("Invalid job ID");
 const kind=x.kind||"image";if(!["image","video"].includes(kind))throw Error("Invalid kind");
 const refs=x.refs||[];if(!Array.isArray(refs)||refs.length>12)throw Error("Invalid refs");
 let n=0;const images=refs.map(v=>{const data=str(v.data,5600000);if(!/^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2}$/.test(data))throw Error("Invalid reference");n+=data.length;return {name:str(v.name,180),role:str(v.role||"Style",100),data}});if(n>5600000||images.length&&x.rightsConfirmed!==true)throw Error("Reference budget/rights missing");
 const target=x.target?{gameId:str(x.target.gameId,200),path:str(x.target.path,800),version:str(x.target.version,200),assetId:typeof x.target.assetId==="string"?str(x.target.assetId,200):null,screenId:typeof x.target.screenId==="string"?str(x.target.screenId,200):null}:null;
 const duration=kind==="video"?Number(x.duration):null;if(kind==="video"&&(!Number.isFinite(duration)||duration<1||duration>60))throw Error("Invalid video duration");
 return {id,kind,prompt:str(x.prompt,5000),model:str(x.model,120),ratio:str(x.ratio,40),resolution:str(x.resolution,40),quality:str(x.quality,40),duration,refs:images,target,rightsConfirmed:x.rightsConfirmed===true,status:"QUEUED",createdAt:new Date().toISOString()};
}
function zeroCredits(s){return normalize(s)==="uses 0 credits"||normalize(s)==="utilizza 0 crediti"}
function studioOrigin(s){return /^https:\/\/jessicacarter9955\.github\.io\/games\/reskinner\//.test(s)||/^http:\/\/(?:localhost|127\.0\.0\.1)(?::\d+)?\/reskinner\//.test(s)}
function fireflyOrigin(s){try{return new URL(s).origin==="https://firefly.adobe.com"}catch{return false}}
function adobeDownload(s){try{const u=new URL(s);if(u.protocol==="blob:")return u.origin==="https://firefly.adobe.com";return u.protocol==="https:"&&/^(?:[a-z0-9-]+\.)*(?:adobe\.com|adobe\.io|adobeusercontent\.com|adobecc\.com|adobelogin\.com|adobe\.net|firefly\.adobe\.com)$/i.test(u.hostname)}catch{return false}}
function validResult(kind,name){return kind==="video"?/\.(mp4|webm)$/i.test(name):/\.(png|jpe?g|webp)$/i.test(name)}
function exactSelection(expected,actual){return normalize(expected)!==""&&normalize(expected)===normalize(actual)}
if(typeof module!=="undefined")module.exports={normalize,jobOf,zeroCredits,studioOrigin,fireflyOrigin,adobeDownload,validResult,exactSelection};