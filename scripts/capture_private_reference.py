#!/usr/bin/env python3
"""Capture anonymous official portal game canvases into private staging.

No upload, no access-control bypass, no ads or account actions, no gate PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright

REFERENCES = {
    "idlecrusherclicker": "crusher-clicker",
    "blocksandthatit": "block-tour-kfz",
    "wordgameswordsearchlyg": "word-search-lyg",
    "wordgameswordwipe": "word-wipe",
    "mahjongg": "mahjongg-solitaire",
    "cardsheartsclassic": "hearts-classic",
    "hexastack": "hexa-stack",
    "cardsdominoduel": "domino-duel-uit",
    "cardssocialsolitaire": "social-solitaire",
    "cuttherope": "cut-the-rope-ebx",
}


def clean_url(url):
    u = urlsplit(url)
    return u.scheme + "://" + (u.hostname or "") + u.path


def game_canvas(page, slug, seconds=40):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        options = []
        for frame in page.frames:
            u = urlsplit(frame.url)
            if not u.hostname or not u.hostname.endswith(".game-files.crazygames.com"):
                continue
            if slug not in u.hostname.split(".")[0] and slug not in u.path.split("/"):
                continue
            try:
                canvases = frame.locator("canvas")
                for i in range(min(canvases.count(), 16)):
                    c = canvases.nth(i)
                    box = c.bounding_box(timeout=1000)
                    if box and box["width"] >= 100 and box["height"] >= 100 and c.is_visible():
                        options.append((box["width"] * box["height"], frame, c))
            except Exception:
                continue
        if options:
            return max(options, key=lambda x: x[0])[1:]
        page.wait_for_timeout(1000)
    raise RuntimeError("Expected visible game canvas not reached")


def capture(page, frame, canvas, folder, name):
    path = folder / (name + ".png")
    dims = canvas.evaluate(
        "e=>({width:e.width,height:e.height,cssWidth:e.getBoundingClientRect().width,"
        "cssHeight:e.getBoundingClientRect().height,dpr:devicePixelRatio})")
    box = canvas.bounding_box(timeout=3000)
    if not box:
        raise RuntimeError("Missing canvas bounds")
    canvas.screenshot(path=str(path), timeout=15000, animations="allow")
    with Image.open(path) as im:
        im.verify()
    with Image.open(path) as im:
        size = list(im.size)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"file": path.name, "sha256": digest, "png_size": size, "canvas": dims,
            "box": box, "frame": clean_url(frame.url), "epoch": time.time()}


def reject_optional(page,trace):
    # Only explicit privacy-preserving consent controls on the official portal/CMP.
    # Never click a generic Continue/Accept control or bypass an overlay.
    labels=("Reject all","Reject All","Reject all cookies","Decline all","Decline All",
            "Only necessary","Necessary only","Use necessary cookies only")
    for _ in range(6):
        for frame in page.frames:
            u=urlsplit(frame.url)
            if u.scheme!="https" or not u.hostname:continue
            if not (u.hostname=="www.crazygames.com" or
                    u.hostname.endswith(".crazygames.com") or
                    u.hostname.endswith(".consentmanager.net") or
                    u.hostname.endswith(".onetrust.com")):continue
            try:
                for label in labels:
                    button=frame.get_by_role("button",name=label,exact=True)
                    if button.count()==1 and button.is_visible():
                        button.click(timeout=3500)
                        trace["inputs"].append({"action":"reject-optional-consent",
                            "label":label,"epoch":time.time()})
                        page.wait_for_timeout(1500)
                        return True
            except Exception:continue
        page.wait_for_timeout(1000)
    return False

def run(browser, game, dest):
    slug = REFERENCES[game]
    folder = dest / game / ("original-portal-" + str(int(time.time())))
    folder.mkdir(parents=True, exist_ok=False)
    ctx = browser.new_context(viewport={"width": 3200, "height": 2000},
                              device_scale_factor=1, locale="en-US")
    page = ctx.new_page()
    errors, resources, shots, inputs = [], [], [], []
    page.on("pageerror", lambda e: errors.append(type(e).__name__))
    def response(r):
        u = urlsplit(r.url)
        if u.hostname and u.hostname.endswith(".game-files.crazygames.com"):
            resources.append({"url": clean_url(r.url), "status": r.status,
                              "mime": r.headers.get("content-type")})
    page.on("response", response)
    trace = {"schema": 1, "game": game, "portal": "https://www.crazygames.com/game/" + slug,
             "viewport": [3200, 2000], "dpr": 1, "captures": shots,
             "inputs": inputs, "errors": errors, "resources": resources,
             "status": "PARTIAL_NOT_CERTIFIED"}
    try:
        r = page.goto(trace["portal"], wait_until="domcontentloaded", timeout=30000)
        trace["http_status"] = r.status if r else None
        if r is None or r.status >= 400 or urlsplit(page.url).hostname != "www.crazygames.com":
            raise RuntimeError("Portal HTTP or redirect gate")
        page.wait_for_timeout(2500)
        trace["optional_consent_rejected"]=reject_optional(page,trace)
        for label in ("Play now", "Play game", "Play"):
            button = page.get_by_role("button", name=label, exact=True)
            if button.count() == 1 and button.is_visible():
                button.click(timeout=4000)
                inputs.append({"action": "portal-launch", "label": label, "epoch": time.time()})
                break
        frame, canvas = game_canvas(page, slug)
        page.wait_for_timeout(2500)
        if not trace["optional_consent_rejected"]:
            trace["optional_consent_rejected"]=reject_optional(page,trace)
        page.wait_for_timeout(6500)
        frame, canvas = game_canvas(page, slug, 10)
        shots.append(capture(page, frame, canvas, folder, "01-initial-render"))
        page.wait_for_timeout(6000)
        frame, canvas = game_canvas(page, slug, 10)
        shots.append(capture(page, frame, canvas, folder, "02-stable-render-probe"))
        trace["reference_frame"] = clean_url(frame.url)
    except Exception as exc:
        trace["status"] = "BLOCKED_OR_PARTIAL"
        trace["exception_type"] = type(exc).__name__
        trace["exception_detail"] = str(exc)[:300]
    finally:
        (folder / "trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
        ctx.close()
    return {"game": game, "folder": folder.name, "captures": len(shots),
            "dimensions": [x["png_size"] for x in shots],
            "reference_frame": trace.get("reference_frame"),
            "resources": len(resources), "status": trace["status"]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--staging", type=Path, required=True)
    p.add_argument("--games", nargs="+", choices=list(REFERENCES), required=True)
    args = p.parse_args()
    if not args.staging.is_dir() or ".git" in args.staging.parts:
        raise RuntimeError("Existing private staging required")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for game in args.games:
            print(json.dumps(run(browser, game, args.staging)), flush=True)
        browser.close()


if __name__ == "__main__":
    main()
