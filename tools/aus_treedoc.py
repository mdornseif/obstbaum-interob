#!/usr/bin/env python3
"""Wandelt treedoc-Bäume in unser Austauschpaket um.

  python3 tools/aus_treedoc.py BAEUME.json ORDNER

BAEUME.json ist eine Liste von Antworten auf GET /api/tree/v1/tree/{id}.
Liegt ein Bild als ORDNER/fotos/{id}.jpg vor, wird es verwendet, sonst seine Webadresse.
"""
import hashlib
import json
import pathlib
import sys
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARTEN = json.loads((ROOT / "data/obstarten.json").read_text("utf-8"))["obstarten"]
NACH_LAT = {n.lower(): a for a in ARTEN for n in [a["obstart_lat"], *a["lat_synonyme"]]}
STAMMFORM = {k: k for k in ("Hochstamm", "Halbstamm", "Heister", "Busch", "Spindel", "Säule")} | {"sonstiges": "Sonstige"}
MOTIV = {k: k for k in ("Gesamtbaum", "Krone", "Stamm", "Rinde", "Blatt", "Blüte", "Frucht", "Wurzel")}
MOTIV |= {"Verletzung": "Schaden", "Schädling": "Schaden", "Ernte": "Sonstige", "Typenschild": "Sonstige"}
SKALA = {"vitalitaet": "Roloff", "fruchtbehang": "Behang TreePhoto"}


def baum_uri(i):
    return f"https://treedoc.foxel.org/store/{i}/"


def urn(baum, i):
    """Immer dieselbe Kennung für denselben treedoc-Eintrag."""
    return "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, baum_uri(baum) + "#" + i))


def eintrag(xy, **p):
    p = {k: v for k, v in p.items() if v not in (None, "", [])}
    return {"type": "Feature", "id": p["uri"], "geometry": xy and {"type": "Point", "coordinates": xy}, "properties": p}


def baum(t):
    art = NACH_LAT.get((t.get("species") or "").lower())
    name = art["obstart"] if art else "Sonstige" if t.get("species") else "unbekannt"
    sorte = t.get("sorte")
    if sorte in {a["obstart"] for a in ARTEN}:  # treedoc trägt hier manchmal nur die Obstart ein
        sorte = None
    ort, est = t["location"], t.get("estimate", {})
    return eintrag(
        [ort["lon"], ort["lat"]], uri=baum_uri(t["id"]),
        vorgaenger=baum_uri(t["vorgaenger_tree_id"]) if t.get("vorgaenger_tree_id") else None,
        baumnummer=t.get("loc_name"), status="gerodet" if t.get("status") == "gerodet" else "stehend",
        geaendert=t["saved_at"],
        lage_genauigkeit_m=round(est["error_m"], 1) if ort.get("source") == "estimate" and est.get("error_m", 999) < 999 else None,
        obstart=name, obstart_lat=art["obstart_lat"] if art else t.get("species"), obstart_ids=art["obstart_ids"] if art else None,
        sorte=sorte, sorte_ids=[f"https://treedoc.foxel.org/sorten/{t['obstdoc_id']}/"] if sorte and t.get("obstdoc_id") else None,
        pflanzjahr=t.get("pflanzjahr"), stammform=STAMMFORM.get(t.get("baumform")),
        treedoc_position=t.get("position"), treedoc_unterlage=t.get("unterlage"), treedoc_gerodet_am=t.get("gerodet_am"),
        treedoc_pflanzungszeitpunkt=t.get("pflanzungszeitpunkt"), treedoc_baumschule=t.get("baumschule"), treedoc_herkunft=t.get("herkunft"),
        treedoc_schlagwoerter=t.get("tags"))


def beobachtung(t, m):
    z = m["measured_at"]
    return eintrag(
        None, uri=urn(t["id"], m["id"]), baum=baum_uri(t["id"]),
        zeitpunkt=z[:10] if z[11:19] == "00:00:00" else z,  # Mitternacht heißt in treedoc: nur der Tag ist bekannt
        merkmal=m["quantity"], wert=m["value"], einheit=m.get("unit"), skala=SKALA.get(m["quantity"]), methode=m.get("method"),
        messhoehe_m=1.3 if m["quantity"] in ("bhd", "stammumfang") else None,
        fotos=[urn(t["id"], m["photo_id"])] if m.get("photo_id") else None, bemerkung=m.get("note"))


def foto(t, p, ordner):
    lokal = ordner / f"fotos/{p['id']}.jpg"
    return eintrag(
        [round(p["lon"], 7), round(p["lat"], 7)] if p.get("lat") else None, uri=urn(t["id"], p["id"]), baum=baum_uri(t["id"]),
        datei=f"fotos/{p['id']}.jpg" if lokal.exists() else p["full_url"].split("?")[0], geaendert=p["updated_at"],
        aufgenommen=p.get("created_at"), motiv=MOTIV.get(p.get("topic"), "Sonstige" if p.get("topic") else None),
        lage_genauigkeit_m=round(p["gps_horiz_err_m"], 1) if p.get("gps_horiz_err_m") else None,
        richtung_grad=round(p["compass_deg"], 1) % 360 if p.get("compass_deg") is not None else None,
        sha1=hashlib.sha1(lokal.read_bytes()).hexdigest() if lokal.exists() else None, bemerkung=p.get("description"))


def umwandeln(baeume, ordner):
    s = lambda v, i, f: {"type": "FeatureCollection", "format_version": v, **({"inhalt": i} if i else {}), "features": f}
    return {"baeume": s("0.1", None, [baum(t) for t in baeume]),
            "beobachtungen": s("0.2", "beobachtungen", [beobachtung(t, m) for t in baeume for m in t.get("measurements", [])]),
            "fotos": s("0.2", "fotos", [foto(t, p, ordner) for t in baeume for p in t["photos"]])}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    ziel = pathlib.Path(sys.argv[2])
    ziel.mkdir(parents=True, exist_ok=True)
    for n, d in umwandeln(json.loads(pathlib.Path(sys.argv[1]).read_text("utf-8")), ziel).items():
        (ziel / f"{n}.geojson").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", "utf-8")
        print(n, len(d["features"]))
