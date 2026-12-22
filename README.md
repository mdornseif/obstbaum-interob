# ⚠️ ENTWURF: Interoperabilität von Obstbaum-Apps

> [!CAUTION]
> **Dies ist ein ENTWURF (0.1).** Noch nicht stabil: Felder, Werte und Regeln können sich jederzeit ändern. Bitte noch nicht in Apps einbauen.

Webseite: <https://mdornseif.github.io/obstbaum-interob/> mit Problem und Vergleich der Programme, dazu der [Entwurf des Formats](https://mdornseif.github.io/obstbaum-interob/format.html). Sie wird bei jedem Push auf `main` neu erzeugt.

- `schema/obstbaum-kern.schema.json`: Beschreibung des Austauschformats, einzige Quelle für Felder, Werte und Regeln
- `data/obstarten.json`: gemeinsame Liste der Obstarten mit Kennungen
- `examples/einfach.geojson`: einfaches Beispiel, nur Pflichtangaben
- `examples/beispiel.geojson`: komplexes Beispiel mit allen Feldern
- `docs/format.html`: Dokumentation, automatisch erzeugt, nicht von Hand ändern
- `docs/index.html`: Startseite der Webseite, von Hand geschrieben: Problem und Vergleich von Mundraub, Baumbuch, SEPP, Erhalternetzwerk und treedoc

```bash
python3 tools/build_docs.py                      # Dokumentation erzeugen
python3 tools/build_docs.py --site _site         # schlichte Webseite erzeugen
uv run tools/validate.py examples/beispiel.geojson   # Datei prüfen
uv run tools/test_format.py                      # Tests
```
