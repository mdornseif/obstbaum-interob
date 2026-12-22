#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.20,<5"]
# ///
"""Prüft Austauschdateien: uv run tools/validate.py DATEI [DATEI ...]

Fehler verletzen das Format (Rückgabewert 1), Warnungen sind Auffälligkeiten.
"""
import json
import pathlib
import sys

from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schema/obstbaum-kern.schema.json").read_text("utf-8"))
ARTEN = {a["obstart"]: a for a in json.loads((ROOT / "data/obstarten.json").read_text("utf-8"))["obstarten"]}


def pruefe(d):
    """Rückgabe (fehler, warnungen) als Listen von Texten."""
    fehler = [f"{e.json_path}: {e.message}" for e in Draft202012Validator(SCHEMA).iter_errors(d)]
    if fehler:
        return fehler, []
    warn, gesehen = [], set()
    for i, f in enumerate(d["features"]):
        p, wo = f["properties"], f"features[{i}]"
        if f["id"] != p["uri"]:
            fehler.append(f"{wo}: id und uri sind verschieden")
        if p["uri"] in gesehen:
            fehler.append(f"{wo}: URI kommt mehrfach vor: {p['uri']}")
        gesehen.add(p["uri"])
        if p["uri"] in p.get("gleicher_baum", []) or p["uri"] == p.get("vorgaenger"):
            fehler.append(f"{wo}: der Baum verweist auf sich selbst")
        a = ARTEN.get(p["obstart"])
        if a:
            if "obstart_lat" in p and p["obstart_lat"] not in [a["obstart_lat"], *a["lat_synonyme"]]:
                warn.append(f"{wo}: obstart_lat „{p['obstart_lat']}“ passt nicht zu {p['obstart']}")
            fremd = {u for n, b in ARTEN.items() if n != p["obstart"] for u in b["obstart_ids"]}
            for u in p.get("obstart_ids", []):
                if u in fremd:
                    warn.append(f"{wo}: {u} gehört zu einer anderen Obstart als {p['obstart']}")
    return fehler, warn


if __name__ == "__main__":
    schlecht = False
    for n in sys.argv[1:] or sys.exit(__doc__):
        fe, wa = pruefe(json.loads(pathlib.Path(n).read_text("utf-8")))
        schlecht |= bool(fe)
        print(f"{n}: {len(fe)} Fehler, {len(wa)} Warnungen")
        for x in fe:
            print("  Fehler:", x)
        for x in wa:
            print("  Warnung:", x)
    sys.exit(schlecht)
