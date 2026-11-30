#!/usr/bin/env python3
"""Build a private report only from all-green, explicitly approved evidence."""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import tempfile
from pathlib import Path
from validate_replica_gate import validate, sha256, PREASSEMBLY

SAFE_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
CATEGORIES = {"original_png": ".png", "annotated_png": ".png",
              "inventory_json": ".json", "inventory_csv": ".csv",
              "defold_md": ".md", "state_graph_json": ".json"}


def require_id(s):
    if not isinstance(s, str) or not SAFE_ID.fullmatch(s):
        raise ValueError("Invalid report identifier")
    return s


def verify_source(root, row):
    path = Path(row["file"])
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Unsafe source path")
    src = (root / path).resolve()
    if not src.is_relative_to(root) or not src.is_file():
        raise ValueError("Missing or external source")
    if row.get("approved_for_private_publication") is not True:
        raise ValueError("Evidence not approved for private publication")
    if row["kind"] not in CATEGORIES or src.suffix.lower() != CATEGORIES[row["kind"]]:
        raise ValueError("Disallowed evidence type")
    if sha256(src) != row["sha256"]:
        raise ValueError("Evidence hash mismatch")
    if src.suffix.lower() == ".png":
        from PIL import Image
        with Image.open(src) as im:
            if im.format != "PNG" or list(im.size) != row.get("dimensions"):
                raise ValueError("PNG dimensions or format mismatch")
            im.verify()
    return src


def validate_manifest(cp, manifest):
    result = validate(cp, "preassembly")
    if not result["ready"]:
        raise ValueError("Preassembly gate not green: " + "; ".join(result["errors"]))
    doc = json.loads(cp.read_text(encoding="utf-8"))
    if manifest.get("schema") != 1 or manifest.get("reference_build_id") != doc["reference_build_id"]:
        raise ValueError("Manifest build mismatch")
    if manifest.get("publication_reviewed") is not True:
        raise ValueError("Explicit report-only publication approval required")
    if not re.fullmatch(r"[0-9a-f]{40}", manifest.get("revision", "")):
        raise ValueError("Missing exact audit revision")
    if not isinstance(manifest.get("title"), str) or not manifest["title"].strip():
        raise ValueError("Missing title")
    require_id(manifest.get("game"))
    root = cp.parent.resolve()
    files = {}
    evidence = {(e["file"], e["sha256"]) for gate in doc["gates"]
                if gate["id"] in PREASSEMBLY for e in gate.get("evidence", [])}
    for row in manifest["files"]:
        key = require_id(row["id"])
        if key in files:
            raise ValueError("Duplicate file ID")
        if (row["file"], row["sha256"]) not in evidence:
            raise ValueError("Approved file not in certified checkpoint")
        src = verify_source(root, row)
        files[key] = (row, src)
    required_kinds = {"inventory_json", "inventory_csv", "defold_md", "state_graph_json"}
    if not required_kinds.issubset({r["kind"] for r, _ in files.values()}):
        raise ValueError("Missing required structured deliverable")
    states = manifest["states"]
    ids = set()
    for state in states:
        ident = require_id(state["id"])
        if ident in ids:
            raise ValueError("Duplicate state")
        ids.add(ident)
        if state.get("reviewed") is not True or not state.get("navigation") or not state.get("label"):
            raise ValueError("Unreviewed or undocumented state")
        a, z = (files[state[x]][0] for x in ("original", "annotated"))
        if a["kind"] != "original_png" or z["kind"] != "annotated_png":
            raise ValueError("State must have original and annotated PNGs")
        if a["sha256"] == z["sha256"] or a["dimensions"] != z["dimensions"]:
            raise ValueError("Annotation must be separate at same native size")
    if not ids:
        raise ValueError("No reviewed states")
    graph_files = [src for row, src in files.values() if row["kind"] == "state_graph_json"]
    if len(graph_files) != 1:
        raise ValueError("Expected one state graph")
    graph = json.loads(graph_files[0].read_text(encoding="utf-8"))
    if graph.get("reference_build_id") != doc["reference_build_id"]:
        raise ValueError("Graph build mismatch")
    nodes = graph.get("nodes", [])
    node_ids = [node["id"] for node in nodes]
    if set(node_ids) != ids or len(node_ids) != len(ids):
        raise ValueError("State graph/report coverage differs")
    if any(x["from"] not in ids or x["to"] not in ids or not x.get("input")
           for x in graph.get("transitions", [])):
        raise ValueError("Invalid state graph transition")
    return files


def build(cp, manifest_path, out):
    cp, manifest_path, out = cp.resolve(), manifest_path.resolve(), out.resolve()
    if out.exists() or out.is_relative_to(cp.parent.resolve()):
        raise ValueError("Output must be new and separate from evidence directory")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = validate_manifest(cp, manifest)
    esc = lambda v: html.escape(str(v), quote=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        package = Path(tmp) / "package"
        static = package / ".vercel" / "output" / "static"
        static.mkdir(parents=True)
        (static / "evidence").mkdir()
        links = {}
        for key, (row, src) in files.items():
            target = "evidence/" + key + CATEGORIES[row["kind"]]
            shutil.copyfile(src, static / target)
            if sha256(static / target) != row["sha256"]:
                raise ValueError("Packaged hash mismatch")
            links[key] = target
        title = esc(manifest["title"])
        sections = []
        for state in manifest["states"]:
            a = links[state["original"]]
            z = links[state["annotated"]]
            sections.append(f'<section id="{esc(state["id"])}"><h2>{esc(state["label"])}</h2>'
                            f'<p>{esc(state["navigation"])}</p>'
                            f'<figure><a href="{a}"><img src="{a}" alt="Original native capture"></a>'
                            '<figcaption>Original native PNG</figcaption></figure>'
                            f'<figure><a href="{z}"><img src="{z}" alt="Annotated capture"></a>'
                            '<figcaption>Annotated PNG</figcaption></figure></section>')
        nav = " ".join(f'<a href="#{esc(s["id"])}">{esc(s["label"])}</a>'
                       for s in manifest["states"])
        downloads = "".join(f'<li><a href="{links[k]}">{esc(row.get("label", k))}</a></li>'
                            for k, (row, _) in files.items() if not row["kind"].endswith("_png"))
        page = ('<!doctype html><html lang="en"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{title} — Replica Audit</title>'
                '<style>body{font:16px system-ui;background:#131722;color:#e9edf6;margin:0 auto;'
                'max-width:1500px;padding:24px}a{color:#9bd0ff}nav{display:flex;gap:12px;'
                'flex-wrap:wrap}section{margin:40px 0;border-top:1px solid #455;padding-top:16px}'
                'figure{margin:16px 0}img{max-width:100%;height:auto;display:block;margin:auto}'
                'figcaption{text-align:center;color:#b8c0d3}code{overflow-wrap:anywhere}</style>'
                f'<h1>{title} — Replica Audit</h1><p>Reference: <code>{esc(manifest["reference_build_id"])}</code>'
                f'</p><p>Revision: <code>{esc(manifest["revision"])}</code></p>'
                f'<nav>{nav}</nav>{"".join(sections)}<h2>Inventories and Defold specification</h2>'
                f'<ul>{downloads}</ul></html>')
        (static / "index.html").write_text(page, encoding="utf-8")
        (static / "revision.json").write_text(json.dumps({"revision": manifest["revision"],
            "game": manifest["game"], "reference_build_id": manifest["reference_build_id"]}),
            encoding="utf-8")
        (static.parent / "config.json").write_text(json.dumps({"version": 3}), encoding="utf-8")
        index = {"schema": 1, "game": manifest["game"], "revision": manifest["revision"],
                 "checkpoint_sha256": sha256(cp), "manifest_sha256": sha256(manifest_path),
                 "files": {p.relative_to(static).as_posix(): sha256(p)
                           for p in sorted(static.rglob("*")) if p.is_file()}}
        (package / "private-package-index.json").write_text(json.dumps(index, indent=2),
                                                            encoding="utf-8")
        package.replace(out)
    return index


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cp = root / "gate.json"
        cp.write_text(json.dumps({"schema_version": 2, "reference_build_id": "test",
                                  "gates": []}), encoding="utf-8")
        try:
            validate_manifest(cp, {})
        except ValueError as e:
            assert "Preassembly gate not green" in str(e)
        else:
            raise AssertionError("Incomplete checkpoint accepted")
        try:
            require_id("../escape")
        except ValueError:
            pass
        else:
            raise AssertionError("Path traversal accepted")
    print("PASS: fail-closed report assembly fixtures")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--checkpoint", type=Path)
    p.add_argument("--manifest", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.self_test:
        self_test()
    else:
        if not all((a.checkpoint, a.manifest, a.out)):
            p.error("checkpoint, manifest and out required")
        index = build(a.checkpoint, a.manifest, a.out)
        print("PRIVATE_PACKAGE_READY", index["game"], len(index["files"]))
