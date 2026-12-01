#!/usr/bin/env python3
"""Assemble a private multi-audit portal from reviewed, all-green reports.

Local-only assembly. Never deploys, changes access protection, or promotes.
An explicit previous-game roster is mandatory to prevent accidental deletion.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import tempfile
from pathlib import Path, PurePosixPath

from replica_report_builder import build, require_id
from replica_publisher import verify_package
from validate_replica_gate import sha256


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def private_path(root, value):
    if not isinstance(value, str) or not value:
        raise ValueError("Missing private source path")
    rel = Path(value)
    if rel.is_absolute() or ".." in rel.parts or rel.drive:
        raise ValueError("Unsafe source path")
    path = (root / rel).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Missing or external private source")
    return path


def validate_roster(roster):
    if roster.get("schema") != 1 or roster.get("reviewed") is not True:
        raise ValueError("Explicitly reviewed roster required")
    if not re.fullmatch(r"[0-9a-f]{40}", roster.get("revision", "")):
        raise ValueError("Exact portal revision required")
    games = roster.get("games")
    previous = roster.get("previous_games")
    if not isinstance(games, list) or not games or not isinstance(previous, list):
        raise ValueError("Nonempty games and explicit previous roster required")
    ids = [require_id(g["game"]) for g in games]
    previous_ids = [require_id(g) for g in previous]
    if len(ids) != len(set(ids)) or len(previous_ids) != len(set(previous_ids)):
        raise ValueError("Duplicate game ID")
    if not set(previous_ids).issubset(ids):
        raise ValueError("Previously published audit would be removed")
    for row in games:
        if not isinstance(row.get("checkpoint"), str) or not isinstance(row.get("manifest"), str):
            raise ValueError("Each game requires a checkpoint and manifest")
    return games


def index_files(static):
    if not static.is_dir() or static.is_symlink():
        raise ValueError("Invalid static output")
    files = {}
    for p in sorted(static.rglob("*")):
        if p.is_symlink() or not p.resolve().is_relative_to(static.resolve()):
            raise ValueError("External or symbolic package entry")
        if p.is_file():
            files[p.relative_to(static).as_posix()] = sha256(p)
    return files


def render_index(games, revision):
    escape = lambda s: html.escape(str(s), quote=True)
    links = "".join('<li><a href="audits/'+escape(row["game"])+'/index.html">'
                    +escape(row["title"])+'</a><small> '+escape(row["revision"][:12])
                    +'</small></li>' for row in games)
    return ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>2Night | Private Replica Audits</title>'
            '<style>body{max-width:960px;margin:48px auto;padding:24px;background:#131722;'
            'color:#e9edf6;font:16px system-ui}a{color:#9bd0ff}li{padding:18px;'
            'border-bottom:1px solid #455}small{color:#b8c0d3}</style>'
            '<h1>2Night | Private Replica Audits</h1>'
            '<p>Reviewed reports, original-resolution evidence and Defold specifications.</p>'
            '<nav aria-label="Game selection"><ul>'+links+'</ul></nav>'
            '<p>Portal revision: <code>'+escape(revision)+'</code></p></html>')


def assemble(root, roster_path, out):
    root, roster_path, out = root.resolve(), roster_path.resolve(), out.resolve()
    if not root.is_dir() or not roster_path.is_relative_to(root) or out.exists():
        raise ValueError("Private root, private roster and new output required")
    if out == root or root.is_relative_to(out):
        raise ValueError("Output overlaps source root")
    roster = read_json(roster_path)
    games = validate_roster(roster)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        temp = Path(tmp)
        portal = temp / "portal"
        static = portal / ".vercel/output/static"
        (static/"audits").mkdir(parents=True)
        for i, row in enumerate(games):
            cp = private_path(root, row["checkpoint"])
            manifest_path = private_path(root, row["manifest"])
            if out.is_relative_to(cp.parent):
                raise ValueError("Output overlaps game evidence")
            manifest = read_json(manifest_path)
            if manifest.get("game") != row["game"]:
                raise ValueError("Manifest game differs from roster")
            source = temp / ("build-"+str(i))
            build(cp, manifest_path, source)
            idx = verify_package(source, cp)
            destination = static/"audits"/row["game"]
            shutil.copytree(source/".vercel/output/static",destination)
            if index_files(destination) != idx["files"]:
                raise ValueError("Copied audit differs from verified package")
            rows.append({"game": row["game"], "title": manifest["title"],
                         "revision": idx["revision"],
                         "checkpoint": row["checkpoint"],
                         "checkpoint_sha256": sha256(cp),
                         "manifest": row["manifest"],
                         "manifest_sha256": sha256(manifest_path),
                         "files": idx["files"]})
        (static/"index.html").write_text(render_index(rows,roster["revision"]),encoding="utf-8")
        (static/"revision.json").write_text(json.dumps({"revision":roster["revision"],
            "games":[{"game":r["game"],"revision":r["revision"]} for r in rows]},
            sort_keys=True),encoding="utf-8")
        (static.parent/"config.json").write_text('{"version":3}',encoding="utf-8")
        index={"schema":1,"revision":roster["revision"],"roster_sha256":sha256(roster_path),
               "games":rows,"files":index_files(static)}
        (portal/"private-portal-index.json").write_text(json.dumps(index,indent=2),encoding="utf-8")
        portal.replace(out)
    return index


def verify(root, roster_path, package):
    from validate_replica_gate import validate
    root, roster_path, package = root.resolve(), roster_path.resolve(), package.resolve()
    if not roster_path.is_relative_to(root):
        raise ValueError("External roster")
    idx=read_json(package/"private-portal-index.json")
    roster=read_json(roster_path)
    rows=validate_roster(roster)
    if idx["roster_sha256"]!=sha256(roster_path) or idx["revision"]!=roster["revision"]:
        raise ValueError("Roster changed")
    if [r["game"] for r in idx["games"]]!=[r["game"] for r in rows]:
        raise ValueError("Portal roster differs")
    static=package/".vercel/output/static"
    if index_files(static)!=idx["files"]:
        raise ValueError("Portal hash mismatch")
    if read_json(static.parent/"config.json")!={"version":3}:
        raise ValueError("Unexpected deployment configuration")
    if any(p.is_symlink() for p in static.parent.rglob("*")):
        raise ValueError("Symbolic deployment content")
    if {p.name for p in static.parent.iterdir()}!={"static","config.json"}:
        raise ValueError("Unexpected deployment content")
    for row, original in zip(idx["games"],rows):
        if any(row[k]!=original[k] for k in ("game","checkpoint","manifest")):
            raise ValueError("Source mismatch")
        cp=private_path(root,row["checkpoint"])
        manifest=private_path(root,row["manifest"])
        if (sha256(cp)!=row["checkpoint_sha256"] or
                sha256(manifest)!=row["manifest_sha256"] or
                not validate(cp,"preassembly")["ready"]):
            raise ValueError("Source checkpoint or manifest changed")
        if index_files(static/"audits"/row["game"])!=row["files"]:
            raise ValueError("Audit payload changed")
    return idx


def self_test():
    roster={"schema":1,"reviewed":True,"revision":"a"*40,
            "previous_games":["old"],"games":[{"game":"old","checkpoint":"old/cp.json",
            "manifest":"old/manifest.json"},{"game":"new","checkpoint":"new/cp.json",
            "manifest":"new/manifest.json"}]}
    assert len(validate_roster(roster))==2
    assert "audits/old/index.html" in render_index(
        [{"game":"old","title":"<test>","revision":"a"*40}],"a"*40)
    assert "&lt;test&gt;" in render_index(
        [{"game":"old","title":"<test>","revision":"a"*40}],"a"*40)
    roster["games"].pop(0)
    try:
        validate_roster(roster)
    except ValueError:
        pass
    else:
        raise AssertionError("Previous audit removed")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        try:
            private_path(root,"../outside.json")
        except ValueError:
            pass
        else:
            raise AssertionError("External path accepted")
    print("PASS: roster preservation, portal navigation, escaping and path fixtures")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--root",type=Path)
    parser.add_argument("--roster",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    if args.self_test:
        self_test()
    else:
        if not all((args.root,args.roster,args.out)):
            parser.error("root, roster and out required")
        result=(verify if args.verify else assemble)(args.root,args.roster,args.out)
        print("PRIVATE_PORTAL_PACKAGE",len(result["games"]),len(result["files"]))
