# Baumbuch: Testdateien und echte Exporte

Entstanden am 23.12.2026 in der Web-App, ohne Konto. Was wir damit gemacht haben, steht auf der Seite [Export und Import](https://mdornseif.github.io/obstbaum-interob/tests.html).

| Datei | Was es ist |
|---|---|
| `eingabe-aus-treedoc.geojson` | **Von uns umgebaut:** Wiese und 31 Bäume aus treedoc, mit den Feldnamen von Baumbuch |
| `export.geojson`, `export.csv` | Echter Export danach, unverändert. Das Pflegeprotokoll und das Foto an Baum 618 sind **erfunden** und nur zum Test eingetragen |
| `eingabe-aus-sepp.csv` | **Von uns ergänzt:** der [CSV-Export aus SEPP](../sepp/baeume.csv) mit Breite und Länge aus dem GeoJSON-Export, in UTF-8 |
| `export-nach-sepp-import.geojson` | Echter Export, nachdem Baumbuch `eingabe-aus-sepp.csv` eingelesen hat, unverändert |
