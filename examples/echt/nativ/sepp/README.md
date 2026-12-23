# Echte Exporte aus SEPP

Exportiert am 23.12.2026 aus dem Webportal mit einem normalen Konto. Die Dateien sind umbenannt, die GeoJSON-Dateien außerdem zur besseren Lesbarkeit eingerückt. Am Inhalt ist nichts geändert.

Der Standort und die 31 Bäume sind dieselben wie in `../treedoc/`. Wir haben sie vorher über die Formulare von SEPP eingetragen. Es sind also **echte Bäume, aber Testeinträge**, keine Erfassung vor Ort in SEPP.

| Datei | Inhalt | Koordinaten | Auswahlwerte |
|---|---|---|---|
| `standort.geojson`, `baeume.geojson` | Wiese mit Umriss, Bäume | ja, WGS84 | Nummern |
| `standort.csv`, `baeume.csv` | dieselben Datensätze | **fehlen** | Text |
| `baeume.kml` | Bäume | ja | Nummern |
| `baeume-shape.zip` | Bäume | ja | Nummern, Feldnamen auf zehn Zeichen gekürzt |
| `obstarten.csv` | Nummern und Namen der Obstarten | – | – |

- Die CSV-Dateien haben Semikolon als Trennzeichen und Windows-1252 statt UTF-8.
- Zusammenführen lassen sich die Dateien über `uuid` („Baum-UUID“ im CSV). `standort_uuid` („zum Standort“) führt zur Wiese.

Nicht alles darin hat jemand festgestellt:

- **Pflanzdatum:** Bekannt war nur das Jahr. SEPP verlangt einen Tag, deshalb steht der 1. Januar da. Bei den Bäumen 630, 695, 696 und 751 ist auch das Jahr unbekannt, dort steht der Tag der Eingabe.
- **Fruchtbehang, Pflanzsystem und Bodenzusatzstoffe** sind Vorgaben von SEPP.
- **Obstart „fehlende Obstart“** bei 420, 695 und 696: Sie war in treedoc nicht eingetragen.

Pflegeprotokolle, Bonituren und Fotos fehlen, weil es zu diesen Bäumen in SEPP keine gibt.
