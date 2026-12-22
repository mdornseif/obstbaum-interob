#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.20,<5"]
# ///
"""Prüft Austauschdateien: uv run tools/validate.py DATEI|ORDNER [...]

Bei einem Ordner werden baeume, beobachtungen und fotos samt Verweisen geprüft.

Fehler verletzen das Format (Rückgabewert 1), Warnungen sind Auffälligkeiten.
"""
import hashlib
import json
import pathlib
import sys

from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schema/obstbaum-kern.schema.json").read_text("utf-8"))
VERLAUF = {n: json.loads((ROOT / f"schema/obstbaum-{n}.schema.json").read_text("utf-8")) for n in ("beobachtungen", "fotos")}
ARTEN = {a["obstart"]: a for a in json.loads((ROOT / "data/obstarten.json").read_text("utf-8"))["obstarten"]}


def pruefe(d):
    """Rückgabe (fehler, warnungen) als Listen von Texten."""
    inhalt = d.get("inhalt") if isinstance(d, dict) else None
    schema = VERLAUF.get(inhalt, SCHEMA) if isinstance(inhalt, str) else SCHEMA
    fehler = [f"{e.json_path}: {e.message}" for e in Draft202012Validator(schema).iter_errors(d)]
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
        if schema is not SCHEMA:
            if p["uri"] == p.get("ersetzt"):
                fehler.append(f"{wo}: die Beobachtung ersetzt sich selbst")
            continue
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



def pruefe_paket(ordner):
    """Prüft die Dateien eines Ordners und ihre Verweise untereinander."""
    ordner, fehler, warn, teile = pathlib.Path(ordner), [], [], {}
    for n in ("baeume", "beobachtungen", "fotos"):
        if (ordner / f"{n}.geojson").exists():
            d = json.loads((ordner / f"{n}.geojson").read_text("utf-8"))
            fe, wa = pruefe(d)
            if d.get("inhalt") != (None if n == "baeume" else n):
                fe.append("inhalt passt nicht zum Dateinamen")
            fehler += [f"{n}: {x}" for x in fe]
            warn += [f"{n}: {x}" for x in wa]
            teile[n] = [f["properties"] for f in d.get("features", [])] if not fe else []
    if fehler or "baeume" not in teile:
        return fehler or ["baeume.geojson fehlt"], warn
    uris = {n: {p["uri"] for p in ps} for n, ps in teile.items()}
    for n in ("beobachtungen", "fotos"):
        for p in teile.get(n, []):
            ziele = [("baeume", p["baum"])] + [("fotos", u) for u in p.get("fotos", [])]
            ziele += [("beobachtungen", p["ersetzt"])] if "ersetzt" in p else []
            warn += [f"{n}: {p['uri']} verweist auf {u}, nicht in {z} enthalten" for z, u in ziele if u not in uris.get(z, ())]
    for p in teile.get("fotos", []):
        if not p["datei"].startswith(("http://", "https://")):
            bild = ordner / p["datei"]
            if not bild.is_file():
                fehler.append(f"fotos: {p['datei']} fehlt")
            elif "sha1" in p and hashlib.sha1(bild.read_bytes()).hexdigest() != p["sha1"]:
                fehler.append(f"fotos: {p['datei']} passt nicht zu sha1")
    return fehler, warn


if __name__ == "__main__":
    schlecht = False
    for n in sys.argv[1:] or sys.exit(__doc__):
        ist_ordner = pathlib.Path(n).is_dir()
        fe, wa = pruefe_paket(n) if ist_ordner else pruefe(json.loads(pathlib.Path(n).read_text("utf-8")))
        schlecht |= bool(fe)
        print(f"{n}: {len(fe)} Fehler, {len(wa)} Warnungen")
        for x in fe:
            print("  Fehler:", x)
        for x in wa:
            print("  Warnung:", x)
    sys.exit(schlecht)
