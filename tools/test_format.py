#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.20,<5"]
# ///
"""Tests für Schema, Listen und Dokumentation: uv run tools/test_format.py"""
import copy
import json
import pathlib
import re
import shutil
import sqlite3
import tempfile
import unittest
import zipfile

from jsonschema import Draft202012Validator

import aus_treedoc
import build_docs
import gpkg
import html_format
import validate as v

BSP = json.loads((v.ROOT / "examples/synthetisch/komplex-SYNTHETISCH.geojson").read_text("utf-8"))


class Format(unittest.TestCase):
    def mit(self, i=0, weg=(), **felder):
        d = copy.deepcopy(BSP)
        p = d["features"][i]["properties"]
        p.update(felder)
        for k in weg:
            del p[k]
        return v.pruefe(d)

    def test_schema_und_beispiel(self):
        Draft202012Validator.check_schema(v.SCHEMA)
        self.assertEqual(v.pruefe(BSP), ([], []))
        einfach = json.loads((v.ROOT / "examples/synthetisch/einfach-SYNTHETISCH.geojson").read_text("utf-8"))
        self.assertEqual(v.pruefe(einfach), ([], []))
        angaben = v.SCHEMA["$defs"]["angaben"]
        self.assertEqual(set(einfach["features"][0]["properties"]), set(angaben["required"]))
        self.assertEqual(set(BSP["features"][0]["properties"]), set(angaben["properties"]))

    def test_verweis_auf_schema(self):
        for n, s in {"kern": v.SCHEMA, **v.VERLAUF}.items():
            self.assertIn("$schema", s["required"])
            datei = s["properties"]["$schema"]["const"].rsplit("/", 1)[1]
            self.assertEqual(datei, f"obstbaum-{n}.schema.json")
            self.assertIn(f"schema/{datei}", build_docs.DATEIEN)  # sonst fehlt sie auf der Webseite
        for d in ({k: x for k, x in BSP.items() if k != "$schema"}, BSP | {"$schema": "https://example.org/x.json"}):
            self.assertTrue(v.pruefe(d)[0])

    def test_obstarten_gleich_schema(self):
        enum = v.SCHEMA["$defs"]["angaben"]["properties"]["obstart"]["enum"]
        self.assertEqual(enum, [*v.ARTEN, "Sonstige", "unbekannt"])

    def test_kennungen_eindeutig(self):
        ids = [u for a in v.ARTEN.values() for u in a["obstart_ids"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_ids_kuerzel_und_nummer(self):
        for u in ("wikidata:Q504565", "obstdoc:479w7hfsm8", "wikidata:504565", "neu:abc-1", "https://neue-app.example/sorten/17"):
            self.assertFalse(self.mit(sorte_ids=[u])[0], u)
        for u in ("Q504565", "obstdoc:", "neu:a b"):
            self.assertTrue(self.mit(sorte_ids=[u])[0], u)

    def test_webadresse_nur_ohne_kuerzel(self):
        self.assertEqual(self.mit(sorte_ids=["https://neue-app.example/sorten/17"]), ([], []))
        self.assertEqual(self.mit(sorte_ids=["http://www.wikidata.org/entity/Q504565"]), ([], ["Webadresse statt Kürzel wikidata: (1-mal)"]))

    def test_hoechstlaengen(self):
        for s in (v.SCHEMA, *v.VERLAUF.values()):
            for k, f in s["$defs"]["angaben"]["properties"].items():
                if "enum" not in f and f["type"] in ("string", "array"):
                    self.assertIn("maxLength", f.get("items", f), k)
        self.assertFalse(self.mit(sorte="x" * 200, treedoc_notiz="x" * 10000)[0])
        for f in ({"sorte": "x" * 201}, {"treedoc_notiz": "x" * 10001}, {"sorte_ids": [f"neu:{n}" for n in range(101)]}):
            self.assertTrue(self.mit(**f)[0])

    def test_widerspruch_wird_gebuendelt(self):
        d = copy.deepcopy(BSP)
        f = d["features"][0]
        f["properties"].update(obstart="Apfel", obstart_lat="Pyrus communis")
        f["properties"].pop("obstart_ids", None)
        d["features"] = [copy.deepcopy(f) for _ in range(300)]
        for n, x in enumerate(d["features"]):
            x["id"] = x["properties"]["uri"] = f"https://example.org/{n}"
        fehler, warn = v.pruefe(d)
        self.assertEqual((fehler, len(warn)), ([], 1))
        self.assertIn("300-mal", warn[0])

    def test_feldbeispiele_gueltig(self):
        for k, f in v.SCHEMA["$defs"]["angaben"]["properties"].items():
            for e in f["examples"]:
                self.assertTrue(Draft202012Validator(f).is_valid(e), k)

    def test_pflichtfelder(self):
        for k in ("uri", "status", "geaendert", "obstart"):
            self.assertTrue(self.mit(weg=[k])[0], k)

    def test_falsche_werte(self):
        for f in ({"obstart": "Apfl"}, {"status": "aktiv"}, {"baumnummer": 17}, {"pflanzjahr": "1998"},
                  {"geaendert": "2026-12-22"}, {"uri": "abc123"}, {"sorte": ""}, {"sorte": None},
                  {"uri": "https://example.org/anderer"}, {"weitere_uris": [BSP["features"][0]["id"]]},
                  {"sorte_bestimmung": "unbestimmt"}):
            self.assertTrue(self.mit(**f)[0], f)
        self.assertTrue(self.mit(weg=["sorte"])[0])

    def test_doppelte_uri(self):
        d = copy.deepcopy(BSP)
        d["features"].append(d["features"][0])
        self.assertTrue(v.pruefe(d)[0])

    def test_zusatzfelder_erlaubt(self):
        self.assertEqual(self.mit(treedoc_position="A02"), ([], []))

    def test_widerspruch_wird_gewarnt(self):
        fe, wa = self.mit(obstart="Birne")
        self.assertEqual((fe, len(wa)), ([], 4))

    def test_dokumentation_aktuell(self):
        self.assertEqual(build_docs.OUT.read_text("utf-8"), build_docs.build())



PAKET = v.ROOT / "examples/synthetisch/verlauf-SYNTHETISCH"
ECHT = v.ROOT / "examples/echt/aggerbogen"


class Verlauf(unittest.TestCase):
    def eintrag(self, **felder):
        d = json.loads((PAKET / "beobachtungen.geojson").read_text("utf-8"))
        f = d["features"][0]
        f["properties"] = {k: f["properties"][k] for k in ("uri", "baum")} | {"zeitpunkt": "2026"} | felder
        d["features"] = [f]
        return v.pruefe(d)[0]

    def test_paket(self):
        for p in (PAKET, ECHT):
            self.assertEqual(v.pruefe_paket(p), ([], []))

    def test_beobachtungen(self):
        for f in ({"merkmal": "jahresphase", "stufe": "Vollblüte"},
                  {"merkmal": "hoehe", "wert": 6.5, "einheit": "m"}, {"merkmal": "rindenfeuchte", "wert": 17},
                  {"merkmal": "hoehe", "wert": 6, "einheit": "m", "zeitpunkt": "2026-03-02"}):
            self.assertEqual(self.eintrag(**f), [], f)
        for f in ({"merkmal": "hoehe"}, {"merkmal": "hoehe", "wert": 650, "einheit": "cm"},
                  {"merkmal": "jahresphase", "stufe": "krank"},
                  {"merkmal": "hoehe", "wert": 6, "einheit": "m", "zeitpunkt": "24.4.2026"}):
            self.assertTrue(self.eintrag(**f), f)

    def test_schemabeispiele_gueltig(self):
        for s in v.VERLAUF.values():
            Draft202012Validator.check_schema(s)
            for k, f in s["$defs"]["angaben"]["properties"].items():
                for e in f["examples"]:
                    self.assertTrue(Draft202012Validator(f).is_valid(e), k)

    def test_beschaedigtes_foto(self):
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(PAKET, t, dirs_exist_ok=True)
            (pathlib.Path(t) / "fotos/5b1f0c52-SYNTHETISCH.jpg").write_bytes(b"x")
            (pathlib.Path(t) / "fotos/9a7e2d14-SYNTHETISCH.jpg").unlink()
            self.assertEqual(len(v.pruefe_paket(t)[0]), 2)

    def test_synthetisches_gekennzeichnet(self):
        for p in (v.ROOT / "examples/synthetisch").rglob("*"):
            if p.is_file() and p.name != "README.md":
                self.assertIn("SYNTHETISCH", str(p.relative_to(v.ROOT)))
        for n in gpkg.TEILE:
            for f in json.loads((PAKET / f"{n}.geojson").read_text("utf-8"))["features"]:
                self.assertIs(f["properties"]["synthetisch"], True)

    def test_native_beispiele_lesbar(self):
        n = v.ROOT / "examples"
        for p in [*n.rglob("*.json"), *n.rglob("*.geojson")]:
            json.loads(p.read_text("utf-8"))


class GeoPackage(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.ordner = pathlib.Path(t.name)
        for n in gpkg.TEILE:
            shutil.copy(PAKET / f"{n}.geojson", self.ordner)
        self.datei = gpkg.hin(self.ordner)
        self.db = sqlite3.connect(self.datei)
        self.addCleanup(self.db.close)

    def stand(self):
        self.db.commit()
        d = gpkg.lesen(self.datei)
        for x in d.values():
            self.assertEqual(v.pruefe(x)[0], [])
        return {n: [f["properties"] for f in x["features"]] for n, x in d.items()}

    def test_hin_und_zurueck_verlustfrei(self):
        self.assertEqual(gpkg.lesen(self.datei), {n: json.loads((PAKET / f"{n}.geojson").read_text("utf-8")) for n in gpkg.TEILE})

    def test_mitgelieferte_datei_aktuell(self):
        for p in (PAKET, ECHT):
            self.assertEqual(gpkg.lesen(p / "obstbaum.gpkg"), {n: json.loads((p / f"{n}.geojson").read_text("utf-8")) for n in gpkg.TEILE})

    def test_qgis_projekt_ohne_feste_pfade(self):
        for p in (PAKET, ECHT):
            with zipfile.ZipFile(p / "obstbaum.qgz") as z:
                t = z.read("obstbaum.qgs").decode("utf-8")
            quellen = set(re.findall(r"<datasource>([^<]*gpkg[^<]*)", t))
            self.assertEqual(quellen, {f"./obstbaum.gpkg|layername={n}" for n in (*gpkg.TEILE, "verlauf_karte")})

    def test_uri_listen(self):
        a, b = "https://example.org/a#b", "urn:uuid:00000000-0000-4000-8000-000000000002"
        for text in (f"{a}\n{b}", f" {a}\r\n\n{b}\n", f'["{a}", "{b}"]'):
            self.db.execute("UPDATE baeume SET weitere_uris=? WHERE fid=1", (text,))
            self.assertEqual(self.stand()["baeume"][0]["weitere_uris"], [a, b])
        self.db.execute("UPDATE baeume SET weitere_uris=' ' WHERE fid=1")
        self.assertNotIn("weitere_uris", self.stand()["baeume"][0])

    def test_fehlende_angaben_werden_ergaenzt(self):
        self.db.execute("INSERT INTO baeume(uri,status,obstart) VALUES('urn:uuid:00000000-0000-4000-8000-000000000001','stehend','Apfel')")
        uri, stand = self.db.execute("SELECT uri,geaendert FROM baeume ORDER BY fid DESC").fetchone()
        self.assertEqual(uri, "urn:uuid:00000000-0000-4000-8000-000000000001")
        self.assertTrue(stand)

    def test_aenderung_stempelt_nur_diesen_baum(self):
        vor = self.stand()["baeume"]
        self.db.execute("UPDATE baeume SET sorte='Hauszwetschge', sorte_bestimmung='vermutet' WHERE fid=3")
        nach = self.stand()["baeume"]
        self.assertGreater(nach[2]["geaendert"], vor[2]["geaendert"])
        self.assertEqual((nach[0], nach[1], nach[3]), (vor[0], vor[1], vor[3]))

    def test_neuer_baum_und_beobachtung(self):
        self.db.execute("INSERT INTO baeume(geom) VALUES(?)", (gpkg.punkt([7.142, 51.113]),))
        b = self.stand()["baeume"][-1]
        self.assertRegex(b["uri"], "^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
        self.assertEqual((b["status"], b["obstart"]), ("stehend", "unbekannt"))
        self.db.execute("INSERT INTO beobachtungen(baum,merkmal,wert,einheit) VALUES(?,'hoehe',2.5,'m')", (b["uri"],))
        self.assertEqual(self.stand()["beobachtungen"][-1]["wert"], 2.5)
        self.assertEqual(self.db.execute("SELECT count(*) FROM verlauf_karte WHERE baum=? AND zeit_utc IS NOT NULL", (b["uri"],)).fetchone(), (1,))

    def test_beobachtung_berichtigen(self):
        self.db.execute("UPDATE beobachtungen SET wert=95, zeitpunkt='2025-03-02' WHERE merkmal='stammumfang'")
        self.assertEqual(self.db.execute("SELECT wert, zeit_utc FROM verlauf_karte WHERE merkmal='stammumfang'").fetchall(), [(95, "2025-03-02T00:00:00Z")])
        self.assertEqual([b["wert"] for b in self.stand()["beobachtungen"] if b["merkmal"] == "stammumfang"], [95])


class Html(unittest.TestCase):
    def test_lesbar_formatiert(self):
        """Abhilfe: python3 tools/html_format.py docs/*.html"""
        for p in sorted((v.ROOT / "docs").glob("*.html")):
            t = p.read_text("utf-8")
            self.assertTrue(html_format.formatiere(t) == t, f"{p.name} ist nicht formatiert")

    def test_darstellung_bleibt(self):
        f = html_format.formatiere
        self.assertEqual(f("<p>a<b>b</b>c</p><p></p>"), "<p>a<b>b</b>c</p>\n<p></p>\n")
        self.assertIn("<pre>x\n   y</pre>", f("<div><pre>x\n   y</pre></div>"))
        with self.assertRaises(ValueError):
            f("<p><b>offen</p>")


class Treedoc(unittest.TestCase):
    def test_archivformat(self):
        """aggerbogen/ entsteht genau so aus tree.json, Messwerten und Fotoauswahl."""
        echt = v.ROOT / "examples/echt"
        nativ = echt / "nativ/treedoc"
        baeume = sorted(map(aus_treedoc.lies, (nativ / "store").glob("*/tree.json")), key=lambda t: (t.get("loc_name") or "", t["id"]))
        neu = aus_treedoc.umwandeln(baeume, echt / "aggerbogen", aus_treedoc.lies(nativ / "aggerbogen-measurements.json"),
                                    set(aus_treedoc.lies(nativ / "fotoauswahl.json")))
        for n, d in neu.items():
            self.assertEqual(d, aus_treedoc.lies(echt / f"aggerbogen/{n}.geojson"), n)


if __name__ == "__main__":
    unittest.main()
