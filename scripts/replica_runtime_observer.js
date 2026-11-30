/* Local-only bounded observation. No network writes or playback modification. */
(() => {
  if (location.hostname !== "127.0.0.1" ||
      !/^\/(local-mirror|extracted)\//.test(location.pathname)) return;
  const audio = [], draws = [], ids = new WeakMap();
  let next = 1;
  const push = (a, v, cap) => { a.push(v); if (a.length > cap) a.shift(); };
  const id = (x) => {
    if (!x) return null;
    if (!ids.has(x)) ids.set(x, next++);
    return ids.get(x);
  };
  const clean = (src) => {
    try {
      const u = new URL(src, location.href);
      return u.protocol === "http:" || u.protocol === "https:" ? u.origin + u.pathname : u.protocol;
    } catch (_) { return ""; }
  };
  const hook = (proto, name, after) => {
    if (!proto || typeof proto[name] !== "function") return;
    const original = proto[name];
    try {
      proto[name] = function (...args) {
        const result = Reflect.apply(original, this, args);
        try { after(this, args); } catch (_) {}
        return result;
      };
    } catch (_) {}
  };
  const fingerprints = new WeakMap();
  function fingerprint(buffer) {
    if (!buffer || fingerprints.has(buffer)) return;
    fingerprints.set(buffer, "pending");
    if (buffer.length * buffer.numberOfChannels * 4 > 8 * 1024 * 1024 ||
        !globalThis.crypto?.subtle) {
      fingerprints.set(buffer, "not_hashed_size_or_context");
      return;
    }
    const bytes = new Uint8Array(buffer.length * buffer.numberOfChannels * 4);
    for (let c = 0; c < buffer.numberOfChannels; c++) {
      const pcm = buffer.getChannelData(c);
      bytes.set(new Uint8Array(pcm.buffer, pcm.byteOffset, pcm.byteLength), c * pcm.byteLength);
    }
    crypto.subtle.digest("SHA-256", bytes).then(hash => {
      const value = Array.from(new Uint8Array(hash), x => x.toString(16).padStart(2,"0")).join("");
      fingerprints.set(buffer, value);
      push(audio, {kind:"buffer_fingerprint", buffer:id(buffer), pcm_sha256:value,
                   epoch:Date.now()}, 500);
    }).catch(() => fingerprints.set(buffer, "hash_error"));
  }
  for (const kind of ["start", "stop"]) {
    hook(globalThis.AudioBufferSourceNode?.prototype, kind, (node, args) => {
      const b = node.buffer;
      fingerprint(b);
      push(audio, {kind, node:id(node), buffer:id(b), contextTime:node.context.currentTime,
                   time:performance.now(), duration:b?.duration, sampleRate:b?.sampleRate,
                   channels:b?.numberOfChannels, args:args.slice(0,3)}, 500);
    });
  }
  for (const kind of ["play","pause","ended","volumechange"]) {
    document.addEventListener(kind, e => {
      const m = e.target;
      if (!(m instanceof HTMLMediaElement)) return;
      push(audio, {kind:"media_"+kind, node:id(m), source:clean(m.currentSrc),
                   currentTime:m.currentTime, muted:m.muted, volume:m.volume,
                   time:performance.now()},500);
    }, true);
  }
  const proto = globalThis.CanvasRenderingContext2D?.prototype;
  hook(proto,"drawImage",(ctx,args) => {
    const image = args[0];
    push(draws,{kind:"drawImage",source:clean(image?.currentSrc || image?.src || ""),
                imageId:id(image), canvas:id(ctx.canvas), args:args.slice(1),
                matrix:Array.from(["a","b","c","d","e","f"],k=>ctx.getTransform()[k]),
                time:performance.now()},300);
  });
  for (const kind of ["fillText","strokeText"]) {
    hook(proto,kind,(ctx,args) => {
      push(draws,{kind,canvas:id(ctx.canvas),text:String(args[0]).slice(0,150),
                  args:args.slice(1),font:ctx.font,align:ctx.textAlign,
                  matrix:Array.from(["a","b","c","d","e","f"],k=>ctx.getTransform()[k]),
                  time:performance.now()},300);
    });
  }
  Object.defineProperty(window,"__replicaAuditObserve",{value:()=>({
    time:performance.now(), audio:audio.slice(), draws:draws.slice(),
    animations:document.getAnimations().slice(0,100).map(a=>({
      time:a.currentTime,playState:a.playState,timing:a.effect?.getTiming(),
      target:a.effect?.target?.tagName
    }))
  })});
})();
