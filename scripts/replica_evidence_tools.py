#!/usr/bin/env python3
"""Deterministic private evidence utilities. Candidates are never gate PASS."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import tempfile
import time
from pathlib import Path

from validate_replica_gate import sha256

ID = re.compile(r"[a-zA-Z0-9_-]{1,80}\Z")
KEYS = {"ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space", "Enter", "Escape"}


def fraction(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError("Invalid coordinate")
    if not 0 <= v <= 1:
        raise ValueError("Coordinates must be canvas-relative fractions")
    return v


def point(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("Expected [x,y]")
    return tuple(fraction(v) for v in value)


def validate_recipe(recipe, game, entry):
    if recipe.get("schema") != 1 or recipe.get("game") != game:
        raise ValueError("Recipe identity mismatch")
    if recipe.get("entry") != entry or not isinstance(entry, str) or not entry.startswith(
            ("/local-mirror/", "/extracted/")):
        raise ValueError("Recipe entry mismatch")
    if recipe.get("reviewed") is not True:
        raise ValueError("Explicitly reviewed private recipe required")
    steps = recipe.get("steps")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 40:
        raise ValueError("Expected 1..40 steps")
    seen = set()
    total_frames = 0
    for step in steps:
        name = step.get("id", "")
        if not isinstance(name, str) or not ID.fullmatch(name) or name in seen:
            raise ValueError("Invalid or duplicate step ID")
        seen.add(name)
        if not isinstance(step.get("expected"), str) or not step["expected"].strip():
            raise ValueError("Every step requires semantic expected outcome")
        action = step.get("action")
        if action in ("click", "drag"):
            point(step.get("at"))
        if action == "drag":
            point(step.get("to"))
        if action == "key" and step.get("key") not in KEYS:
            raise ValueError("Unsupported key")
        if action not in ("capture", "click", "drag", "key"):
            raise ValueError("Unsupported action")
        sequence = step.get("sequence", {"frames": 1, "interval_ms": 100})
        if (not isinstance(sequence, dict) or type(sequence.get("frames")) is not int
                or not 1 <= sequence["frames"] <= 12
                or type(sequence.get("interval_ms")) is not int
                or not 50 <= sequence["interval_ms"] <= 1000):
            raise ValueError("Invalid timed capture sequence")
        total_frames += sequence["frames"]
        if total_frames > 60:
            raise ValueError("Capture sequence budget exceeded")
        wait = step.get("settle_ms", 500)
        if type(wait) is not int or not 0 <= wait <= 5000:
            raise ValueError("Invalid wait")
        if "expected_text" in step and (
                not isinstance(step["expected_text"], str)
                or not 1 <= len(step["expected_text"]) <= 200):
            raise ValueError("Invalid DOM text expectation")
    return steps


def replay(page, frame, canvas, recipe, game, entry, capture):
    """Run only reviewed, local in-game input. Visual observations stay pending."""
    from urllib.parse import urlsplit, unquote
    steps = validate_recipe(recipe, game, entry)
    result = []
    for step in steps:
        u = urlsplit(frame.url)
        if (u.hostname != "127.0.0.1" or
                unquote(u.path) != unquote(urlsplit(entry).path)):
            raise RuntimeError("Game frame changed")
        box = canvas.bounding_box(timeout=2000)
        if not box or box["width"] < 100 or box["height"] < 100:
            raise RuntimeError("Game canvas missing")
        def xy(value):
            x, y = point(value)
            return box["x"] + box["width"] * x, box["y"] + box["height"] * y
        action = step["action"]
        before = time.time()
        if action == "click":
            page.mouse.click(*xy(step["at"]))
        elif action == "drag":
            page.mouse.move(*xy(step["at"]))
            page.mouse.down()
            try:
                page.mouse.move(*xy(step["to"]), steps=12)
            finally:
                page.mouse.up()
        elif action == "key":
            canvas.focus(timeout=2000)
            page.keyboard.press(step["key"])
        page.wait_for_timeout(step.get("settle_ms", 500))
        observed = None
        if "expected_text" in step:
            observed = frame.get_by_text(step["expected_text"], exact=True).count() == 1
        sequence = step.get("sequence", {"frames": 1, "interval_ms": 100})
        for i in range(sequence["frames"]):
            if i:
                page.wait_for_timeout(sequence["interval_ms"])
            capture("replay-" + step["id"] + "-" + str(i + 1))
        result.append({"step": step, "epoch": before, "dom_match": observed,
                       "visual_review_required": True})
        if observed is False:
            break
    return result


def analyze_trace(trace_file):
    from PIL import Image, ImageStat
    trace = json.loads(trace_file.read_text(encoding="utf-8"))
    root = trace_file.parent.resolve()
    images, issues = [], []
    for item in trace.get("captures", []):
        name = item.get("file")
        if not isinstance(name, str) or Path(name).name != name:
            issues.append("Unsafe screenshot path")
            continue
        p = (root / name).resolve()
        try:
            if not p.is_relative_to(root) or p.suffix.lower() != ".png":
                raise ValueError("Not a local PNG")
            digest = sha256(p)
            if digest != item.get("sha256"):
                raise ValueError("Hash mismatch")
            with Image.open(p) as im:
                if im.format != "PNG":
                    raise ValueError("Not PNG")
                size = list(im.size)
                gray = im.convert("L")
                variance = ImageStat.Stat(gray).var[0]
                pixels = list(gray.resize((9, 8)).getdata())
                bits = sum((pixels[y*9+x] > pixels[y*9+x+1]) << (y*8+x)
                           for y in range(8) for x in range(8))
            expected = item.get("dimensions", item.get("png_size"))
            if expected != size:
                raise ValueError("Dimension mismatch")
            c = item.get("canvas", {})
            backing = [c.get("w", c.get("width")), c.get("h", c.get("height"))]
            same = [r["file"] for r in images if r["sha256"] == digest]
            near = [r["file"] for r in images
                    if bin(bits ^ int(r["dhash"], 16)).count("1") <= 4]
            images.append({"file": name, "sha256": digest, "dimensions": size,
                           "backing": backing, "dhash": f"{bits:016x}",
                           "exact_duplicates": same, "near_candidates": near,
                           "low_variance_candidate": variance < 10,
                           "visual_review_required": True})
        except (OSError, ValueError, TypeError) as e:
            issues.append(f"{name}: {e}")
    return {"schema": 1, "status": "CANDIDATES_ONLY", "images": images,
            "issues": issues, "dom_candidates": trace.get("elements", []),
            "replay": trace.get("replay", []),
            "runtime_observations": trace.get("runtime_observations", []),
            "audio_events": trace.get("audio_events", []),
            "limitations": ["Image similarity is not state equivalence",
                            "DOM inventory does not include canvas-only elements",
                            "Visual semantics, native quality and completeness require review"]}


def atlas_candidates(game_root):
    """Parse common JSON frame dictionaries/lists, preserve unresolved formats."""
    root = game_root.resolve()
    rows, unresolved = [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):
            continue
        if p.suffix.lower() in (".atlas", ".plist", ".xml"):
            unresolved.append(p.relative_to(root).as_posix())
        if p.suffix.lower() != ".json" or p.stat().st_size > 20_000_000:
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError):
            continue
        if not isinstance(data, dict):
            continue
        frames = data.get("frames")
        if isinstance(frames, dict):
            items = frames.items()
        elif isinstance(frames, list):
            items = ((str(x.get("filename", i)), x) for i, x in enumerate(frames)
                     if isinstance(x, dict))
        else:
            continue
        for key, value in items:
            if not isinstance(value, dict):
                continue
            rect = value.get("frame")
            if not isinstance(rect, dict) or not all(
                    type(rect.get(k)) in (int, float) and math.isfinite(rect[k])
                    for k in ("x", "y", "w", "h")):
                unresolved.append(p.relative_to(root).as_posix() + "#" + str(key))
                continue
            if min(rect["x"], rect["y"]) < 0 or min(rect["w"], rect["h"]) <= 0:
                unresolved.append(p.relative_to(root).as_posix() + "#" + str(key))
                continue
            rows.append({"atlas": p.relative_to(root).as_posix(), "frame_id": key,
                         "rect": {k: rect[k] for k in ("x", "y", "w", "h")},
                         "rotated": value.get("rotated"), "pivot": value.get("pivot"),
                         "source_size": value.get("sourceSize"),
                         "sprite_source_size": value.get("spriteSourceSize")})
    return {"status": "CANDIDATES_ONLY", "frames": rows, "unresolved_formats": unresolved,
            "missing": ["Texture bounds, runtime usage, pivots and animation association review"]}


def self_test():
    recipe = {"schema": 1, "game": "fixture", "entry": "/extracted/fixture/index.html",
              "reviewed": True, "steps": [{"id": "a", "action": "drag",
                "at": [0.1, 0.2], "to": [0.5, 0.6], "expected": "score changes"}]}
    assert len(validate_recipe(recipe, "fixture", recipe["entry"])) == 1
    for bad in ([1.1, 0], [float("nan"), 0], [True, 0]):
        recipe["steps"][0]["at"] = bad
        try:
            validate_recipe(recipe, "fixture", recipe["entry"])
        except ValueError:
            pass
        else:
            raise AssertionError("Unsafe coordinate accepted")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/"atlas.json").write_text(json.dumps({"frames": {"a": {
            "frame": {"x": 0, "y": 1, "w": 2, "h": 3}}}}), encoding="utf-8")
        assert len(atlas_candidates(p)["frames"]) == 1
    print("PASS: reviewed replay validation and atlas fixtures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
