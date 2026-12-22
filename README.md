# ⚠️ ENTWURF: Interoperabilität von Obstbaum-Apps

> [!CAUTION]
> **Dies ist ein ENTWURF (0.1).** Noch nicht stabil: Felder, Werte und Regeln können sich jederzeit ändern. Bitte noch nicht in Apps einbauen.

Webseite: <https://mdornseif.github.io/obstbaum-interob/> mit Problem und Vergleich der Programme, dazu der [Entwurf des Formats](https://mdornseif.github.io/obstbaum-interob/format.html). Sie wird bei jedem Push auf `main` neu erzeugt.

- `schema/obstbaum-kern.schema.json`: Beschreibung des Austauschformats, einzige Quelle für Felder, Werte und Regeln
- `data/obstarten.json`: gemeinsame Liste der Obstarten mit Kennungen
- `schema/obstbaum-beobachtungen.schema.json`, `schema/obstbaum-fotos.schema.json`: der Verlauf eines Baums
- [`examples/README.md`](examples/README.md): Testdaten in QField und QGIS ausprobieren
- `examples/echt/`: **echte Daten** der Streuobstwiese der Naturschule Aggerbogen, als Export aus treedoc, im Austauschformat und als Projekt für QGIS und QField
- `examples/synthetisch/`: **erfundene Daten**, jede Datei oder ihr Ordner trägt `SYNTHETISCH` im Namen: einfaches und komplexes Beispiel, Verlauf, eigene Formate der Programme
- `docs/format.html`: Dokumentation, automatisch erzeugt, nicht von Hand ändern
- `docs/anpassungen.html`: was in den Programmen schon angeglichen wurde, von Hand geschrieben
- `docs/index.html`: Startseite der Webseite, von Hand geschrieben: Problem und Vergleich von Mundraub, Baumbuch, SEPP, Erhalternetzwerk und treedoc

```bash
python3 tools/build_docs.py                      # Dokumentation erzeugen
python3 tools/build_docs.py --site _site         # schlichte Webseite erzeugen
uv run tools/validate.py examples/synthetisch/komplex-SYNTHETISCH.geojson   # Datei prüfen
python3 tools/gpkg.py hin ORDNER                 # GeoPackage für QGIS erzeugen
python3 tools/aus_treedoc.py ARCHIV ORDNER       # tree.json aus dem treedoc-Archiv umwandeln
python3 tools/gpkg.py zurueck DATEI ORDNER       # GeoPackage zurück in GeoJSON
uv run tools/test_format.py                      # Tests
```

Projekt für QGIS und QField zu einem Ordner mit `obstbaum.gpkg` erzeugen (braucht Docker):

```bash
docker build -t obstbaum-qgis tools/qgis
docker run --rm -v "$PWD:/w" obstbaum-qgis python3 /w/tools/qgis/projekt.py /w/ORDNER
```
