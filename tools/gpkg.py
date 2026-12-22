#!/usr/bin/env python3
"""Übersetzt ein Paket (baeume, beobachtungen, fotos) in ein GeoPackage und zurück.

  python3 tools/gpkg.py hin ORDNER             schreibt ORDNER/obstbaum.gpkg
  python3 tools/gpkg.py zurueck DATEI ORDNER   schreibt die GeoJSON-Dateien nach ORDNER

Vorhandene Dateien werden nie überschrieben. Die Tabellen folgen den Schemas.
Listen von URIs und IDs stehen als Text im Feld, ein Eintrag je Zeile. So sind sie in QField einzeln antippbar.
Auslöser in der Datei vergeben uri und geaendert selbst, egal womit bearbeitet wird.
"""
import json
import pathlib
import sqlite3
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEILE = {"baeume": "kern", "beobachtungen": "beobachtungen", "fotos": "fotos"}
SCHEMA = {t: json.loads((ROOT / f"schema/obstbaum-{s}.schema.json").read_text("utf-8")) for t, s in TEILE.items()}
FELDER = {t: s["$defs"]["angaben"]["properties"] for t, s in SCHEMA.items()}
URI_LISTEN = ("weitere_uris", "fotos")
TYP = {"number": "REAL", "integer": "INTEGER"}
VORGABE = {("baeume", "status"): "stehend", ("baeume", "obstart"): "unbekannt"}
JETZT = "strftime('%Y-%m-%dT%H:%M:%SZ','now')"
UUID = ("'urn:uuid:'||lower(hex(randomblob(4))||'-'||hex(randomblob(2))||'-4'||substr(hex(randomblob(2)),2)||'-'"
        "||substr('89ab',1+(abs(random())%4),1)||substr(hex(randomblob(2)),2)||'-'||hex(randomblob(6)))")


def utc(z):
    """SQL: Zeitpunkt (Jahr, Tag oder mit Zeitzone) als UTC für die Zeitsteuerung."""
    return f"strftime('%Y-%m-%dT%H:%M:%SZ', CASE length({z}) WHEN 4 THEN {z}||'-01-01' ELSE {z} END)"


GRUND = f"""
PRAGMA application_id = 1196444487; PRAGMA user_version = 10300;
CREATE TABLE gpkg_spatial_ref_sys(srs_name TEXT NOT NULL, srs_id INTEGER PRIMARY KEY, organization TEXT NOT NULL,
 organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT);
INSERT INTO gpkg_spatial_ref_sys VALUES
 ('Undefined cartesian SRS',-1,'NONE',-1,'undefined',NULL),('Undefined geographic SRS',0,'NONE',0,'undefined',NULL),
 ('WGS 84',4326,'EPSG',4326,'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AXIS["Latitude",NORTH],AXIS["Longitude",EAST],AUTHORITY["EPSG","4326"]]',NULL);
CREATE TABLE gpkg_contents(table_name TEXT PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '',
 last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE,
 srs_id INTEGER REFERENCES gpkg_spatial_ref_sys(srs_id));
CREATE TABLE gpkg_geometry_columns(table_name TEXT NOT NULL UNIQUE REFERENCES gpkg_contents(table_name), column_name TEXT NOT NULL,
 geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL REFERENCES gpkg_spatial_ref_sys(srs_id), z TINYINT NOT NULL, m TINYINT NOT NULL,
 PRIMARY KEY(table_name, column_name));
CREATE TABLE gpkg_extensions(table_name TEXT, column_name TEXT, extension_name TEXT NOT NULL, definition TEXT NOT NULL, scope TEXT NOT NULL,
 UNIQUE(table_name, column_name, extension_name));
CREATE TABLE gpkg_data_columns(table_name TEXT NOT NULL, column_name TEXT NOT NULL, name TEXT, title TEXT, description TEXT,
 mime_type TEXT, constraint_name TEXT, PRIMARY KEY(table_name, column_name));
CREATE TABLE gpkg_data_column_constraints(constraint_name TEXT NOT NULL, constraint_type TEXT NOT NULL, value TEXT, min NUMERIC,
 min_is_inclusive BOOLEAN, max NUMERIC, max_is_inclusive BOOLEAN, description TEXT, UNIQUE(constraint_name, constraint_type, value));
INSERT INTO gpkg_extensions VALUES
 ('gpkg_data_columns',NULL,'gpkg_schema','http://www.geopackage.org/spec/#extension_schema','read-write'),
 ('gpkg_data_column_constraints',NULL,'gpkg_schema','http://www.geopackage.org/spec/#extension_schema','read-write');
"""

# Ein Baum oder Foto trägt den Zeitpunkt der letzten Änderung, eine Beobachtung ist unveränderlich.
AUSLOESER = "".join(f"""
CREATE TRIGGER {t}_neu AFTER INSERT ON {t} WHEN coalesce(NEW.uri,'')='' OR coalesce(NEW.geaendert,'')='' BEGIN
 UPDATE {t} SET uri=coalesce(nullif(NEW.uri,''),{UUID}), geaendert={JETZT} WHERE fid=NEW.fid; END;
CREATE TRIGGER {t}_geaendert AFTER UPDATE ON {t} WHEN NEW.geaendert IS OLD.geaendert BEGIN
 UPDATE {t} SET geaendert={JETZT} WHERE fid=NEW.fid; END;
""" for t in ("baeume", "fotos")) + f"""
CREATE TRIGGER beobachtungen_neu AFTER INSERT ON beobachtungen WHEN NEW.zeit_utc IS NULL BEGIN
 UPDATE beobachtungen SET uri=coalesce(nullif(NEW.uri,''),{UUID}), zeitpunkt=coalesce(nullif(NEW.zeitpunkt,''),{JETZT}),
  zeit_utc={utc(f"coalesce(nullif(NEW.zeitpunkt,''),{JETZT})")} WHERE fid=NEW.fid; END;
CREATE TRIGGER beobachtungen_fest BEFORE UPDATE ON beobachtungen WHEN OLD.zeit_utc IS NOT NULL BEGIN
 SELECT RAISE(ABORT,'Beobachtungen werden nicht geändert. Neue Zeile anlegen und in ersetzt die uri der alten eintragen.'); END;
CREATE VIEW verlauf_karte AS SELECT b.fid AS fid, t.geom AS geom, b.zeit_utc AS zeit_utc, b.zeitpunkt AS zeitpunkt, b.merkmal AS merkmal,
 b.wert AS wert, b.einheit AS einheit, b.stufe AS stufe, b.skala AS skala, t.obstart AS obstart, t.sorte AS sorte, b.baum AS baum, b.uri AS uri
 FROM beobachtungen b JOIN baeume t ON t.uri=b.baum
 WHERE b.uri NOT IN (SELECT ersetzt FROM beobachtungen WHERE ersetzt IS NOT NULL);
"""


def punkt(c):
    return None if c is None else b"GP\0\1" + struct.pack("<iBIdd", 4326, 1, 1, c[0], c[1])


def koordinaten(b):
    if b is None or b[3] & 16:
        return None
    i = 8 + (0, 32, 48, 48, 64)[b[3] >> 1 & 7]
    o = "<" if b[i] else ">"
    typ, x, y = struct.unpack_from(o + "Idd", b, i + 1)
    if typ & 0xFFFF not in (1, 1001, 2001, 3001):
        raise ValueError("Geometrie ist kein Punkt")
    return [x, y]


def hin(ordner):
    ordner = pathlib.Path(ordner)
    ziel = ordner / "obstbaum.gpkg"
    if ziel.exists():
        sys.exit(f"{ziel} gibt es schon und könnte Änderungen enthalten. Bitte zuerst umbenennen.")
    daten = {t: json.loads((ordner / f"{t}.geojson").read_text("utf-8"))["features"]
             if (ordner / f"{t}.geojson").exists() else [] for t in TEILE}
    db = sqlite3.connect(ziel)
    db.executescript(GRUND)
    for t, felder in FELDER.items():
        geo = t != "beobachtungen"
        spalten = ["fid INTEGER PRIMARY KEY AUTOINCREMENT"] + ["geom POINT"] * geo
        for k, f in felder.items():
            v = VORGABE.get((t, k))
            spalten.append(f"{k} {TYP.get(f['type'], 'TEXT')}" + " UNIQUE" * (k == "uri") + (f" DEFAULT '{v}'" if v else ""))
            if "enum" in f:
                db.executemany("INSERT INTO gpkg_data_column_constraints(constraint_name,constraint_type,value,description) VALUES(?,'enum',?,?)",
                               [(f"{t}_{k}", e, f.get("x-werte", {}).get(e)) for e in f["enum"]])
        spalten += ["zeit_utc DATETIME"] * (not geo) + ["weitere_felder TEXT"]
        db.execute(f"CREATE TABLE {t}({', '.join(spalten)})")
        xy = [f["geometry"]["coordinates"] for f in daten[t] if f["geometry"]] or [[None, None]]
        rand = [g(c[i] for c in xy) if xy[0][0] is not None else None for g, i in ((min, 0), (min, 1), (max, 0), (max, 1))]
        db.execute("INSERT INTO gpkg_contents(table_name,data_type,identifier,min_x,min_y,max_x,max_y,srs_id) VALUES(?,?,?,?,?,?,?,?)",
                   (t, "features" if geo else "attributes", t, *(rand if geo else [None] * 4), 4326 if geo else None))
        if geo:
            db.execute("INSERT INTO gpkg_geometry_columns VALUES(?,'geom','POINT',4326,0,0)", (t,))
        if t == "baeume":
            karte = rand
        for k, f in felder.items():
            db.execute("INSERT INTO gpkg_data_columns VALUES(?,?,?,?,?,?,?)", (t, k, f"{t}_{k}", None, f["description"],
                       "text/uri-list" if k in URI_LISTEN else None, f"{t}_{k}" if "enum" in f else None))
        for f in daten[t]:
            p = f["properties"]
            z = {k: "\n".join(v) if isinstance(v, list) else v for k, v in p.items() if k in felder}
            rest = {k: v for k, v in p.items() if k not in felder}
            z["weitere_felder"] = json.dumps(rest, ensure_ascii=False) if rest else None
            if geo:
                z["geom"] = punkt(f["geometry"] and f["geometry"]["coordinates"])
            db.execute(f"INSERT INTO {t}({','.join(z)}) VALUES({','.join('?' * len(z))})", list(z.values()))
    db.execute(f"UPDATE beobachtungen SET zeit_utc={utc('zeitpunkt')}")
    db.executescript(AUSLOESER)
    db.execute("INSERT INTO gpkg_contents(table_name,data_type,identifier,min_x,min_y,max_x,max_y,srs_id) VALUES('verlauf_karte','features','verlauf_karte',?,?,?,?,4326)", karte)
    db.execute("INSERT INTO gpkg_geometry_columns VALUES('verlauf_karte','geom','POINT',4326,0,0)")
    db.commit()
    db.close()
    return ziel


def lesen(datei):
    """Rückgabe {teil: FeatureCollection} aus einem GeoPackage."""
    db = sqlite3.connect(f"{pathlib.Path(datei).resolve().as_uri()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    aus = {}
    for t, felder in FELDER.items():
        eintraege = []
        for r in db.execute(f"SELECT * FROM {t} ORDER BY fid"):
            p = {}
            for k, f in felder.items():
                v = r[k]
                if v is None or v == "":
                    continue
                if f["type"] == "array":
                    # Ältere Dateien enthalten hier noch JSON.
                    v = json.loads(v) if v.lstrip().startswith("[") else v.split()
                    if not v:
                        continue
                elif isinstance(v, float) and v.is_integer():
                    v = int(v)
                p[k] = v
            p |= json.loads(r["weitere_felder"] or "{}")
            c = koordinaten(r["geom"]) if t != "beobachtungen" else None
            eintraege.append({"type": "Feature", "id": p.get("uri"),
                              "geometry": c and {"type": "Point", "coordinates": c}, "properties": p})
        kopf = {k: f["const"] for k, f in SCHEMA[t]["properties"].items() if "const" in f}
        aus[t] = {**kopf, "features": eintraege}
    db.close()
    return aus


def zurueck(datei, ordner):
    ordner = pathlib.Path(ordner)
    da = [str(ordner / f"{t}.geojson") for t in TEILE if (ordner / f"{t}.geojson").exists()]
    if da:
        sys.exit(f"Gibt es schon: {', '.join(da)}. Bitte einen leeren Ordner angeben.")
    aus = lesen(datei)
    ordner.mkdir(parents=True, exist_ok=True)
    for t, d in aus.items():
        (ordner / f"{t}.geojson").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return ordner


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["hin"] and len(a) == 2:
        print("geschrieben:", hin(a[1]))
    elif a[:1] == ["zurueck"] and len(a) == 3:
        print("geschrieben:", zurueck(a[1], a[2]))
    else:
        sys.exit(__doc__)
