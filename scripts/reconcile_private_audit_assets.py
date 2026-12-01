#!/usr/bin/env python3
"""Reconcile local mirror file candidates against already-recorded runtime URLs.

Private staging only. No publication and no automatic promotion to PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PIL import Image


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def metadata(path, label, aliases):
    row = {"path": label, "bytes": path.stat().st_size, "sha256": sha(path),
           "mime": mimetypes.guess_type(path.name)[0] or "unknown",
           "aliases": sorted(aliases)}
    if row["mime"].startswith("image/"):
        try:
            with Image.open(path) as im:
                row["dimensions"] = list(im.size)
                row["frames"] = getattr(im, "n_frames", 1)
        except Exception:
            row["dimensions"] = None
    elif row["mime"].startswith("audio/"):
        try:
            import mutagen
            audio = mutagen.File(path)
            row["duration_s"] = round(audio.info.length, 4) if audio else None
        except Exception:
            row["duration_s"] = None
    return row


def candidates(game, repo, roots):
    game_id = game["id"]
    result = []
    root = roots.get(game_id)
    base = (repo / game["base"]).resolve()
    extracted = (repo / "extracted").resolve()
    sources = []
    if root and root.is_dir():
        sources.append(("local-mirror/" + game_id, root.resolve()))
    if base.is_relative_to(extracted) and base.is_dir():
        sources.append((game["base"].replace("\\", "/"), base))
    for prefix, source in sources:
        for path in sorted(source.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            if not path.resolve().is_relative_to(source):
                continue
            rel = path.relative_to(source).as_posix()
            label = prefix + "/" + rel
            aliases = {"/" + label}
            if prefix.startswith("local-mirror/"):
                aliases.add("/" + game["base"].replace("\\", "/") + "/" + rel)
                aliases.add("/" + game["id"] + "/" + rel)
                if "/" in rel:
                    host, tail = rel.split("/", 1)
                    if "." in host:
                        aliases.add(host.lower() + "/" + tail)
            result.append(metadata(path, label, aliases))
    return result


def request_rows(root):
    for path in sorted(root.rglob("*.json")):
        if path.name.startswith(("asset-", "gate-")):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not isinstance(data, dict):
            continue
        for key in ("requests", "responses"):
            for response in data.get(key, []) if isinstance(data.get(key), list) else []:
                if isinstance(response, list) and len(response) >= 2:
                    urls = [x for x in response if isinstance(x, str) and x.startswith(("http://", "https://"))]
                    codes = [x for x in response if isinstance(x, int) and not isinstance(x, bool) and 100 <= x <= 599]
                    if len(urls) == len(codes) == 1:
                        response = {"url": urls[0], "status": codes[0]}
                if not isinstance(response, dict) or not isinstance(response.get("url"), str):
                    continue
                url = urlsplit(response["url"])
                if url.scheme not in ("http", "https") or not url.hostname:
                    continue
                if url.hostname in ("127.0.0.1", "localhost"):
                    normalized = unquote(url.path)
                    if normalized.startswith("/reskinner/") or normalized == "/2night-reskin-sw.js":
                        continue
                else:
                    normalized = url.hostname.lower() + unquote(url.path)
                yield {"key": normalized, "status": response.get("status"),
                       "trace": path.relative_to(root).as_posix()}


def reconcile(game, repo, roots, staging):
    dest = staging / game["id"]
    if not dest.is_dir():
        raise RuntimeError("Existing private staging directory required")
    records = candidates(game, repo, roots)
    index = {}
    for record in records:
        for alias in record["aliases"]:
            index.setdefault(alias, []).append(record)
    observations = {}
    for item in request_rows(dest):
        key = (item["key"], item["status"])
        observations.setdefault(key, set()).add(item["trace"])
    matched, unresolved, failed = [], [], []
    seen = set()
    for (key, status), traces in sorted(observations.items(), key=lambda x: str(x[0])):
        record = {"url_key": key, "status": status, "traces": sorted(traces)}
        if not isinstance(status, int) or not 200 <= status < 300:
            failed.append(record)
            continue
        options = index.get(key, [])
        hashes = {r["sha256"] for r in options}
        if len(hashes) == 1:
            record["candidate_paths"] = [r["path"] for r in options]
            record["sha256"] = next(iter(hashes))
            seen.update(record["candidate_paths"])
            matched.append(record)
        else:
            record["reason"] = "no exact alias" if not options else "conflicting hashes"
            unresolved.append(record)
    for item in records:
        item["usage"] = "observed_exact_path_candidate" if item["path"] in seen else "not_observed"
    cp = dest / "gate-checkpoint.json"
    checkpoint = json.loads(cp.read_text(encoding="utf-8")) if cp.is_file() else None
    build = "preview-entry:" + str(game.get("entry"))
    report = {"schema": 1, "game": game["id"], "reference_build_id": build,
              "candidate_files": len(records), "candidate_bytes": sum(r["bytes"] for r in records),
              "matched_candidate_files": len(seen), "matched_observations": matched,
              "unresolved_successful_requests": unresolved, "failed_requests": failed,
              "files": records, "status": "PARTIAL",
              "limitations": ["URL/path reconciliation is not response-byte verification",
                              "Embedded assets and late states still require reconciliation",
                              "Audio playback, atlas usage and procedural assets need separate evidence"]}
    target = dest / "asset-reconciliation-v1.json"
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    attached = False
    if checkpoint and checkpoint.get("reference_build_id") == build:
        gate = next((g for g in checkpoint["gates"] if g["id"] == "assets"), None)
        if gate and gate["status"] not in ("PASS", "VERIFIED_NA"):
            gate["evidence"] = [x for x in gate.get("evidence", []) if x.get("file") != target.name]
            gate["evidence"].append({"file": target.name, "sha256": sha(target)})
            gate["status"] = "PARTIAL"
            gate["missing"] = sorted(set(gate.get("missing", []) + report["limitations"]))
            temp = cp.with_suffix(".tmp")
            temp.write_text(json.dumps(checkpoint, indent=2, ensure_ascii=False), encoding="utf-8")
            temp.replace(cp)
            attached = True
    return {"game": game["id"], "files": len(records), "matched_files": len(seen),
            "matched_requests": len(matched), "unresolved_requests": len(unresolved),
            "failed_requests": len(failed), "attached_to_gate": attached,
            "manifest_sha256": sha(target), "status": "PARTIAL"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--downloads", type=Path, required=True)
    parser.add_argument("--staging", type=Path, required=True)
    parser.add_argument("--games", nargs="+", required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    staging = args.staging.resolve()
    if staging.is_relative_to(repo) or not staging.is_dir():
        raise RuntimeError("Use existing private staging outside the repository")
    import sys
    sys.path.insert(0, str(repo / "scripts"))
    from serve_local_mirrors import build_index
    catalog, roots = build_index(args.downloads, repo)
    for game_id in args.games:
        if not re.fullmatch(r"[a-z0-9]+", game_id):
            raise ValueError("Invalid game ID")
        game = next(g for g in catalog["games"] if g["id"] == game_id)
        print(json.dumps(reconcile(game, repo, roots, staging)), flush=True)


if __name__ == "__main__":
    main()
