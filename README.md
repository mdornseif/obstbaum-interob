# Interoperabilität von Obstbaum-Apps

- `schema/obstbaum-kern.schema.json`: Beschreibung des Austauschformats, einzige Quelle für Felder, Werte und Regeln
- `data/obstarten.json`: gemeinsame Liste der Obstarten mit Kennungen
- `examples/beispiel.geojson`: gültige Beispieldatei
- `docs/format.html`: Dokumentation, automatisch erzeugt, nicht von Hand ändern
- `docs/uebersicht.html`: Vergleich von Mundraub, Baumbuch, SEPP und treedoc

```bash
python3 tools/build_docs.py                      # Dokumentation erzeugen
uv run tools/validate.py examples/beispiel.geojson   # Datei prüfen
uv run tools/test_format.py                      # Tests
```
