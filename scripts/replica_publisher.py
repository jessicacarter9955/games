#!/usr/bin/env python3
"""Guarded private Vercel staging and online byte verification; no auto-promote."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen
from validate_replica_gate import validate, sha256


def origin(url):
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or not u.hostname.endswith(".vercel.app")
            or u.netloc != u.hostname or u.path not in ("", "/") or u.query or u.fragment):
        raise ValueError("Expected exact HTTPS Vercel origin")
    return "https://" + u.hostname


def verify_package(package, checkpoint):
    package = package.resolve()
    status = validate(checkpoint, "preassembly")
    if not status["ready"]:
        raise ValueError("Preassembly gate not green")
    idx = json.loads((package/"private-package-index.json").read_text(encoding="utf-8"))
    if idx.get("checkpoint_sha256") != sha256(checkpoint):
        raise ValueError("Checkpoint changed")
    static = package/".vercel/output/static"
    if not static.resolve().is_relative_to(package):
        raise ValueError("External output directory")
    if any(p.is_symlink() for p in (package/".vercel/output").rglob("*")):
        raise ValueError("Symlink in package")
    current = {p.relative_to(static).as_posix(): sha256(p)
               for p in static.rglob("*") if p.is_file()}
    if current != idx.get("files") or not {"index.html", "revision.json"}.issubset(current):
        raise ValueError("Package hash mismatch or unexpected files")
    if json.loads((static/"revision.json").read_text(encoding="utf-8"))["revision"] != idx["revision"]:
        raise ValueError("Revision mismatch")
    config = json.loads((static.parent/"config.json").read_text(encoding="utf-8"))
    if config != {"version": 3}:
        raise ValueError("Unexpected Vercel routes or functions")
    if {x.name for x in static.parent.iterdir()} != {"static", "config.json"}:
        raise ValueError("Unexpected output files")
    return idx


def api(path, team):
    token = os.environ.get("VERCEL_TOKEN")
    if not token:
        raise RuntimeError("No preconfigured Vercel API authorization")
    query = "?" + urlencode({"teamId": team}) if team.startswith("team_") else ""
    req = Request("https://api.vercel.com" + path + query,
                  headers={"Authorization": "Bearer " + token})
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def verify_project(project_id, team, project_name):
    data = api("/v9/projects/" + quote(project_id, safe=""), team)
    if (data.get("id") != project_id or data.get("name") != project_name
            or data.get("accountId") != team
            or (data.get("ssoProtection") or {}).get("deploymentType") != "all"):
        raise RuntimeError("Exact project identity or All Deployments protection not verified")
    if data.get("protectionBypass") or data.get("deploymentProtectionExceptions"):
        raise RuntimeError("Review protection exceptions before staging")


def check_anonymous(url, path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = p.request.new_context()
        try:
            response = ctx.get(origin(url) + "/" + quote(path, safe="/"),
                               max_redirects=0, timeout=20000)
            status = response.status
            if status in (401, 403):
                return
            if status in (301, 302, 303, 307, 308):
                location = response.headers.get("location", "")
                dest = urlsplit(location)
                if dest.scheme == "https" and dest.hostname == "vercel.com" and (
                        "/sso" in dest.path or "/login" in dest.path):
                    return
            raise RuntimeError("Anonymous denial not verified")
        finally:
            ctx.dispose()


def check_live(url, idx, storage_state):
    from playwright.sync_api import sync_playwright
    root = origin(url)
    # Auth state stays on local machine; no bypass tokens or cookie printing.
    if not storage_state.is_file():
        raise ValueError("Existing authorized browser storage state required")
    for path in idx["files"]:
        check_anonymous(root, path)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(storage_state=str(storage_state))
        try:
            page = ctx.new_page()
            response = page.goto(root + "/index.html", wait_until="domcontentloaded", timeout=30000)
            if response is None or response.status != 200 or urlsplit(page.url).hostname != urlsplit(root).hostname:
                raise RuntimeError("Authenticated page not verified")
            for path, digest in idx["files"].items():
                r = ctx.request.get(root + "/" + quote(path, safe="/"),
                                    max_redirects=0, timeout=30000)
                if r.status != 200 or hashlib.sha256(r.body()).hexdigest() != digest:
                    raise RuntimeError("Live file differs from approved package")
            page.locator("img").evaluate_all("(xs)=>Promise.all(xs.map(e=>e.decode()))")
            if not page.locator("img").count():
                raise RuntimeError("No live screenshots")
            for href in page.locator("a").evaluate_all("(xs)=>xs.map(e=>e.getAttribute('href'))"):
                if href.startswith("#"):
                    if page.locator("[id=" + json.dumps(href[1:]) + "]").count() != 1:
                        raise RuntimeError("Broken state anchor")
                elif href not in idx["files"]:
                    raise RuntimeError("Unapproved report link")
        finally:
            ctx.close()
            browser.close()
    return {"url": root, "http_status": 200, "links_ok": True,
            "screenshots_ok": True, "downloads_ok": True, "anonymous_denied": True,
            "revision": idx["revision"], "status": "STAGED_VERIFIED_NOT_PROMOTED"}


def stage(args, idx):
    if args.project_name != "2night-private-audits":
        raise ValueError("Unexpected target name; use reviewed existing project")
    verify_project(args.project_id, args.team, args.project_name)
    check_anonymous(args.existing_url, "index.html")
    # Link only the verified existing project, no creation or security changes.
    package = args.package.resolve()
    target = package/".vercel/project.json"
    link = {"orgId": args.team, "projectId": args.project_id}
    if target.exists() and any(json.loads(target.read_text())[k] != v for k,v in link.items()):
        raise RuntimeError("Local project link differs")
    target.write_text(json.dumps(link), encoding="utf-8")
    result = subprocess.run([str(args.cli.resolve()), "deploy", "--prebuilt", "--prod",
                             "--skip-domain", "--yes"], cwd=package,
                            capture_output=True, text=True, timeout=300)
    if result.returncode:
        raise RuntimeError("Vercel staging command failed")
    url = origin(result.stdout.strip().splitlines()[-1])
    info = api("/v13/deployments/" + quote(urlsplit(url).hostname, safe=""), args.team)
    if info.get("projectId") != args.project_id or info.get("readyState") != "READY":
        raise RuntimeError("Staged deployment identity not verified")
    verify_project(args.project_id, args.team, args.project_name)
    return check_live(url, idx, args.storage_state)


def self_test():
    assert origin("https://audit.vercel.app/") == "https://audit.vercel.app"
    for value in ("https://audit.vercel.app.evil.example", "http://audit.vercel.app",
                  "https://audit.vercel.app/?secret=x", "https://x@audit.vercel.app"):
        try:
            origin(value)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected URL accepted")
    print("PASS: exact Vercel URL fixture checks")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--checkpoint", type=Path)
    p.add_argument("--package", type=Path)
    p.add_argument("--storage-state", type=Path)
    p.add_argument("--verify-url")
    p.add_argument("--stage", action="store_true")
    p.add_argument("--project-id")
    p.add_argument("--project-name")
    p.add_argument("--team")
    p.add_argument("--existing-url")
    p.add_argument("--cli", type=Path)
    p.add_argument("--result", type=Path)
    a = p.parse_args()
    if a.self_test:
        self_test()
    else:
        if not all((a.checkpoint, a.package, a.storage_state, a.result)):
            p.error("checkpoint, package, storage-state and result required")
        idx = verify_package(a.package, a.checkpoint)
        if a.stage:
            if not all((a.project_id, a.project_name, a.team, a.existing_url, a.cli)):
                p.error("explicit existing target identity and CLI required")
            result = stage(a, idx)
        elif a.verify_url:
            result = check_live(a.verify_url, idx, a.storage_state)
        else:
            p.error("stage or verify-url required")
        a.result.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(result["status"])
