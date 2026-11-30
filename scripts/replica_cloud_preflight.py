#!/usr/bin/env python3
"""Cloud-safe replica worker: public build diagnostics, never an audit PASS.

No private captures, asset contents, URLs, browser logs, credentials or
checkpoints are uploaded. Missing build files route to private Windows staging.
"""
from __future__ import annotations

import argparse
import functools
import json
import mimetypes
import os
import subprocess
import threading
import time
from collections import Counter
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "reskinner" / "catalog.json"
ALIASES = {
    "idlecrusherclicker": (
        "extracted/idle/crusher-clicker/"
        "crusher-clicker.game-files.crazygames.com/crusher-clicker/13/index.html"
    ),
}


def resolve(game_id: str) -> tuple[str, Path | None]:
    games = json.loads(CATALOG.read_text(encoding="utf-8"))["games"]
    row = next((g for g in games if g["id"] == game_id), None)
    if row is None and game_id not in ALIASES:
        raise ValueError("Unknown catalog ID")
    entry = row.get("entry") if row else ALIASES[game_id]
    if not entry:
        return "WINDOWS_REQUIRED", None
    path = (ROOT / unquote(urlsplit(entry).path).lstrip("/")).resolve()
    if not path.is_relative_to(ROOT / "extracted") or not path.is_file():
        return "WINDOWS_REQUIRED", None
    return "CLOUD_CANDIDATE", path


def inventory(entry: Path) -> dict:
    files = [p for p in entry.parent.rglob("*")
             if p.is_file() and not p.is_symlink()
             and p.resolve().is_relative_to(entry.parent)]
    kinds = Counter(mimetypes.guess_type(p.name)[0] or "unknown" for p in files)
    return {"candidate_files": len(files), "candidate_bytes": sum(p.stat().st_size for p in files),
            "mime_counts": dict(sorted(kinds.items()))}


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def translate_path(self, path):
        candidate = Path(super().translate_path(path)).resolve()
        root = Path(self.directory).resolve()
        if not candidate.is_relative_to(root):
            return str(root / ".blocked-nonexistent")
        return str(candidate)


def runtime(entry: Path) -> dict:
    from playwright.sync_api import sync_playwright
    counts = Counter()
    handler = functools.partial(QuietHandler, directory=str(entry.parent))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        result = {}
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(viewport={"width": 1920, "height": 1080},
                                              device_scale_factor=1, service_workers="block")
                def route_request(route):
                    url = route.request.url
                    if url.startswith(base + "/") or url.startswith(("data:", "blob:")):
                        route.continue_()
                    else:
                        counts["external_blocked"] += 1
                        route.abort()
                context.route("**/*", route_request)
                if hasattr(context, "route_web_socket"):
                    context.route_web_socket("**/*", lambda ws: ws.close())
                page = context.new_page()
                page.on("pageerror", lambda _: counts.update(["page_errors"]))
                page.on("response", lambda r: counts.update(
                    ["http_errors" if r.status >= 400 else "responses"]))
                page.on("requestfailed", lambda _: counts.update(["request_failed"]))
                started = time.monotonic()
                try:
                    response = page.goto(base + "/" + entry.name, wait_until="commit", timeout=20000)
                    page.wait_for_timeout(5000)
                    result["http_status"] = response.status if response else None
                    try:
                        page.locator("canvas").first.wait_for(state="visible", timeout=12000)
                    except Exception:
                        pass
                    result["canvases"] = page.locator("canvas").evaluate_all(
                        "(els) => els.map(e => ({width:e.width,height:e.height,"
                        "css_width:Math.round(e.getBoundingClientRect().width),"
                        "css_height:Math.round(e.getBoundingClientRect().height)}))"
                    )[:16]
                    result["runtime_status"] = "DIAGNOSTIC_ONLY"
                except Exception as exc:
                    result["runtime_status"] = "BLOCKED"
                    result["exception_type"] = type(exc).__name__
                result["elapsed_s"] = round(time.monotonic() - started, 2)
                context.close()
                browser.close()
        finally:
            server.shutdown()
            thread.join(timeout=5)
    result["counts"] = dict(counts)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game", required=True)
    parser.add_argument("--phase", choices=("inventory", "runtime"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    started = time.time()
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    routing, entry = resolve(args.game)
    data = {"schema": 1, "game": args.game, "phase": args.phase,
            "revision": revision, "routing": routing, "audit_ready": False,
            "runner": "github-hosted-public", "started_epoch": started}
    if entry is None:
        data["status"] = "BLOCKED_MISSING_BUILD"
    elif args.phase == "inventory":
        data.update(inventory(entry))
        data["status"] = "CANDIDATES_ONLY"
    else:
        try:
            data.update(runtime(entry))
            data["status"] = data["runtime_status"]
        except Exception as exc:
            data["status"] = "BLOCKED"
            data["exception_type"] = type(exc).__name__
    data["ended_epoch"] = time.time()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    main()
