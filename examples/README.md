# Testdaten

| Ordner | Inhalt |
|---|---|
| [`echt/`](echt/) | **Echte Daten:** Streuobstwiese der Naturschule Aggerbogen, 32 Bäume mit Messungen und Fotos |
| [`synthetisch/`](synthetisch/) | **Erfundene Daten:** einfaches und komplexes Beispiel, Verlauf, eigene Formate der Programme |

Zum Ausprobieren eignet sich am besten [`echt/aggerbogen-qfield.zip`](echt/aggerbogen-qfield.zip). Es enthält ein fertiges Projekt für QField und QGIS. Karte und Fotos kommen aus dem Internet.

## In QField (Handy, Tablet)

Am besten mit Version 4.2 oder neuer, erst ab da gibt es die Fotogalerie. Die deutschen Menünamen können je nach Version etwas abweichen.

1. Diese Adresse kopieren:
   ```
   https://github.com/mdornseif/obstbaum-interob/raw/main/examples/echt/aggerbogen-qfield.zip
   ```
2. In QField **Öffne lokale Daten** (*Open local file*) antippen.
3. Über das Plus **Import von URL** (*Import URL*) wählen und die Adresse einfügen.
4. Im neuen Ordner unter *Projects* auf **obstbaum** tippen. Die Einträge unter *Datasets* sind nur die Rohdaten, ohne Farben und Formulare.

Ist das ZIP schon auf dem Gerät, geht stattdessen **Projekt aus ZIP Ordner importieren** (*Import project from ZIP*).

Nach einer neuen Fassung das ZIP noch einmal importieren. QField legt dafür einen weiteren Ordner an, zum Beispiel `aggerbogen-qfield_1`. Den alten erst löschen, wenn darin keine eigenen Änderungen stecken.

## In QGIS (Rechner)

Das Projekt ist mit QGIS 3.40 erzeugt und geprüft.

1. `echt/aggerbogen-qfield.zip` herunterladen und **entpacken**.
2. `obstbaum.qgz` öffnen. `obstbaum.gpkg` muss im selben Ordner liegen.
3. Mit dem Werkzeug **Objekte abfragen** einen Baum anklicken.

Nicht direkt in `examples/` bearbeiten, sonst ändern sich die Testdaten im Repository.

## Was man sehen sollte

- **Karte:** farbige Kreise je Obstart mit der Baumnummer, weiter weg ohne Nummer, ganz nah auch mit Sorte. Gerodete Bäume sind ein graues Kreuz.
- **Ansichten:** Über die Kartenthemen (in QField im Seitenmenü bei der Legende) wechselt man zwischen „Bäume“, „Bäume und Fotos“ (Pfeile zeigen die Blickrichtung) und „Verlauf“.
- **Formular:** Ein Baum hat die Reiter Baum, Verlauf, Fotos und Technik. Baum 626 hat Messungen und zwei Fotos.
- **Links:** Im Reiter Technik stehen unter „Links zu den IDs“ die Adressen bei obstdoc, Wikidata, GBIF und EPPO, eine je Zeile. In QField ist jede einzeln antippbar.

## Bearbeiten und zurückwandeln

- Bäume und Fotos kann man ändern, `geaendert` setzt die Datei selbst.
- Beobachtungen kann man nur ergänzen. Eine Berichtigung ist eine neue Beobachtung, die in `ersetzt` die URI der alten nennt.
- In QGIS ist das Bearbeiten per Skript geprüft, in QField noch nicht.

Die geänderte `obstbaum.gpkg` wird so wieder zu GeoJSON und geprüft, aufgerufen im Hauptverzeichnis des Repositorys:

```bash
python3 tools/gpkg.py zurueck PFAD/obstbaum.gpkg NEUER_ORDNER
uv run tools/validate.py NEUER_ORDNER/baeume.geojson NEUER_ORDNER/beobachtungen.geojson NEUER_ORDNER/fotos.geojson
```

## Das erfundene Beispiel ansehen

In [`synthetisch/verlauf-SYNTHETISCH/`](synthetisch/verlauf-SYNTHETISCH/) liegt ebenfalls ein Projekt. In QGIS dort `obstbaum.qgz` öffnen, am besten in einer Kopie des Ordners. Für QField den Inhalt des Ordners als ZIP packen und importieren. Hier liegen die Bilder als Dateien bei, im echten Beispiel sind sie verlinkt.
