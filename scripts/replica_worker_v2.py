#!/usr/bin/env python3
"""Private bounded Replica Audit V2 worker; evidence and actionable gate queue.

Never promotes a gate based on probes, never uploads private evidence, never
modifies an existing game checkpoint except through the reviewed reconciler.
"""
from __future__ import annotations
import argparse
import concurrent.futures as cf
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import os
import time
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request

GATES = (
    "original_gameplay", "local_gameplay", "screenshots", "assets", "elements",
    "atlas", "animations_fx", "audio", "states_variants", "defold_spec",
    "publication_ready", "github_pages",
)
NEXT = {
    "original_gameplay": "Review native reference; replay meaningful inputs, score, end, restart",
    "local_gameplay": "Review local capture; implement game-specific input replay and assertions",
    "screenshots": "Review full-size PNGs; capture and annotate all distinct states",
    "assets": "Reconcile response bytes, missing and embedded/late assets",
    "elements": "Review DOM/canvas elements; map bounds, layers and asset origins",
    "atlas": "Parse engine atlas and validate runtime frame usage or prove N/A",
    "animations_fx": "Trace timed effects and verify trigger, duration and variants",
    "audio": "Map decoded buffers and actual playback events",
    "states_variants": "Verify transition graph, progression, settings and persistence",
    "defold_spec": "Author and review independent specification from certified evidence",
    "publication_ready": "Verify permission, complete evidence and protected destination",
    "github_pages": "Assemble and publish only after preassembly PASS; verify private live URL",
}

def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        temp = Path(f.name)
    temp.replace(path)

def sha(p):
    with p.open("rb") as f:
        digest = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()

def phase_queue(cp):
    if not cp or cp.get("schema_version") != 2:
        return [{"gate": g, "status": "UNKNOWN", "action": NEXT[g]} for g in GATES]
    known = {g["id"]: g for g in cp["gates"]}
    return [{"gate": g, "status": known.get(g, {}).get("status", "UNKNOWN"),
             "action": NEXT[g]} for g in GATES
            if known.get(g, {}).get("status") not in ("PASS", "VERIFIED_NA")]

def clean_url(s):
    u = urlsplit(s)
    return u.scheme + "://" + u.netloc + u.path

SDK_PROBES = {
    "wordgameswordsearchlyg": "https://sdk.crazygames.com/crazygames-sdk-v3.js",
    "wordgameswordwipe": "https://sdk.crazygames.com/crazygames-sdk-v2.js",
}

def fetch_public_sdk(url):
    # Only known, public SDK scripts. No redirected fetch, cookies, authentication,
    # account creation, telemetry, gameplay API, or fake SDK responses.
    if url not in SDK_PROBES.values():
        raise ValueError("Unapproved SDK URL")
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(Request(url, headers={"User-Agent": "ReplicaAudit/1.0"}),
                     timeout=20) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("Unexpected SDK response")
        kind = response.headers.get_content_type()
        if kind not in ("application/javascript", "text/javascript",
                        "application/x-javascript", "application/octet-stream"):
            raise ValueError("SDK response is not JavaScript")
        data = response.read(2_000_001)
        if not data or len(data) > 2_000_000:
            raise ValueError("SDK script size outside budget")
        return data

def startup_surface(page, base, entry):
    from replica_frame_discovery import exact_local_frame

    frames = [frame for frame in page.frames if exact_local_frame(frame.url, entry, base)]
    if len(frames) != 1:
        return None
    return frames[0].evaluate("""() => {
        const rendered = element => {
            const rect = element.getBoundingClientRect();
            const style = getComputedStyle(element);
            return rect.width > 0 && rect.height > 0 &&
                style.visibility === "visible" && style.display !== "none";
        };
        const controls = [...document.querySelectorAll('button, [role=button], a[href]')]
            .filter(rendered);
        const vocabulary = /^(play|play now|start|new game|continue|single.?player|multiplayer|play with bot|play against ai|offline|settings|rules)$/i;
        return {
            ready: document.readyState,
            controls: controls.length,
            recognized: controls.map(element =>
                (element.getAttribute("aria-label") || element.innerText || "").trim())
                .filter(label => vocabulary.test(label)).slice(0, 20),
            canvases: [...document.querySelectorAll("canvas")].slice(0, 8).map(canvas => {
                const rect = canvas.getBoundingClientRect();
                return {width: canvas.width, height: canvas.height,
                        cssWidth: rect.width, cssHeight: rect.height,
                        rendered: rendered(canvas)};
            })
        };
    }""")


def startup_snapshot(page, frame, base, entry, path):
    from PIL import Image
    from replica_frame_discovery import exact_local_frame
    import base64

    def geometry():
        if not exact_local_frame(frame.url, entry, base):
            raise RuntimeError("Unexpected game frame")
        return frame.evaluate("""() => {
            const candidates = [...document.querySelectorAll("canvas")].map(canvas => {
                const r = canvas.getBoundingClientRect();
                const css = getComputedStyle(canvas);
                return {x:r.x, y:r.y, width:r.width, height:r.height,
                        w:canvas.width, h:canvas.height, dpr:window.devicePixelRatio,
                        visible:css.visibility === "visible" && css.display !== "none"};
            }).filter(c => c.visible && c.w && c.h && c.width >= 100 && c.height >= 100);
            if (candidates.length !== 1) return null;
            const c = candidates[0];
            const iframe = window.frameElement;
            if (window.parent !== window.top || !iframe || c.x < 0 || c.y < 0 ||
                c.x+c.width > window.innerWidth+1 || c.y+c.height > window.innerHeight+1) return null;
            const r = iframe.getBoundingClientRect();
            const sx = r.width / iframe.offsetWidth, sy = r.height / iframe.offsetHeight;
            return {x:r.x+(c.x+iframe.clientLeft)*sx, y:r.y+(c.y+iframe.clientTop)*sy,
                    width:c.width*sx, height:c.height*sy, w:c.w, h:c.h, dpr:c.dpr};
        }""")

    first = geometry()
    if not first:
        return None
    clip = {key: first[key] for key in ("x", "y", "width", "height")}
    viewport = page.viewport_size
    if (clip["x"] < 0 or clip["y"] < 0 or clip["x"] + clip["width"] > viewport["width"] or
            clip["y"] + clip["height"] > viewport["height"]):
        return None
    cdp = page.context.new_cdp_session(page)
    try:
        msg = cdp.send("Page.captureScreenshot", {
            "format": "png", "fromSurface": True, "captureBeyondViewport": False,
            "clip": {**clip, "scale": 1},
        })
    finally:
        cdp.detach()
    after = geometry()
    if not after or any(abs(first[key] - after[key]) > 2 for key in first):
        return None
    data = base64.b64decode(msg["data"], validate=True)
    import io
    with Image.open(io.BytesIO(data)) as image:
        dimensions = list(image.size)
        image.verify()
    if any(abs(actual - first[key] * first["dpr"]) > 3
           for actual, key in zip(dimensions, ("width", "height"))):
        return None
    path.write_bytes(data)
    return {"file": path.name, "sha256": sha(path), "dimensions": dimensions,
            "canvas": {"w": first["w"], "h": first["h"], "dpr": first["dpr"],
                       "cssW": first["width"], "cssH": first["height"]},
            "clip": clip, "epoch": time.time()}


STARTUP_REPLAY = {
    "wordgameswordwipe": (
        "efe86850340c9f2dc235be400da45c245bda5fea29e1da6de3cc03ba5eaddf80",
        ((.23, .36, .77, .58), (.425, .785, .575, .875)),
        ((.50, .835),), (.23, .36, .77, .58),
    ),
    "hexastack": (
        "477f3cfe49283b38340e4e3c73dded88e29b8a188d3be13bf2b81465214f1557",
        ((.02, .012, .104, .086), (.39, .87, .447, .974)),
        ((.575, .923), (.563, .584)), (.51, .519, .604, .658),
    ),
}


def startup_region_delta(source, reference, region):
    from PIL import Image, ImageChops, ImageStat

    def crop(file):
        with Image.open(file) as im:
            w, h = im.size
            x0, y0, x1, y1 = region
            return im.convert("RGB").crop((round(x0*w), round(y0*h), round(x1*w), round(y1*h))).resize((180, 90))

    return sum(ImageStat.Stat(ImageChops.difference(crop(source), crop(reference))).mean) / 3


def replay_wipe_level(page, frame, base, entry, folder, trace, reference, settled):
    from PIL import Image, ImageChops, ImageOps, ImageStat
    from replica_frame_discovery import exact_local_frame

    if sha(reference) != "9801bd5469c3d13c13ce8e085639e5e9b8c4fb7258253b7040fbad825eca05c2":
        raise ValueError("Reviewed Word Wipe level hash mismatch")
    settled_path = folder / settled["file"]
    regions = ((.392,.34,.61,.52),(.42,.55,.58,.624))
    if any(startup_region_delta(settled_path,reference,r)>12 for r in regions):
        raise RuntimeError("The reviewed Level 1 Begin state did not match")
    if not exact_local_frame(frame.url,entry,base):
        raise RuntimeError("Game frame changed before Begin")

    def point(capture,xy):
        box = capture["clip"]
        return box["x"]+xy[0]*box["width"],box["y"]+xy[1]*box["height"]

    # The intro sometimes first renders during a transition. Confirm it is
    # still the same interactive surface immediately before issuing Begin.
    page.wait_for_timeout(6500)
    ready_path = folder / "08-level-one-ready.png"
    ready = startup_snapshot(page,frame,base,entry,ready_path)
    if not ready or any(startup_region_delta(ready_path,reference,r)>12 for r in regions):
        raise RuntimeError("The reviewed Begin control did not remain visible")
    trace["captures"].append(ready)
    active_path = folder / "09-level-one-active.png"
    active = None
    for attempt in range(2):
        if not exact_local_frame(frame.url,entry,base):
            raise RuntimeError("Game frame changed before Begin")
        page.mouse.move(*point(ready,(.50,.588)))
        page.wait_for_timeout(250)
        page.mouse.down()
        try:
            page.wait_for_timeout(120)
        finally:
            page.mouse.up()
        trace["inputs"].append({"action":"click","label":"Begin the verified Level 1",
                                "attempt":attempt+1,"epoch":time.time()})
        for _ in range(9):
            page.wait_for_timeout(6500)
            observed = startup_snapshot(page,frame,base,entry,active_path)
            if not observed:
                raise RuntimeError("Could not verify Level 1 after Begin")
            modal_change = startup_region_delta(ready_path,active_path,(.34,.25,.66,.77))
            button_change = startup_region_delta(reference,active_path,(.42,.55,.58,.624))
            # During the fade the board is already readable under the modal.
            # Both solid marker colors must disappear before input is allowed.
            with Image.open(active_path) as screenshot:
                w,h = screenshot.size
                region = screenshot.convert("RGB").crop((round(.41*w),round(.55*h),
                                                          round(.59*w),round(.735*h)))
                palette = region.resize((120,100)).getdata()
                green = sum(g>100 and g>r*1.35 and g>b*1.25 for r,g,b in palette)
                orange = sum(r>120 and g>55 and r>g*1.12 and g>b*1.4 for r,g,b in palette)
            if modal_change>=20 and button_change>=25 and green<90 and orange<90:
                active = observed
                break
        if active:
            break
        if any(startup_region_delta(active_path,reference,r)>12 for r in regions):
            break
        ready = observed
    trace["captures"].append(observed)
    if not active:
        raise RuntimeError("Level 1 Begin modal did not clear")
    from replica_dynamic_gameplay import cell_ocr
    from replica_v3_adapters import word_paths
    from concurrent.futures import ThreadPoolExecutor

    def cell_position(row,col):
        return .340 + col*.0557, .05 + row*.0981

    def crop(im,xy):
        x,y=xy
        w,h=im.size
        return im.crop((round((x-.017)*w),round((y-.027)*h),
                        round((x+.017)*w),round((y+.027)*h)))

    with Image.open(active_path) as image:
        tiles = [crop(image,cell_position(row,col)) for row in range(5) for col in range(10)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        read = list(pool.map(cell_ocr,tiles))
    board = [[(read[row*10+col] or {}).get("letter","Ω") for col in range(10)] for row in range(5)]
    candidates = ("STONE","WATER","TRAIN","NOTE","STAR","CARE","TEAR","TONE","READ",
                  "THE","AND","NOT","TEN","RED","TEA","EAT","SEA","EAR","ARE","ONE",
                  "CAT","DOG","TOP","POT","ANT","TAP","RAT","ART","SET","SIT",
                  "TIN","NET","SUN","HOT","COT","TAR","OAT","CAR","RAN","RUN","TOE")
    candidate = next(((word,paths[0]) for word in candidates
                      if (paths:=word_paths(board,word,bent=True)["paths"])),None)
    trace["wordwipe_first_word_guard"] = {
        "recognized_rows":["".join(row) for row in board],
        "recognized_tiles":sum(tile is not None for tile in read),
        "candidate":candidate,
    }
    if candidate is None:
        return
    word,route = candidate
    positions = [cell_position(row,col) for row,col in route]
    current_path = folder / "10-before-first-word.png"
    current = startup_snapshot(page,frame,base,entry,current_path)
    if not current:
        raise RuntimeError("Could not verify the live puzzle before the word trace")
    with Image.open(active_path) as before, Image.open(current_path) as now:
        for xy in positions:
            left=crop(before,xy).convert("L")
            right=crop(now,xy).convert("L")
            if ImageStat.Stat(ImageChops.difference(left,right)).mean[0]>7:
                raise RuntimeError("The reviewed live word path changed before input")
    if not exact_local_frame(frame.url,entry,base):
        raise RuntimeError("Game frame changed before the reviewed word input")
    trace["captures"].append(current)
    page.mouse.move(*point(current,positions[0]))
    page.mouse.down()
    try:
        for xy in positions[1:]:
            page.mouse.move(*point(current,xy),steps=8)
    finally:
        page.mouse.up()
    trace["inputs"].append({"action":"drag","label":"Submit OCR-matched "+word,
                            "positions":route,"epoch":time.time()})
    page.wait_for_timeout(2400)
    answered_path = folder / "11-after-first-word.png"
    answered = startup_snapshot(page,frame,base,entry,answered_path)
    if not answered:
        raise RuntimeError("Could not verify Word Wipe after word submission")
    trace["captures"].append(answered)
    trace["wordwipe_score_region_delta"] = startup_region_delta(current_path,answered_path,(.16,.08,.28,.14))


def replay_startup_input(page, frame, base, entry, folder, trace, game, reference, level_reference=None):
    expected_sha, guards, points, outcome_region = STARTUP_REPLAY[game]
    if sha(reference) != expected_sha:
        raise ValueError("Reviewed startup reference hash mismatch")
    initial_path = folder / "04-before-first-input.png"
    for _ in range(10):
        page.wait_for_timeout(1750)
        shot = startup_snapshot(page, frame, base, entry, initial_path)
        if shot and all(startup_region_delta(initial_path, reference, r) < 14 for r in guards):
            break
    else:
        raise RuntimeError("The reviewed start state did not match; no input sent")
    trace["captures"].append(shot)
    trace["startup_reference_sha256"] = expected_sha
    box = shot["clip"]
    def point(pair):
        return box["x"] + pair[0] * box["width"], box["y"] + pair[1] * box["height"]
    from replica_frame_discovery import exact_local_frame
    if not exact_local_frame(frame.url, entry, base):
        raise RuntimeError("Game frame changed before input")
    if len(points) == 1:
        page.mouse.click(*point(points[0]))
    else:
        page.mouse.move(*point(points[0]))
        page.mouse.down()
        try:
            page.mouse.move(*point(points[1]), steps=20)
        finally:
            page.mouse.up()
    trace["inputs"].append({"action": "click" if len(points) == 1 else "drag",
                            "points": points, "epoch": time.time()})
    page.wait_for_timeout(2600)
    final_path = folder / "05-after-first-input.png"
    result = startup_snapshot(page, frame, base, entry, final_path)
    if not result:
        raise RuntimeError("Could not verify the frame after first input")
    trace["captures"].append(result)
    change = startup_region_delta(initial_path, final_path, outcome_region)
    trace["first_input_region_delta"] = change
    if change < 10:
        raise RuntimeError("Expected first-input region did not visibly change")
    if game == "wordgameswordwipe":
        # Let the real SDK complete its normal midgame transition.
        page.wait_for_timeout(10000)
        followup = startup_snapshot(page,frame,base,entry,folder / "06-after-midgame-transition.png")
        if followup:
            trace["captures"].append(followup)
        page.wait_for_timeout(45000)
        settled = startup_snapshot(page,frame,base,entry,folder / "07-after-level-loader.png")
        if settled:
            trace["captures"].append(settled)
            if level_reference:
                replay_wipe_level(page,frame,base,entry,folder,trace,level_reference,settled)


def local_probe(base, game, entry, folder, recipe_file=None, sdk_probe=False, wordwipe_menu=False, v4_model=None, capture_mode="clip", viewport=(3200,2000), public_asset=None, startup_diagnostic=False, extra_public_asset=None, startup_reference=None, startup_level_reference=None):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    folder.mkdir(parents=True, exist_ok=False)
    trace = {"game": game, "status": "PARTIAL", "requests": [], "captures": [],
             "elements": [], "inputs": [], "errors": [], "entry": entry}
    trace["network_mode"] = "PUBLIC_SDK_DIAGNOSTIC_ONLY" if sdk_probe else "OFFLINE"
    assets = {}
    for key, asset in (("public_asset", public_asset), ("extra_public_asset", extra_public_asset)):
        if asset is None:
            continue
        url, mime, body = asset
        trace["network_mode"] = "EXACT_PUBLIC_ASSET_DIAGNOSTIC"
        record = {"url": url, "sha256": hashlib.sha256(body).hexdigest(),
                  "bytes": len(body), "fulfilled": False}
        trace[key] = record
        assets[url] = mime, body, record
    sdk_url = SDK_PROBES.get(game) if sdk_probe else None
    sdk_bytes = None
    if sdk_url:
        try:
            sdk_bytes = fetch_public_sdk(sdk_url)
            trace["sdk_sha256"] = hashlib.sha256(sdk_bytes).hexdigest()
        except Exception as e:
            trace["sdk_fetch_error"] = type(e).__name__
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-proxy-server"])
        ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]},
                                  device_scale_factor=1, service_workers="block")
        # Local-only probe: no external game requests or account actions.
        def route_request(r):
            if sdk_bytes is not None and r.request.url == sdk_url and r.request.method == "GET":
                trace["sdk_supplied"] = True
                r.fulfill(status=200, content_type="application/javascript", body=sdk_bytes)
            elif r.request.url in assets and r.request.method == "GET":
                mime, body, record = assets[r.request.url]
                record["fulfilled"] = True
                r.fulfill(status=200, content_type=mime, body=body)
            elif r.request.url.startswith((base + "/", "data:", "blob:")):
                r.continue_()
            else:
                r.abort()
        ctx.route("**/*", route_request)
        if hasattr(ctx, "route_web_socket"):
            ctx.route_web_socket("**/*", lambda ws: ws.close())
        observer = Path(__file__).with_name("replica_runtime_observer.js")
        if observer.is_file() and not (startup_diagnostic and game == "wordgameswordwipe"):
            ctx.add_init_script(path=str(observer))
        page = ctx.new_page()
        if startup_diagnostic and game == "cardsheartsclassic":
            cdp = ctx.new_cdp_session(page)
            cdp.send("Runtime.enable")
            def exception_location(event):
                details = event.get("exceptionDetails") or {}
                stack = (details.get("stackTrace") or {}).get("callFrames", [])
                local = []
                for item in [details, *stack]:
                    url = item.get("url") or ""
                    if not url.startswith(base + "/"):
                        continue
                    local.append({"path": urlsplit(url).path, "line": item.get("lineNumber"),
                                  "column": item.get("columnNumber")})
                if local:
                    locations = trace.setdefault("startup_exception_locations", [])
                    if len(locations) < 12:
                        locations.append(local[:8])
            cdp.on("Runtime.exceptionThrown", exception_location)
        from replica_v3_response_bytes import attach
        if not sdk_probe:
            attach(page,base,trace)
        page.on("requestfailed", lambda r: trace.setdefault("failed_requests", []).append(
            {"url": clean_url(r.url), "failure": r.failure}))
        page.on("response", lambda r: trace["requests"].append(
            {"url": clean_url(r.url), "status": r.status}))
        def record_page_error(error):
            trace["errors"].append(type(error).__name__)
            if not startup_diagnostic:
                return
            details = trace.setdefault("startup_errors", [])
            if len(details) >= 30:
                return
            message = getattr(error, "message", "") or ""
            stack = (getattr(error, "stack", "") or "") + "\n" + message
            categories = [
                label for label, pattern in (
                    ("undefined_or_null", r"undefined|null|not defined"),
                    ("unsupported_origin", r"domain|origin|host"),
                    ("network_or_fetch", r"network|fetch|load|request"),
                    ("renderer", r"canvas|webgl|renderer|context"),
                    ("sdk", r"sdk|gamepush|marketjs|firebase"),
                ) if re.search(pattern, message, re.IGNORECASE)
            ]
            # Keep stack locations from the verified local build without query
            # parameters, exception text or resource identifiers from third parties.
            local_frames = re.findall(re.escape(base) + r"(/[a-zA-Z0-9._/%-]+):([0-9]+):([0-9]+)", stack)
            result = {"type": getattr(error, "name", type(error).__name__),
                      "message_categories": categories, "local_frames": local_frames[:8]}
            missing = re.fullmatch(r"([a-zA-Z_$][a-zA-Z0-9_$]{0,50}) is not defined", message.splitlines()[0] if message else "")
            if result["type"] == "ReferenceError" and missing:
                result["undefined_identifier"] = missing.group(1)
            details.append(result)
        page.on("pageerror", record_page_error)
        try:
            with build_opener(ProxyHandler({})).open(
                    base + "/reskinner/catalog.json", timeout=10) as response:
                catalog_probe = json.load(response)
                trace["catalog_http"] = response.status
            if not any(row["id"] == game and row.get("entry") == entry
                       for row in catalog_probe["games"]):
                raise RuntimeError("Catalog entry mismatch")
            target = base + "/reskinner/?replica_v2=" + game + "#game=" + game
            response = page.goto(target, wait_until="commit", timeout=30000)
            trace["navigation_status"] = response.status if response else None
            from replica_frame_discovery import exact_local_frame, find_game_canvas
            if startup_diagnostic and game in {"wordgameswordwipe", "hexastack"}:
                path = folder / "01-local-render.png"
                for _ in range(10):
                    page.wait_for_timeout(1750)
                    frames = [f for f in page.frames if exact_local_frame(f.url, entry, base)]
                    if len(frames) != 1:
                        continue
                    shot = startup_snapshot(page, frames[0], base, entry, path)
                    if shot:
                        trace["captures"].append(shot)
                        page.wait_for_timeout(20000)
                        later = startup_snapshot(page, frames[0], base, entry,
                                                 folder / "02-startup-after-wait.png")
                        if later:
                            trace["captures"].append(later)
                        if game == "wordgameswordwipe":
                            page.wait_for_timeout(35000)
                            final = startup_snapshot(page, frames[0], base, entry,
                                                     folder / "03-startup-after-wait.png")
                            if final:
                                trace["captures"].append(final)
                        if startup_reference:
                            replay_startup_input(page, frames[0], base, entry, folder, trace,
                                                 game, startup_reference, startup_level_reference)
                        trace["status"] = "CAPTURE_REVIEW_REQUIRED"
                        return {"captures": len(trace["captures"]), "inputs": len(trace["inputs"]),
                                "status": trace["status"]}
            frame, canvas = find_game_canvas(page, entry, trace, timeout=85)
            if canvas is None:
                if startup_diagnostic:
                    try:
                        trace["startup_surface"] = startup_surface(page, base, entry)
                    except Exception as error:
                        trace["startup_surface_error"] = type(error).__name__
                raise RuntimeError("Verified local game canvas not reached")
            def capture(name):
                dims = canvas.evaluate("e=>({w:e.width,h:e.height,dpr:devicePixelRatio,"
                                       "cssW:e.getBoundingClientRect().width,"
                                       "cssH:e.getBoundingClientRect().height})")
                path = folder / (name + ".png")
                from replica_canvas_capture import grab
                grab(page,frame,canvas,entry,base,path,mode=capture_mode)
                with Image.open(path) as im:
                    size = list(im.size)
                    im.verify()
                try:
                    snapshot = frame.evaluate("() => window.__replicaAuditObserve?.() || null")
                    if snapshot:
                        trace.setdefault("runtime_observations", []).append(
                            {"capture": path.name, "data": snapshot})
                except Exception:
                    pass
                trace["captures"].append({"file": path.name, "sha256": sha(path),
                                          "dimensions": size, "canvas": dims,
                                          "epoch": time.time()})
            page.wait_for_timeout(4000)
            capture("01-local-render")
            # SDK probes are diagnostic only, without any gameplay/account interaction.
            for label in (() if startup_diagnostic or sdk_probe or public_asset is not None else ("Play", "Start", "Play now")):
                btn = frame.get_by_role("button", name=label, exact=True)
                if btn.count() == 1 and btn.is_visible():
                    btn.click(timeout=4000)
                    trace["inputs"].append({"action": "click", "label": label})
                    page.wait_for_timeout(3000)
                    break
            capture("02-local-after-probe")
            if wordwipe_menu and sdk_probe and game == "wordgameswordwipe":
                from replica_v3_wordwipe_menu import run
                run(page,frame,canvas,entry,base,folder,capture,trace)
            if not sdk_probe and recipe_file is not None and recipe_file.is_file():
                from replica_evidence_tools import replay
                recipe = json.loads(recipe_file.read_text(encoding="utf-8"))
                trace["replay"] = replay(page, frame, canvas, recipe, game, entry, capture)
            contract_file = folder.parent.parent / "reviewed-v3-contract.json"
            if not sdk_probe and contract_file.is_file():
                import io
                from replica_v3_explorer import validate_contract, explore
                from replica_frame_discovery import exact_local_frame
                contract = validate_contract(json.loads(contract_file.read_text(encoding="utf-8")),game,entry)
                def snapshot():
                    from replica_canvas_capture import grab
                    return Image.open(io.BytesIO(grab(page,frame,canvas,entry,base,mode=capture_mode))).convert("RGB")
                def act(edge):
                    if not exact_local_frame(frame.url,entry,base):
                        raise RuntimeError("Frame changed before V3 input")
                    box = canvas.bounding_box(timeout=2000)
                    if not box or min(box["width"],box["height"]) < 100:
                        raise RuntimeError("Game canvas lost")
                    def point(pair):
                        return box["x"]+pair[0]*box["width"],box["y"]+pair[1]*box["height"]
                    if edge["kind"] == "click":
                        page.mouse.click(*point(edge["at"]))
                    else:
                        page.mouse.move(*point(edge["at"]))
                        page.mouse.down()
                        try:
                            page.mouse.move(*point(edge["to_point"]),steps=12)
                        finally:
                            page.mouse.up()
                    page.wait_for_timeout(800)
                    capture("v3-edge-"+str(len(trace["inputs"])))
                    trace["inputs"].append({"action":edge["kind"],"expected":edge["expected"]})
                if v4_model:
                    from replica_agent_loop import run
                    trace["v4_transitions"] = run(v4_model,snapshot,act,contract,contract_file.parent)
                else:
                    trace["v3_transitions"] = explore(snapshot,act,contract,contract_file.parent)
            trace["elements"] = frame.locator("button, [role=button], canvas, input").evaluate_all(
                "(es)=>es.slice(0,300).map(e=>({tag:e.tagName,role:e.getAttribute('role'),"
                "text:(e.innerText||'').slice(0,100),bounds:e.getBoundingClientRect().toJSON()}))")
        except Exception as e:
            trace["error_type"] = type(e).__name__
            trace["error_detail"] = str(e)[:1200]
            trace["status"] = "BLOCKED_OR_PARTIAL"
        finally:
            dump(folder / "trace.json", trace)
            ctx.close()
            browser.close()
    return {"captures": len(trace["captures"]), "inputs": len(trace["inputs"]),
            "status": trace["status"]}

def run_game(game, args, catalog, roots, base, run_id):
    root = args.staging / game
    root.mkdir(exist_ok=True)
    result = {"game": game, "phases": {}, "certified": False}
    cp = root / "gate-checkpoint.json"
    # Lock only this worker's own tasks, never overwrite a previous lock.
    lock = root / ".replica-v2.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        return {"game": game, "status": "LOCKED", "certified": False}
    try:
        row = catalog.get(game)
        if not row:
            result["status"] = "MISSING_LOCAL_CATALOG"
            return result
        folder = root / ("v2-" + run_id)
        folder.mkdir(exist_ok=False)
        if args.sdk_probe:
            result["phases"]["sdk_probe"] = local_probe(base, game, row.get("entry"),
                folder / "sdk-diagnostic", sdk_probe=True, wordwipe_menu=args.wordwipe_menu, capture_mode=args.capture_mode, viewport=tuple(args.viewport))
            result["status"] = "SDK_DIAGNOSTIC_ONLY"
            return result
        prior = json.loads(cp.read_text(encoding="utf-8")) if cp.is_file() else None
        if prior is None and row.get("entry"):
            build = "preview-entry:" + str(row["entry"])
            prior = {"schema_version": 2, "reference_build_id": build,
                     "gates": [{"id": g, "reference_build_id": build,
                                "status": "UNKNOWN", "missing": [NEXT[g]],
                                "evidence": []} for g in GATES]}
            dump(cp, prior)
        result["pending"] = phase_queue(prior)
        if any(x["gate"] == "local_gameplay" for x in result["pending"]):
            try:
                result["phases"]["local"] = local_probe(base, game, row.get("entry"), folder / "local",
                                                   root / "reviewed-local-replay.json", v4_model=args.v4_model, capture_mode=args.capture_mode, viewport=tuple(args.viewport))
            except Exception as exc:
                result["phases"]["local"] = {"status": "BLOCKED", "error": type(exc).__name__}
        if any(x["gate"] == "original_gameplay" for x in result["pending"]):
            # Reuse an existing original capture, if present; no false PASS.
            prior_refs = []
            for previous in root.glob("original-portal-*/trace.json"):
                try:
                    old=json.loads(previous.read_text(encoding="utf-8"))
                    if old.get("status")=="BLOCKED_OR_PARTIAL" or not old.get("reference_frame"):continue
                    shots=old.get("captures",[])
                    if not shots:continue
                    if all(Path(c["file"]).name==c["file"] and (previous.parent/c["file"]).is_file() and sha(previous.parent/c["file"])==c.get("sha256") for c in shots):prior_refs.append(previous)
                except (OSError,ValueError,KeyError,TypeError):continue
            if prior_refs:
                result["phases"]["reference"] = {"status": "REVIEW_REQUIRED",
                                                 "traces": len(prior_refs)}
            else:
                try:
                    from capture_private_reference import run, REFERENCES
                    from playwright.sync_api import sync_playwright
                    if game not in REFERENCES:
                        raise ValueError("Reference not configured")
                    with sync_playwright() as p:
                        browser = p.chromium.launch(headless=True)
                        try:
                            result["phases"]["reference"] = run(browser, game, args.staging)
                        finally:
                            browser.close()
                except Exception as exc:
                    result["phases"]["reference"] = {"status": "BLOCKED", "error": type(exc).__name__}
        if any(x["gate"] == "assets" for x in result["pending"]):
            try:
                from reconcile_private_audit_assets import reconcile
                result["phases"]["assets"] = reconcile(row, args.repo, roots, args.staging)
            except Exception as exc:
                result["phases"]["assets"] = {"status": "BLOCKED", "error": type(exc).__name__}
        # Independent deterministic candidates. Never green a gate.
        try:
            from replica_evidence_tools import analyze_trace, atlas_candidates
            trace_file = folder / "local" / "trace.json"
            if trace_file.is_file():
                analysis = analyze_trace(trace_file)
                dump(folder / "visual-candidates.json", analysis)
                result["phases"]["visual_candidates"] = {
                    "status": analysis["status"], "images": len(analysis["images"]),
                    "issues": len(analysis["issues"])}
            mirror_root = roots.get(game)
            if mirror_root and Path(mirror_root).is_dir():
                atlas = atlas_candidates(Path(mirror_root))
                dump(folder / "atlas-candidates.json", atlas)
                result["phases"]["atlas_candidates"] = {
                    "status": atlas["status"], "frames": len(atlas["frames"]),
                    "unresolved": len(atlas["unresolved_formats"])}
        except Exception as exc:
            result["phases"]["evidence_analysis"] = {"status": "BLOCKED",
                                                      "error": type(exc).__name__}
        # Hash reviewable evidence without modifying original captures.
        evidence = [{"file": p.relative_to(root).as_posix(), "sha256": sha(p)}
                    for p in sorted(folder.rglob("*")) if p.is_file()]
        result["evidence"] = evidence
        result["status"] = "REVIEW_AND_ADAPTER_REQUIRED"
        if cp.is_file():
            from validate_replica_gate import validate
            check = validate(cp, "preassembly")
            result["preassembly_ready"] = check["ready"]
            result["certified"] = validate(cp, "delivery")["ready"]
        return result
    finally:
        dump(root / ("v2-result-" + run_id + ".json"), result)
        lock.rmdir()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--staging", type=Path)
    ap.add_argument("--downloads", type=Path, default=Path.home()/"Downloads")
    ap.add_argument("--games", nargs="+")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--sdk-probe", action="store_true")
    ap.add_argument("--wordwipe-menu", action="store_true")
    ap.add_argument("--capture-mode",choices=("clip","element","cdp"),default="clip")
    ap.add_argument("--viewport",type=int,nargs=2,default=[3200,2000])
    ap.add_argument("--v4-model", choices=("qwen3.5:2b","qwen3.5:4b","qwen3.5:9b"))
    args = ap.parse_args()
    if args.self_test:
        assert len(phase_queue(None)) == 12
        assert len(phase_queue({"schema_version": 2, "gates": [
            {"id": "assets", "status": "PASS"}]})) == 11
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"result.json"
            dump(p, {"safe": True})
            assert json.loads(p.read_text())["safe"]
            assert len(sha(p)) == 64
        print("PASS: queue and atomic persistence fixtures")
        return
    if not args.repo or not args.staging or not args.games:
        ap.error("repo, staging and games are required")
    if not all(1000<=x<=3840 for x in args.viewport):raise ValueError("Viewport budget")
    args.repo = args.repo.resolve()
    args.staging = args.staging.resolve()
    if args.staging.is_relative_to(args.repo) or not args.staging.is_dir():
        raise ValueError("Existing private staging outside repo required")
    if not 1 <= args.workers <= 3 or len(set(args.games)) != len(args.games):
        raise ValueError("Invalid concurrency or duplicate title")
    if any(not re.fullmatch("[a-z0-9]+", g) for g in args.games):
        raise ValueError("Invalid game ID")
    if args.v4_model:
        if args.workers != 1 or args.sdk_probe:
            raise ValueError("V4 requires one offline worker")
        from replica_agent_loop import memory_guard
        memory_guard(args.v4_model)
    if args.wordwipe_menu and (not args.sdk_probe or args.games != ["wordgameswordwipe"]):
        raise ValueError("Reviewed menu probe limited to Word Wipe SDK diagnostic")
    if args.sdk_probe and any(g not in SDK_PROBES for g in args.games):
        raise ValueError("SDK diagnostic limited to reviewed titles")
    sys.path.insert(1, str(args.repo/"scripts"))
    from serve_local_mirrors import build_index
    catalog, roots = build_index(args.downloads, args.repo)
    by_id = {g["id"]: g for g in catalog["games"]}
    run_id = str(time.time_ns())
    control = args.staging / ("control-v2-" + run_id)
    control.mkdir()
    ready = control / "server-ready.json"
    # Dedicated child prevents browser/relay process state from affecting server.
    with (control / "server.log").open("wb") as log:
        child = subprocess.Popen([sys.executable, "-u",
            str(Path(__file__).with_name("replica_private_server.py")),
            "--repo", str(args.repo), "--downloads", str(args.downloads),
            "--ready", str(ready)], stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 90
            while not ready.is_file() and child.poll() is None and time.monotonic() < deadline:
                time.sleep(0.25)
            if not ready.is_file() or child.poll() is not None:
                raise RuntimeError("Private mirror child not ready; inspect server.log")
            port = json.loads(ready.read_text(encoding="utf-8"))["port"]
            base = "http://127.0.0.1:" + str(port)
            with build_opener(ProxyHandler({})).open(
                    base + "/reskinner/catalog.json", timeout=30) as response:
                served = json.load(response)
                if response.status != 200 or not served.get("games"):
                    raise RuntimeError("Private mirror preflight failed")
            print("V2_START", len(args.games), args.workers, flush=True)
            with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
                tasks = {pool.submit(run_game, g, args, by_id, roots, base, run_id): g
                         for g in args.games}
                for task in cf.as_completed(tasks):
                    try:
                        r = task.result()
                    except Exception as e:
                        r = {"game": tasks[task], "status": "ERROR", "error": type(e).__name__}
                    print("V2_RESULT", json.dumps({k:v for k,v in r.items()
                          if k not in ("pending","evidence")}), flush=True)
        finally:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=10)
if __name__ == "__main__":
    main()

