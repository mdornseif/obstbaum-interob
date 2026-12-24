# Offene Punkte

Aus der Durchsicht der Webseite am 23.12.2026. Erledigt sind dort die Punkte
1–3 (veraltetes Einstiegsbeispiel, Vitalität in treedoc, „Sorte vermutet“ in
den Tests), 5 (treedoc-Zuordnungen, jetzt nur noch GeoJSON und CSV) und von 12
die Kirsche: *Prunus subg. Cerasus* mit `wikidata:Q2946681`. GBIF und EPPO
haben kein Taxon für die Kirschen als Gruppe (GBIF: *Cerasus* nur Synonym von
*Prunus*; EPPO: unter *Cerasus* nur Synonyme einzelner Arten mit PRN-Codes).
Johannisbeere: ohne Kennungen der Gattung *Ribes* (die meint auch die
Stachelbeere), neu „Rote Johannisbeere“ (*Ribes rubrum*) und „Schwarze
Johannisbeere“ (*Ribes nigrum*) mit Wikidata, GBIF und EPPO.
Erledigt sind auch 13 (Beispiel-SHA-1 ist jetzt die echte Prüfsumme des
Beispielfotos) und 14 (`datei` heißt jetzt „Webadresse oder relativer Pfad“).

## Widersprüche zwischen den Seiten

- [ ] **Erhalternetzwerk fehlt im Formatentwurf.** Die Startseite vergleicht es
  überall, in den Entsprechungen der Formatseite kommt es bei keinem Feld vor.
  Mundraub steht dort, obwohl es keinen Export hat.

## Formatentwurf gegen seine eigenen Regeln

- [ ] **`pflanzjahr`:** Laut Regel keine geschätzten Jahre. Trotzdem zugeordnet:
  OSM `start_date` (kann `~1855` sein), treedoc `pflanzjahr` (ob geschätzt,
  steht nirgends), SEPP (bei Bäumen ohne Jahr steht das Eingabedatum drin, das
  würde `pflanzjahr: 2026`).
- [ ] **`geaendert` ist Pflicht, mit Uhrzeit und Zeitzone.** Baumbuch hat nur ein
  Tagesdatum, Mundraub nichts, beim Erhalternetzwerk ist nichts bekannt.
  treedoc liefert seit v1.233.0 (24.12.2026) `updated_at` in GeoJSON und CSV,
  aber nur als Tag (JJJJ-MM-TT). Ein Export müsste also eine
  Uhrzeit erfinden, was die Seite bei SEPP am Pflanzdatum bemängelt. Abgleich
  nach „später als“ ist bei Tagesgenauigkeit unscharf.
- [ ] **`status: gerodet`:** Baumbuch und SEPP kennen nur „abgestorben“, OSM
  löscht gerodete Bäume. Aus diesen Quellen kommt „gerodet“ nie an, gerodete
  Bäume können also wieder auftauchen.
- [ ] **`sorte_bestimmung: unbestimmt`:** Dann entfällt `sorte`, ein Feld für den
  Arbeitsnamen gibt es nicht. Arbeitsnamen gehen verloren. Für SEPP fehlt die
  Zuordnung der vier Statuswerte (Ersterfassung, Bonitur, verdacht, geprüft)
  auf die drei Stufen.
- [ ] **`uri` bei Mundraub:** Regel „bezeichnet genau einen Baum“, daneben steht
  „kann mehrere Bäume umfassen“. Nicht gelöst.
- [ ] **Abgleich bei fehlenden Feldern:** Neuerer Datensatz wird „übernommen“,
  fehlende Angaben werden „weggelassen“. Ob ein fehlendes Feld den alten Wert
  löscht oder stehen lässt, ist nicht geregelt.

## Kleinere Auffälligkeiten

- [ ] **Vitalitätstabelle:** In der Spalte „Jungbaum“ steht „erheblich
  beeinträchtigt“ bei −1 und −2. Der Hinweis „−2 gibt es zweimal“ betrifft
  ältere Bäume, die Tabelle zeigt dort nur einen Wert. Gegen die Quelle prüfen.
- [ ] **„Kern“ uneinheitlich:** Laut Einleitung gehören Fotos nicht zum Kern, die
  Regeln im Kern sprechen von „Baum und Foto“. Die Startseite nennt sechs
  Kernfelder, der Entwurf hat `uri`, `status`, `geaendert` als Pflicht.
- [ ] **Neutralität:** Angepasst hat sich bisher nur treedoc, und treedoc steht
  bei der Archivierung unter den drei besten. Offengelegt ist das („unser
  eigenes Programm“), könnte trotzdem als Werbung gelesen werden.
