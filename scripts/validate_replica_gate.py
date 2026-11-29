#!/usr/bin/env python3
"""Fail-closed evidence gate for the Replica Audit; never creates a report."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path

PREASSEMBLY = (
    "original_gameplay", "local_gameplay", "screenshots", "assets", "elements",
    "atlas", "animations_fx", "audio", "states_variants", "defold_spec",
    "publication_ready",
)
DELIVERY = PREASSEMBLY + ("github_pages",)
GREEN = {"PASS", "VERIFIED_NA"}
VALID = GREEN | {"PARTIAL", "FAIL", "BLOCKED", "UNKNOWN"}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()


def validate(checkpoint: Path, phase: str) -> dict:
    doc = json.loads(checkpoint.read_text(encoding="utf-8"))
    root = checkpoint.parent.resolve()
    build = doc.get("reference_build_id")
    required = DELIVERY if phase == "delivery" else PREASSEMBLY
    errors, statuses, seen = [], {}, set()
    if not isinstance(build, str) or not build.strip():
        errors.append("Missing reference_build_id")
    if doc.get("schema_version") != 2:
        errors.append("Expected schema_version=2")
    gates = doc.get("gates")
    if not isinstance(gates, list):
        return {"ready": False, "phase": phase, "errors": errors + ["Missing gates list"], "statuses": {}}
    for gate in gates:
        if not isinstance(gate, dict):
            errors.append("Non-object gate")
            continue
        name = gate.get("id")
        if not isinstance(name, str) or not name:
            errors.append("Invalid gate ID")
            continue
        if name in seen:
            errors.append(f"{name}: duplicate gate")
            continue
        seen.add(name)
        status = gate.get("status")
        statuses[name] = status
        if status not in VALID:
            errors.append(f"{name}: invalid status")
        if gate.get("reference_build_id") != build:
            errors.append(f"{name}: mismatched reference build")
        if name in required and status not in GREEN:
            errors.append(f"{name}: {status}")
        if status in GREEN:
            if gate.get("missing") != []:
                errors.append(f"{name}: unresolved or undeclared checks")
            if not gate.get("evidence"):
                errors.append(f"{name}: green without evidence")
            if status == "VERIFIED_NA" and not str(gate.get("na_reason", "")).strip():
                errors.append(f"{name}: missing N/A justification")
            if name not in {"atlas", "animations_fx", "audio"} and status != "PASS":
                errors.append(f"{name}: cannot be waived as N/A")
        evidence = gate.get("evidence", [])
        if not isinstance(evidence, list):
            errors.append(f"{name}: invalid evidence list")
            continue
        for item in evidence:
            if not isinstance(item, dict) or not isinstance(item.get("file"), str):
                errors.append(f"{name}: invalid evidence entry")
                continue
            rel = Path(item["file"])
            if rel.is_absolute() or ".." in rel.parts:
                errors.append(f"{name}: unsafe evidence path {rel}")
                continue
            path = (root / rel).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                errors.append(f"{name}: missing or external evidence {rel}")
                continue
            if sha256(path) != item.get("sha256"):
                errors.append(f"{name}: evidence hash mismatch {rel}")
        if name == "github_pages" and phase == "delivery" and status == "PASS":
            live = gate.get("live_verification", {})
            if not isinstance(live, dict) or not str(live.get("url", "")).startswith("https://"):
                errors.append("github_pages: missing live HTTPS verification")
            elif not (
                live.get("http_status") == 200
                and live.get("links_ok") is True
                and live.get("screenshots_ok") is True
                and live.get("downloads_ok") is True
                and re.fullmatch(r"[0-9a-f]{40}", str(live.get("revision", "")))
            ):
                errors.append("github_pages: incomplete live checks")
    for name in required:
        if name not in seen:
            errors.append(f"{name}: required gate absent")
    return {"ready": not errors, "phase": phase, "reference_build_id": build,
            "statuses": statuses, "errors": errors}


def self_test() -> None:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        evidence = root / "test-evidence.txt"
        evidence.write_text("synthetic validator fixture only", encoding="utf-8")
        doc = {"schema_version": 2, "reference_build_id": "fixture",
               "gates": [{"id": name, "reference_build_id": "fixture", "status": "PASS",
                          "missing": [], "evidence": [{"file": evidence.name, "sha256": sha256(evidence)}]}
                         for name in PREASSEMBLY]}
        cp = root / "gate-checkpoint.json"
        def run(phase="preassembly"):
            cp.write_text(json.dumps(doc), encoding="utf-8")
            return validate(cp, phase)["ready"]
        assert run()
        assert not run("delivery")
        doc["gates"][0]["status"] = "PARTIAL"
        assert not run()
        doc["gates"][0]["status"] = "PASS"
        doc["gates"][5]["status"] = "VERIFIED_NA"
        assert not run()
        doc["gates"][5]["na_reason"] = "fixture"
        assert run()
        doc["gates"][5]["status"] = "PASS"
        doc["gates"][1]["status"] = "VERIFIED_NA"
        doc["gates"][1]["na_reason"] = "fixture"
        assert not run()
        doc["gates"][1]["status"] = "PASS"
        doc["gates"][2]["reference_build_id"] = "wrong"
        assert not run()
        doc["gates"][2]["reference_build_id"] = "fixture"
        doc["gates"].append(doc["gates"][0])
        assert not run()
        doc["gates"].pop()
        doc["gates"][3]["evidence"][0]["file"] = "../outside"
        assert not run()
        doc["gates"][3]["evidence"][0]["file"] = evidence.name
        evidence.write_text("tampered", encoding="utf-8")
        assert not run()
    print("PASS: positive fixture and 8 fail-closed checks")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", nargs="?", type=Path)
    parser.add_argument("--phase", choices=("preassembly", "delivery"), default="preassembly")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.checkpoint is None:
        parser.error("checkpoint required")
    try:
        result = validate(args.checkpoint, args.phase)
    except (OSError, ValueError, TypeError) as exc:
        result = {"ready": False, "errors": [str(exc)]}
    print(json.dumps(result, indent=2))
    return 0 if result["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
