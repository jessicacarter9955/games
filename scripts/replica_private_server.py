#!/usr/bin/env python3
"""Run the actual private mirror handler as a dedicated child; no public bind."""
import argparse
import json
import sys
from functools import partial
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--ready", type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0, str(args.repo / "scripts"))
    from serve_local_mirrors import build_index, MirrorHandler, NightThreadingServer
    catalog, roots = build_index(args.downloads, args.repo)
    handler = partial(MirrorHandler, repo=args.repo,
                      catalog_bytes=json.dumps(catalog, ensure_ascii=False).encode("utf-8"),
                      roots=roots)
    with NightThreadingServer(("127.0.0.1", 0), handler) as server:
        tmp = args.ready.with_suffix(".tmp")
        tmp.write_text(json.dumps({"port": server.server_address[1]}), encoding="utf-8")
        tmp.replace(args.ready)
        server.serve_forever(poll_interval=0.25)

if __name__ == "__main__":
    main()
