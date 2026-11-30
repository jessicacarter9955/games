#!/usr/bin/env python3
"""Multi-audit private publisher. Preflight/verify only unless explicitly staged."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import posixpath
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote, urlsplit
from replica_portal import assemble, verify, read_json, private_path, validate_roster
from replica_publisher import origin, verify_project, api, check_anonymous
from validate_replica_gate import validate

def preflight(root, roster):
    if not roster.is_file():
        return {"status":"BLOCKED_NO_REVIEWED_ROSTER"}
    rows=validate_roster(read_json(roster))
    pending=[]
    for row in rows:
        cp=private_path(root,row["checkpoint"])
        private_path(root,row["manifest"])
        if not validate(cp,"preassembly")["ready"]:pending.append(row["game"])
    return {"status":"BLOCKED_GATES" if pending else "READY_FOR_ASSEMBLY",
            "games":len(rows),"pending":pending}

def relative_link(page_path, href):
    u=urlsplit(href)
    if u.scheme or u.netloc or u.query or u.path.startswith("/"):
        raise ValueError("Unexpected report link")
    if not u.path:return page_path,u.fragment
    target=posixpath.normpath(posixpath.join(posixpath.dirname(page_path),u.path))
    if target.startswith("../") or target=="..":raise ValueError("Link escapes portal")
    return target,u.fragment

def verify_live(url, idx, storage):
    from playwright.sync_api import sync_playwright
    url=origin(url)
    if not storage.is_file():raise ValueError("Authorized local storage state required")
    for path in idx["files"]:check_anonymous(url,path)
    pages=["index.html"]+["audits/"+g["game"]+"/index.html" for g in idx["games"]]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        ctx=browser.new_context(storage_state=str(storage))
        try:
            for path,digest in idx["files"].items():
                response=ctx.request.get(url+"/"+quote(path,safe="/"),max_redirects=0,timeout=30000)
                if response.status!=200 or hashlib.sha256(response.body()).hexdigest()!=digest:
                    raise ValueError("Live bytes differ")
            page=ctx.new_page()
            for path in pages:
                response=page.goto(url+"/"+path,wait_until="domcontentloaded",timeout=30000)
                if not response or response.status!=200 or urlsplit(page.url).hostname!=urlsplit(url).hostname:
                    raise ValueError("Protected page not reached")
                if path!="index.html":
                    if not page.locator("img").count():raise ValueError("Missing screenshots")
                    page.locator("img").evaluate_all("(xs)=>Promise.all(xs.map(x=>x.decode()))")
                for href in page.locator("a").evaluate_all("(xs)=>xs.map(x=>x.getAttribute('href'))"):
                    target,fragment=relative_link(path,href)
                    if target not in idx["files"]:raise ValueError("Broken report link")
                    if fragment and (target!=path or page.locator("[id="+json.dumps(fragment)+"]").count()!=1):
                        raise ValueError("Broken anchor")
        finally:ctx.close();browser.close()
    return {"status":"STAGED_VERIFIED_NOT_PROMOTED","url":url,"revision":idx["revision"],
            "games":len(idx["games"]),"files":len(idx["files"]),"anonymous_denied":True}

def stage(args,idx):
    if args.project_name!="2night-private-audits":raise ValueError("Unexpected project")
    verify_project(args.project_id,args.team,args.project_name)
    check_anonymous(args.existing_url,"index.html")
    # Never assign production domain. Existing protected portal stays intact.
    link={"orgId":args.team,"projectId":args.project_id}
    p=args.package/".vercel/project.json"
    if p.exists() and read_json(p)!=link:raise ValueError("Project link differs")
    p.write_text(json.dumps(link),encoding="utf-8")
    proc=subprocess.run([str(args.cli.resolve()),"deploy","--prebuilt","--prod","--skip-domain","--yes"],
                        cwd=args.package,capture_output=True,text=True,timeout=300)
    if proc.returncode:raise RuntimeError("Staging failed")
    url=origin(proc.stdout.strip().splitlines()[-1])
    info=api("/v13/deployments/"+quote(urlsplit(url).hostname,safe=""),args.team)
    if info.get("projectId")!=args.project_id or info.get("readyState")!="READY":
        raise ValueError("Deployment identity not verified")
    verify_project(args.project_id,args.team,args.project_name)
    return verify_live(url,idx,args.storage_state)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--root",type=Path);p.add_argument("--roster",type=Path)
    p.add_argument("--package",type=Path);p.add_argument("--storage-state",type=Path)
    p.add_argument("--verify-url");p.add_argument("--stage",action="store_true")
    p.add_argument("--project-id");p.add_argument("--project-name");p.add_argument("--team")
    p.add_argument("--existing-url");p.add_argument("--cli",type=Path)
    a=p.parse_args()
    if a.self_test:
        assert relative_link("audits/g/index.html","evidence/a.png")==("audits/g/evidence/a.png","")
        assert relative_link("audits/g/index.html","#settings")==("audits/g/index.html","settings")
        with tempfile.TemporaryDirectory() as d:
            assert preflight(Path(d),Path(d)/"missing.json")["status"]=="BLOCKED_NO_REVIEWED_ROSTER"
        print("PASS: portal link and missing-roster fixtures")
        return
    if not a.root or not a.roster:p.error("root and roster required")
    a.root=a.root.resolve();a.roster=a.roster.resolve()
    if not a.roster.is_relative_to(a.root):raise ValueError("Private roster required")
    result=preflight(a.root,a.roster)
    if result["status"]=="READY_FOR_ASSEMBLY" and a.package:
        if not a.package.exists():assemble(a.root,a.roster,a.package)
        idx=verify(a.root,a.roster,a.package)
        result={"status":"PACKAGE_READY_NOT_DEPLOYED","games":len(idx["games"])}
        if a.stage or a.verify_url:
            if not a.storage_state:p.error("Authorized browser state required")
            if a.stage:
                if not all((a.project_id,a.project_name,a.team,a.existing_url,a.cli)):
                    p.error("Exact existing project and CLI required")
                result=stage(a,idx)
            else:result=verify_live(a.verify_url,idx,a.storage_state)
    print("PUBLISHER",json.dumps(result),flush=True)

if __name__=="__main__":main()
