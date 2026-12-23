# SYNTHETISCH: Beispiele in den eigenen Formaten der Programme

Alle Bäume, Personen und Messwerte sind erfunden. Wo möglich, ist es dieselbe Wiese wie in `../verlauf-SYNTHETISCH/`.

| Datei | So entstanden | Verlässlichkeit |
|---|---|---|
| `baumbuch/*.csv`, `*.geojson` | Von der Exportfunktion der Web-App (Stand 22.12.2026) mit erfundenen Bäumen erzeugt | **echte Ausgabe** |
| `treedoc/bongert-*.csv` | Von der CSV-Funktion der Oberfläche mit erfundenen Bäumen erzeugt | **echte Ausgabe** |
| `treedoc/tree-SYNTHETISCH.json` | Von Hand geschrieben, gegen `tree.schema.json` und `photo.schema.json` geprüft | formatgerecht |
| `treedoc/measurements-SYNTHETISCH.json`, `notes-SYNTHETISCH.json` | Von Hand geschrieben, gegen die OpenAPI-Beschreibung geprüft (Antworten für einen Bongert) | formatgerecht |
| `treephoto/measurement-*.md` | Von Hand geschrieben, gegen `submission.schema.json` geprüft | formatgerecht |
| `mundraub/cluster-SYNTHETISCH.json`, `teaser-SYNTHETISCH.json` | Einer echten Antwort der Karte nachgebildet. Mundraub hat keinen offiziellen Export | formatgerecht, undokumentiert |
| `sepp/baeume-NACHGEBAUT-SYNTHETISCH.csv` | Aus Bildschirmfotos (Beschriftungen) und dem CSV-Export von kvwmap abgeleitet | **nur nachgebaut**. Echte Exporte: [`echt/nativ/sepp`](../../echt/nativ/sepp/README.md) |

## Was auffällt

- **Baumbuch** exportiert nur Stammdaten und die letzte Pflege. Vitalität, Bonituren und Fotos fehlen, von Fotos steht nur die Anzahl darin. Das GeoJSON enthält auch Wiesen als Flächen, und viele Zahlen stehen dort als Text.
- **treedoc** verteilt die Angaben auf mehrere Dateien. Das CSV nennt noch die alte Adresse `treedoc.schnittsyndikat.de`.
- **SEPP:** Der CSV-Export von kvwmap lässt die Geometrie weg. Ohne eigene Koordinatenspalten fehlt also die Lage. Er schreibt Windows-1252 statt UTF-8. Ein [echter Export](../../echt/nativ/sepp/baeume.csv) hat das bestätigt.
- **Mundraub** schreibt Koordinaten als Breite, Länge und mal als Text, mal als Zahl.
