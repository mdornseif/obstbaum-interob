#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.20,<5"]
# ///
"""Tests für Schema, Listen und Dokumentation: uv run tools/test_format.py"""
import copy
import json
import unittest

from jsonschema import Draft202012Validator

import build_docs
import validate as v

BSP = json.loads((v.ROOT / "examples/beispiel.geojson").read_text("utf-8"))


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
        einfach = json.loads((v.ROOT / "examples/einfach.geojson").read_text("utf-8"))
        self.assertEqual(v.pruefe(einfach), ([], []))
        angaben = v.SCHEMA["$defs"]["angaben"]
        self.assertEqual(set(einfach["features"][0]["properties"]), set(angaben["required"]))
        self.assertEqual(set(BSP["features"][0]["properties"]), set(angaben["properties"]))

    def test_obstarten_gleich_schema(self):
        enum = v.SCHEMA["$defs"]["angaben"]["properties"]["obstart"]["enum"]
        self.assertEqual(enum, [*v.ARTEN, "Sonstige", "unbekannt"])

    def test_kennungen_eindeutig(self):
        ids = [u for a in v.ARTEN.values() for u in a["obstart_ids"]]
        self.assertEqual(len(ids), len(set(ids)))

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
                  {"uri": "https://example.org/anderer"}, {"gleicher_baum": [BSP["features"][0]["id"]]},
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


if __name__ == "__main__":
    unittest.main()
