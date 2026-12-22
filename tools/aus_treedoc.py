#!/usr/bin/env python3
"""Wandelt Bäume aus dem Archivformat von treedoc in unser Austauschpaket um.

  python3 tools/aus_treedoc.py ARCHIV ORDNER [--messwerte DATEI] [--fotos DATEI]

ARCHIV       Ordner mit {id}/tree.json, wie unter https://treedoc.foxel.org/store/
--messwerte  Antwort auf GET /api/tree/v1/bongert/{id}/measurements, denn Messwerte
             stehen nicht im Archiv
--fotos      JSON-Liste mit Foto-IDs, wenn nicht alle Fotos übernommen werden sollen

Liegt ein Bild als ORDNER/fotos/{id}.jpg vor, wird es verwendet, sonst seine Webadresse.
"""
import argparse
import hashlib
import json
import pathlib
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARTEN = json.loads((ROOT / "data/obstarten.json").read_text("utf-8"))["obstarten"]
NACH_LAT = {n.lower(): a for a in ARTEN for n in [a["obstart_lat"], *a["lat_synonyme"]]}
STAMMFORM = {k: k for k in ("Hochstamm", "Halbstamm", "Heister", "Busch", "Spindel", "Säule")} | {"sonstiges": "Sonstige"}
MOTIV = {k: k for k in ("Gesamtbaum", "Krone", "Stamm", "Rinde", "Blatt", "Blüte", "Frucht", "Wurzel")}
MOTIV |= {"Verletzung": "Schaden", "Schädling": "Schaden", "Ernte": "Sonstige", "Typenschild": "Sonstige"}
SKALA = {"fruchtbehang": "Behang TreePhoto"}
UNGEKLAERT = {"vitalitaet"}  # keine vereinbarte Skala, wird nicht übertragen


ARCHIV = "https://treedoc.foxel.org/"


def baum_uri(i):
    return f"{ARCHIV}store/{i}/"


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
        sorte=sorte, sorte_ids=[f"obstdoc:{t['obstdoc_id']}"] if sorte and t.get("obstdoc_id") else None,
        pflanzjahr=t.get("pflanzjahr"), stammform=STAMMFORM.get(t.get("baumform")),
        treedoc_position=t.get("position"), treedoc_unterlage=t.get("unterlage"), treedoc_gerodet_am=t.get("gerodet_am"),
        treedoc_pflanzungszeitpunkt=t.get("pflanzungszeitpunkt"), treedoc_baumschule=t.get("baumschule"), treedoc_herkunft=t.get("herkunft"))


def beobachtung(m):
    z = m["measured_at"]
    return eintrag(
        None, uri=urn(m["tree_id"], m["id"]), baum=baum_uri(m["tree_id"]),
        zeitpunkt=z[:10] if z[11:19] == "00:00:00" else z,  # Mitternacht heißt in treedoc: nur der Tag ist bekannt
        merkmal=m["quantity"], wert=m["value"], einheit=m.get("unit"), skala=SKALA.get(m["quantity"]), methode=m.get("method"),
        messhoehe_m=1.3 if m["quantity"] in ("bhd", "stammumfang") else None,
        fotos=[urn(m["tree_id"], m["photo_id"])] if m.get("photo_id") else None, bemerkung=m.get("note"))


def foto(t, p, ordner):
    lokal = ordner / f"fotos/{p['id']}.jpg"
    return eintrag(
        [round(p["lon"], 7), round(p["lat"], 7)] if p.get("lat") else None, uri=urn(t["id"], p["id"]), baum=baum_uri(t["id"]),
        datei=f"fotos/{p['id']}.jpg" if lokal.exists() else ARCHIV + p["store_key"],
        geaendert=max(t["saved_at"], p.get("timestamp") or ""),  # das Archiv nennt für Fotos keinen eigenen Änderungszeitpunkt
        aufgenommen=p.get("timestamp"), motiv=MOTIV.get(p.get("topic"), "Sonstige" if p.get("topic") else None),
        lage_genauigkeit_m=round(p["gps_horiz_err_m"], 1) if p.get("gps_horiz_err_m") else None,
        richtung_grad=round(p["compass_deg"], 1) % 360 if p.get("compass_deg") is not None else None,
        sha1=hashlib.sha1(lokal.read_bytes()).hexdigest() if lokal.exists() else None, bemerkung=p.get("description"))


def umwandeln(baeume, ordner, messwerte=(), auswahl=None):
    s = lambda v, i, f: {"type": "FeatureCollection", "format_version": v, **({"inhalt": i} if i else {}), "features": f}
    fotos = [foto(t, p, ordner) for t in baeume for p in t["photos"] if auswahl is None or p["id"] in auswahl]
    platz = {t["id"]: n for n, t in enumerate(baeume)}
    messwerte = sorted((m for m in messwerte if m["tree_id"] in platz and m["quantity"] not in UNGEKLAERT), key=lambda m: (platz[m["tree_id"]], m["measured_at"], m["id"]))
    return {"baeume": s("0.1", None, [baum(t) for t in baeume]),
            "beobachtungen": s("0.2", "beobachtungen", [beobachtung(m) for m in messwerte]),
            "fotos": s("0.2", "fotos", fotos)}


def lies(datei):
    return json.loads(pathlib.Path(datei).read_text("utf-8"))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("archiv", type=pathlib.Path)
    a.add_argument("ordner", type=pathlib.Path)
    a.add_argument("--messwerte")
    a.add_argument("--fotos")
    a = a.parse_args()
    baeume = sorted(map(lies, a.archiv.glob("*/tree.json")), key=lambda t: (t.get("loc_name") or "", t["id"]))
    if not baeume:
        raise SystemExit(f"keine tree.json unter {a.archiv}")
    a.ordner.mkdir(parents=True, exist_ok=True)
    paket = umwandeln(baeume, a.ordner, lies(a.messwerte) if a.messwerte else (), set(lies(a.fotos)) if a.fotos else None)
    for n, d in paket.items():
        (a.ordner / f"{n}.geojson").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", "utf-8")
        print(n, len(d["features"]))
