"""Restore missing files from the user's Flappy Dunk capture, without overwrite."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import zipfile

PREFIX = "flappy-dunk.game-files.crazygames.com/flappy-dunk/2/"


def restore(archive: Path, root: Path) -> list[dict]:
    root = root.resolve()
    result = []
    with zipfile.ZipFile(archive) as source:
        for member in source.infolist():
            name = member.filename
            if member.is_dir() or not name.startswith(PREFIX):
                continue
            parts = PurePosixPath(name).parts
            if ".." in parts or "\\" in name:
                raise ValueError(f"Unsafe archive member: {name}")
            target = root.joinpath(*parts).resolve()
            target.relative_to(root)
            if target.exists():
                continue
            data = source.read(member)
            if not data or (data.lstrip().lower().startswith(
                    (b"<!doctype html", b"<html"))
                    and not name.endswith(".html")):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as output:
                output.write(data)
            result.append({"path": name, "bytes": len(data),
                           "sha256": hashlib.sha256(data).hexdigest()})
    return result


if __name__ == "__main__":
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("mirror_root", type=Path)
    args = parser.parse_args()
    print(json.dumps(restore(args.archive, args.mirror_root), indent=2))
