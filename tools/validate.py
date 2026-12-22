#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.20,<5"]
# ///
"""Prüft Austauschdateien: uv run tools/validate.py DATEI|ORDNER [...]

Bei einem Ordner werden baeume, beobachtungen und fotos samt Verweisen geprüft.

Fehler verletzen das Format (Rückgabewert 1), Warnungen sind Auffälligkeiten.
"""
import collections
import hashlib
import json
import pathlib
import sys
import urllib.parse

from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schema/obstbaum-kern.schema.json").read_text("utf-8"))
VERLAUF = {n: json.loads((ROOT / f"schema/obstbaum-{n}.schema.json").read_text("utf-8")) for n in ("beobachtungen", "fotos")}
KUERZEL = {urllib.parse.urlsplit(x["adresse"]).netloc: k for k, x in SCHEMA["x-verzeichnisse"].items()}
ARTEN = {a["obstart"]: a for a in json.loads((ROOT / "data/obstarten.json").read_text("utf-8"))["obstarten"]}


def gebuendelt(zaehler):
    """Gleiche Auffälligkeiten nur einmal, mit Anzahl."""
    return [f"{x} ({n}-mal)" for x, n in zaehler.most_common()]


def pruefe(d):
    """Rückgabe (fehler, warnungen) als Listen von Texten."""
    inhalt = d.get("inhalt") if isinstance(d, dict) else None
    schema = VERLAUF.get(inhalt, SCHEMA) if isinstance(inhalt, str) else SCHEMA
    fehler = [f"{e.json_path}: {e.message}" for e in Draft202012Validator(schema).iter_errors(d)]
    if fehler:
        return fehler, []
    warn, gesehen = collections.Counter(), set()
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
        if p["uri"] in p.get("weitere_uris", []) or p["uri"] == p.get("vorgaenger"):
            fehler.append(f"{wo}: der Baum verweist auf sich selbst")
        a = ARTEN.get(p["obstart"])
        if a:
            if "obstart_lat" in p and p["obstart_lat"] not in [a["obstart_lat"], *a["lat_synonyme"]]:
                warn[f"obstart {p['obstart']} gilt, obstart_lat „{p['obstart_lat']}“ passt nicht dazu"] += 1
            fremd = {u for n, b in ARTEN.items() if n != p["obstart"] for u in b["obstart_ids"]}
            for u in p.get("obstart_ids", []):
                if u in fremd:
                    warn[f"obstart {p['obstart']} gilt, {u} gehört zu einer anderen Obstart"] += 1
        for u in (*p.get("obstart_ids", []), *p.get("sorte_ids", [])):
            if u.startswith(("http://", "https://")):
                k = KUERZEL.get(urllib.parse.urlsplit(u).netloc)
                if k:
                    warn[f"Webadresse statt Kürzel {k}:"] += 1
            elif u.split(":")[0] not in SCHEMA["x-verzeichnisse"]:
                warn[f"unbekanntes Verzeichnis {u.split(':')[0]}"] += 1
    return fehler, gebuendelt(warn)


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
    lose = collections.Counter()
    for n in ("beobachtungen", "fotos"):
        for p in teile.get(n, []):
            ziele = [("baeume", p["baum"])] + [("fotos", u) for u in p.get("fotos", [])]
            ziele += [("beobachtungen", p["ersetzt"])] if "ersetzt" in p else []
            lose.update(f"{n}: Verweis auf einen Eintrag, der in {z} fehlt" for z, u in ziele if u not in uris.get(z, ()))
    warn += gebuendelt(lose)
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
