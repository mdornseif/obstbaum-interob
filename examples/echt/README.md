# Echte Daten: Streuobstwiese der Naturschule Aggerbogen

31 Bäume und ein gerodeter, 103 Messungen und 34 Fotos. Abgerufen aus treedoc am 22.12.2026 (Bongert `IiVfBD5`), die Archivdateien am 23.12.2026 in der neuen, flachen Form.

So öffnet man sie in QField und QGIS: [Anleitung](../README.md).

- `aggerbogen-qfield.zip`: fertiges Projekt für QField und QGIS, enthält alles aus `aggerbogen/`
- `aggerbogen/`: Austauschformat (GeoJSON), GeoPackage und QGIS-Projekt. Die Fotos sind auf treedoc verlinkt und brauchen Internet.
- `nativ/treedoc/`: die eigenen Formate von treedoc
  - `store/{id}/tree.json`: **Archivformat**, unverändert von `https://treedoc.foxel.org/store/{id}/tree.json`, mit den Angaben zu allen Fotos
  - `aggerbogen-measurements.json`: Messwerte aus der Schnittstelle, weil sie nicht im Archiv stehen
  - `bongert-….csv`: CSV der Oberfläche
  - `fotoauswahl.json`: welche Fotos im Austauschpaket stehen
- `nativ/sepp/`: dieselben Bäume als [Export aus SEPP](nativ/sepp/README.md), in das wir sie zum Test eingetragen haben
- `nativ/baumbuch/`: [Testdateien und Exporte](nativ/baumbuch/README.md) aus Baumbuch

So ist `aggerbogen/` entstanden:

```bash
python3 tools/aus_treedoc.py examples/echt/nativ/treedoc/store examples/echt/aggerbogen \
  --messwerte examples/echt/nativ/treedoc/aggerbogen-measurements.json \
  --fotos examples/echt/nativ/treedoc/fotoauswahl.json
```

## Ausgelassen oder verändert

- Die Baumdaten sind vollständig, bis auf die Auswahl der Fotos. Felder ohne Entsprechung im Austauschformat beginnen mit `treedoc_` oder stehen nur in den Rohdaten.
- Notizen sind nicht dabei. Schlagwörter fehlen, weil sie nicht im Archiv stehen.
- Für Fotos nennt das Archiv keinen Änderungszeitpunkt. `geaendert` ist deshalb der Speicherzeitpunkt des Baums oder die Aufnahme, je nachdem, was später war.
- Von 608 Fotos sind im Austauschpaket höchstens zwei je Baum dabei (Gesamtbaum und Frucht), als Link auf das Original. Zwei Bilder mit einer Person fehlen dort.
