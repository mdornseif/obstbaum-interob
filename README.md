# ⚠️ ENTWURF: Interoperabilität von Obstbaum-Apps

> [!CAUTION]
> **Dies ist ein ENTWURF (0.1).** Noch nicht stabil: Felder, Werte und Regeln können sich jederzeit ändern. Bitte noch nicht in Apps einbauen.

Webseite des Formats: <https://mdornseif.github.io/obstbaum-interob/>, wird bei jedem Push auf `main` neu erzeugt.

- `schema/obstbaum-kern.schema.json`: Beschreibung des Austauschformats, einzige Quelle für Felder, Werte und Regeln
- `data/obstarten.json`: gemeinsame Liste der Obstarten mit Kennungen
- `examples/einfach.geojson`: einfaches Beispiel, nur Pflichtangaben
- `examples/beispiel.geojson`: komplexes Beispiel mit allen Feldern
- `schema/obstbaum-beobachtungen.schema.json`, `schema/obstbaum-fotos.schema.json`: der Verlauf eines Baums
- `examples/verlauf/`: Beispielpaket mit Bäumen, Beobachtungen, Fotos und daraus erzeugtem GeoPackage für QGIS
- `examples/nativ/`: Beispieldateien in den eigenen Formaten der Programme, mit Angabe der Herkunft
- `docs/format.html`: Dokumentation, automatisch erzeugt, nicht von Hand ändern
- `docs/uebersicht.html`: Vergleich von Mundraub, Baumbuch, SEPP und treedoc

```bash
python3 tools/build_docs.py                      # Dokumentation erzeugen
python3 tools/build_docs.py --site _site         # schlichte Webseite erzeugen
uv run tools/validate.py examples/beispiel.geojson   # Datei prüfen
python3 tools/gpkg.py hin ORDNER                 # GeoPackage für QGIS erzeugen
python3 tools/gpkg.py zurueck DATEI ORDNER       # GeoPackage zurück in GeoJSON
uv run tools/test_format.py                      # Tests
```
