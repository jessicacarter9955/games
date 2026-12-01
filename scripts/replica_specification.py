#!/usr/bin/env python3
"""Render reviewed independent Defold design; never invent missing rules."""
import argparse
import json
import tempfile
from pathlib import Path
from validate_replica_gate import validate

SECTIONS = ("gameplay_rules", "state_machine", "collections", "game_objects",
            "scripts", "gui", "resources", "input", "physics", "scoring",
            "persistence", "audio_fx", "responsive_localization", "platform",
            "acceptance_tests")

def render(checkpoint, design):
    check = validate(checkpoint, "preassembly")
    exempt = {"defold_spec", "publication_ready", "github_pages"}
    if any(e.split(":",1)[0] not in exempt for e in check["errors"]):
        raise ValueError("Gameplay and evidence gates must pass before specification")
    doc = json.loads(checkpoint.read_text(encoding="utf-8"))
    if design.get("reference_build_id") != doc["reference_build_id"] or design.get("reviewed") is not True:
        raise ValueError("Reviewed build-specific design required")
    allowed = {e["file"] for g in doc["gates"] if g["id"] not in exempt
               and g["status"] in ("PASS","VERIFIED_NA") for e in g["evidence"]}
    parts = ["# Independent Defold implementation specification",
             "Reference build: " + doc["reference_build_id"]]
    for section in SECTIONS:
        rows = design.get(section)
        if not isinstance(rows,list) or not rows:
            raise ValueError("Missing reviewed design section: " + section)
        parts.append("## " + section.replace("_"," ").title())
        for row in rows:
            refs = row.get("evidence",[])
            if not refs or any(x not in allowed for x in refs):
                raise ValueError("Unverified design evidence: " + section)
            text = row.get("text","")
            if not isinstance(text,str) or not text.strip():
                raise ValueError("Empty design entry")
            if any(x in text.lower() for x in ("todo","tbd","placeholder")):
                raise ValueError("Unresolved design entry")
            parts.append("- " + text + " (Evidence: " + ", ".join(refs) + ")")
    return "\n\n".join(parts) + "\n"

def self_test():
    with tempfile.TemporaryDirectory() as d:
        cp=Path(d)/"checkpoint.json"
        cp.write_text(json.dumps({"schema_version":2,"reference_build_id":"fixture","gates":[]}))
        try:
            render(cp,{})
        except ValueError:
            pass
        else:
            raise AssertionError("Incomplete evidence accepted")
    print("PASS: incomplete specification rejection")

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--checkpoint",type=Path)
    p.add_argument("--design",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:self_test()
    else:
        if not all((a.checkpoint,a.design,a.out)):p.error("checkpoint, design and out required")
        text=render(a.checkpoint,json.loads(a.design.read_text(encoding="utf-8")))
        with a.out.open("x",encoding="utf-8") as f:f.write(text)
