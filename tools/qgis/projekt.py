"""Erzeugt zu einem GeoPackage das Projekt für QGIS und QField (läuft in QGIS-Python).

  docker build -t obstbaum-qgis tools/qgis
  docker run --rm -v "$PWD:/w" obstbaum-qgis python3 /w/tools/qgis/projekt.py /w/ORDNER [BILD.png]

Schreibt ORDNER/obstbaum.qgz und legt die Darstellung zusätzlich in obstbaum.gpkg ab.
"""
import json
import pathlib
import sqlite3
import sys

from qgis.core import (Qgis, QgsApplication, QgsAttributeEditorContainer, QgsAttributeEditorField, QgsAttributeEditorRelation,
                       QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsDefaultValue,
                       QgsEditFormConfig, QgsEditorWidgetSetup, QgsMapLayer, QgsMapRendererParallelJob, QgsMapSettings,
                       QgsMapThemeCollection, QgsMarkerSymbol, QgsPalLayerSettings, QgsProject, QgsProperty, QgsRasterLayer,
                       QgsReferencedRectangle, QgsRelation, QgsRendererCategory, QgsSingleSymbolRenderer, QgsSymbolLayer,
                       QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
                       QgsVectorLayerTemporalProperties)
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor, QFont

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = {t: json.loads((ROOT / f"schema/obstbaum-{s}.schema.json").read_text("utf-8"))["$defs"]["angaben"]["properties"]
          for t, s in {"baeume": "kern", "beobachtungen": "beobachtungen", "fotos": "fotos"}.items()}
FARBEN = {"Apfel": "#d7301f", "Birne": "#9dbb2f", "Quitte": "#e6c700", "Mispel": "#a6611a", "Walnuss": "#6b4a2b",
          "Süßkirsche": "#7a0032", "Sauerkirsche": "#b3003c", "Kirsche": "#96002c", "Pflaume": "#5b3a9b", "Zwetschge": "#3c3c96",
          "Mirabelle": "#f2a900", "Reneklode": "#7fae7f", "Speierling": "#c77c48", "Eberesche": "#f0592a"}
MERKMALE = {"vitalitaet": "Vitalität", "jahresphase": "Jahresphase", "fruchtbehang": "Fruchtbehang", "stammumfang": "Stammumfang",
            "hoehe": "Höhe", "bhd": "Brusthöhendurchmesser", "kronendurchmesser": "Kronendurchmesser", "stammlaenge": "Stammlänge",
            "kronenansatz": "Kronenansatz", "jahrestrieb": "Jahrestrieb", "ernte_liter": "Ernte (Liter)", "ernte_kilo": "Ernte (kg)",
            "totholzanteil": "Totholzanteil"}
EINHEITEN = {"stammumfang": "cm", "hoehe": "m", "bhd": "cm", "kronendurchmesser": "m", "stammlaenge": "m", "kronenansatz": "m",
             "jahrestrieb": "cm", "ernte_liter": "l", "ernte_kilo": "kg", "totholzanteil": "%"}
NAMEN = {"uri": "Kennung (URI)", "gleicher_baum": "Kennungen in anderen Apps", "vorgaenger": "Vorgänger", "baumnummer": "Baumnummer",
         "status": "Status", "geaendert": "Zuletzt geändert", "lage_genauigkeit_m": "Genauigkeit der Lage (m)", "obstart": "Obstart",
         "obstart_lat": "Botanischer Name", "obstart_ids": "Kennungen der Obstart", "sorte": "Sorte", "sorte_bestimmung": "Bestimmung der Sorte",
         "sorte_ids": "Kennungen der Sorte", "pflanzjahr": "Pflanzjahr", "stammform": "Stammform", "weitere_felder": "Weitere Felder",
         "baum": "Baum", "zeitpunkt": "Zeitpunkt (leer = jetzt)", "merkmal": "Merkmal", "wert": "Wert", "stufe": "Stufe in Worten",
         "einheit": "Einheit", "skala": "Skala", "methode": "Methode", "messhoehe_m": "Messhöhe (m)", "beobachter": "Beobachtet von",
         "fotos": "Belegfotos (URIs)", "ersetzt": "Ersetzt Beobachtung (URI)", "bemerkung": "Bemerkung", "datei": "Bild",
         "aufgenommen": "Aufgenommen", "motiv": "Motiv", "richtung_grad": "Blickrichtung (Grad)",
         "richtung_genauigkeit_grad": "Genauigkeit der Richtung (Grad)", "urheber": "Fotografiert von", "sha1": "SHA-1", "zeit_utc": "Zeit (UTC)"}
VERSTECKT = {"fid", "weitere_felder", "zeit_utc", "sha1"}
FEST = {"uri", "geaendert"}
FORM = {"baeume": [("Baum", ["baumnummer", "obstart", "sorte", "sorte_bestimmung", "pflanzjahr", "stammform", "status"]), ("Verlauf", "beobachtungen"),
                   ("Fotos", "fotos"), ("Technik", ["lage_genauigkeit_m", "obstart_lat", "geaendert", "uri", "vorgaenger", "gleicher_baum", "obstart_ids", "sorte_ids"])],
        "beobachtungen": [("Beobachtung", ["baum", "merkmal", "wert", "einheit", "skala", "stufe", "zeitpunkt", "bemerkung"]),
                          ("Technik", ["methode", "messhoehe_m", "beobachter", "ersetzt", "fotos", "uri"])],
        "fotos": [("Foto", ["datei", "motiv", "baum", "bemerkung"]),
                  ("Technik", ["aufgenommen", "urheber", "richtung_grad", "richtung_genauigkeit_grad", "lage_genauigkeit_m", "geaendert", "uri"])]}


def karte(d):
    return "map(" + ",".join(f"'{k}','{v}'" for k, v in d.items()) + ")"


def tag(feld):
    return f"if(length({feld})=4,{feld},format_date(to_date(left({feld},10)),'dd.MM.yyyy'))"


MERKMAL = f"coalesce(map_get({karte(MERKMALE)},merkmal),merkmal)"
BEOBACHTUNG = f"{MERKMAL} || ': ' || concat(replace(to_string(wert),'.',','), if(einheit is null,'',' '||einheit), if(wert is not null and stufe is not null,' – ',''), stufe)"
TITEL = {"baeume": "concat(baumnummer||' · ', coalesce(sorte,obstart), if(status='gerodet',' (gerodet)',''))",
         "beobachtungen": f"{BEOBACHTUNG} || ' · ' || coalesce({tag('zeitpunkt')},'')",
         "fotos": f"concat(coalesce(motiv,'Foto'), ' · '||{tag('aufgenommen')})"}


def formular(l, t, rel):
    c = l.editFormConfig()
    c.setLayout(Qgis.AttributeFormLayout.DragAndDrop)
    c.clearTabs()
    felder = l.fields()
    for name in felder.names():
        i = felder.indexOf(name)
        l.setFieldAlias(i, NAMEN.get(name, name))
        s = SCHEMA[t].get(name, {})
        if "enum" in s:
            w = QgsEditorWidgetSetup("ValueMap", {"map": [{e: e} for e in s["enum"]]})
        elif name == "merkmal":
            w = QgsEditorWidgetSetup("ValueMap", {"map": [{v: k} for k, v in MERKMALE.items()]})
        elif name == "baum":
            w = QgsEditorWidgetSetup("RelationReference", {"Relation": rel[t].id(), "AllowNULL": False, "ShowOpenFormButton": True, "OrderByValue": True})
        elif name == "datei":
            w = QgsEditorWidgetSetup("ExternalResource", {"DocumentViewer": 1, "RelativeStorage": 1, "StorageMode": 0, "FileWidget": True, "FileWidgetButton": True, "UseLink": True})
        elif name in VERSTECKT:
            w = QgsEditorWidgetSetup("Hidden", {})
        else:
            w = QgsEditorWidgetSetup("TextEdit", {"IsMultiline": name == "bemerkung"})
        l.setEditorWidgetSetup(i, w)
        c.setReadOnly(i, name in FEST)
    l.setDefaultValueDefinition(felder.indexOf("uri"), QgsDefaultValue("'urn:uuid:' || uuid('WithoutBraces')"))
    if t == "beobachtungen":
        l.setDefaultValueDefinition(felder.indexOf("einheit"), QgsDefaultValue(f"map_get({karte(EINHEITEN)},merkmal)", True))
    for name, inhalt in FORM[t]:
        tab = QgsAttributeEditorContainer(name, c.invisibleRootContainer())
        tab.setType(Qgis.AttributeEditorContainerType.Tab)
        if isinstance(inhalt, str):
            e = QgsAttributeEditorRelation(rel[inhalt], tab)
            e.setShowLabel(False)
            tab.addChildElement(e)
        else:
            for f in inhalt:
                tab.addChildElement(QgsAttributeEditorField(f, felder.indexOf(f), tab))
        c.addTab(tab)
    l.setEditFormConfig(c)
    l.setDisplayExpression(TITEL[t])


def punkt(farbe, form="circle", groesse=5):
    return QgsMarkerSymbol.createSimple({"name": form, "color": farbe, "size": str(groesse), "outline_color": "#ffffff", "outline_width": "0.6"})


def beschriften(l, ausdruck, massstab):
    f = QgsTextFormat()
    f.setFont(QFont("Noto Sans"))
    f.setSize(9)
    f.setColor(QColor("#1b1b1b"))
    b = QgsTextBufferSettings()
    b.setEnabled(True)
    b.setSize(1)
    b.setColor(QColor(255, 255, 255, 230))
    f.setBuffer(b)
    s = QgsPalLayerSettings()
    s.fieldName, s.isExpression = ausdruck, True
    s.setFormat(f)
    s.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint
    s.dist = 0.6
    s.offsetType = Qgis.LabelOffsetType.FromSymbolBounds
    s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
    s.scaleVisibility, s.minimumScale, s.maximumScale = True, massstab, 0
    l.setLabeling(QgsVectorLayerSimpleLabeling(s))
    l.setLabelsEnabled(True)


def main(ordner, bild=None):
    datei = ordner / "obstbaum.gpkg"
    p = QgsProject.instance()
    p.setCrs(QgsCoordinateReferenceSystem("EPSG:3857"))
    p.setTitle("Obstbäume" + (" (SYNTHETISCH)" if "SYNTHETISCH" in str(ordner) else ""))
    osm = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/%7Bz%7D/%7Bx%7D/%7By%7D.png&zmax=19&zmin=0&crs=EPSG3857", "OpenStreetMap", "wms")
    lay = {t: QgsVectorLayer(f"{datei}|layername={t}", n, "ogr") for t, n in
           {"verlauf_karte": "Verlauf auf der Karte", "fotos": "Fotos", "baeume": "Bäume", "beobachtungen": "Beobachtungen"}.items()}
    assert all(l.isValid() for l in lay.values()), "GeoPackage nicht lesbar"
    for l in (osm, lay["verlauf_karte"], lay["fotos"], lay["baeume"], lay["beobachtungen"]):
        p.addMapLayer(l, False)
    w = p.layerTreeRoot()
    for l in (lay["baeume"], lay["fotos"], lay["verlauf_karte"], lay["beobachtungen"], osm):
        w.addLayer(l)

    rel = {}
    for t, n in (("beobachtungen", "Verlauf"), ("fotos", "Fotos")):
        r = QgsRelation()
        r.setId(f"{t}_baum")
        r.setName(n)
        r.setReferencingLayer(lay[t].id())
        r.setReferencedLayer(lay["baeume"].id())
        r.addFieldPair("baum", "uri")
        assert r.isValid(), r.validationError()
        rel[t] = r
    p.relationManager().setRelations(list(rel.values()))
    for t in SCHEMA:
        formular(lay[t], t, rel)

    vorhanden = lay["baeume"].uniqueValues(lay["baeume"].fields().indexOf("obstart"))
    arten = sorted(set(FARBEN) | {x for x in vorhanden if x})
    kat = [QgsRendererCategory("gerodet", punkt("#8a8a8a", "cross2", 3.5), "gerodet")]
    kat[0].symbol().setColor(QColor("#6e6e6e"))
    kat[0].symbol().symbolLayer(0).setStrokeColor(QColor("#6e6e6e"))
    kat += [QgsRendererCategory(a, punkt(FARBEN.get(a, "#4f7f5f")), a) for a in arten] + [QgsRendererCategory(None, punkt("#4f7f5f"), "andere")]
    lay["baeume"].setRenderer(QgsCategorizedSymbolRenderer("if(status='gerodet','gerodet',obstart)", kat))
    beschriften(lay["baeume"], "if(status='gerodet','',concat(baumnummer, if(@map_scale<700 and baumnummer is not null and sorte is not null,'\\n',''),"
                " if(@map_scale<700, wordwrap(coalesce(sorte,if(baumnummer is null,obstart,null)),14), null)))", 3000)
    kamera = QgsMarkerSymbol.createSimple({"name": "filled_arrowhead", "color": "#1769aa", "size": "4", "outline_color": "#ffffff", "outline_width": "0.4"})
    # Die Pfeilspitze zeigt ohne Drehung nach rechts, 0 Grad ist aber Nord.
    kamera.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyAngle, QgsProperty.fromExpression("coalesce(richtung_grad,0)-90"))
    lay["fotos"].setRenderer(QgsSingleSymbolRenderer(kamera))
    lay["verlauf_karte"].setRenderer(QgsSingleSymbolRenderer(punkt("#f28e2b", groesse=7)))
    lay["verlauf_karte"].setDisplayExpression(BEOBACHTUNG)
    beschriften(lay["verlauf_karte"], f"{BEOBACHTUNG}", 700)
    lay["verlauf_karte"].setReadOnly(True)
    lay["verlauf_karte"].setFlags(lay["verlauf_karte"].flags() & ~QgsMapLayer.LayerFlag.Identifiable)
    z = lay["verlauf_karte"].temporalProperties()
    z.setIsActive(True)
    z.setMode(Qgis.VectorTemporalMode.FeatureDateTimeInstantFromField)
    z.setStartField("zeit_utc")
    z.setDurationUnits(QgsUnitTypes.TemporalDays)
    z.setFixedDuration(30)
    lay["fotos"].setCustomProperty("QFieldSync/attachment_naming", json.dumps({"datei": "'fotos/' || format_date(now(),'yyyyMMddHHmmsszzz') || '.{extension}'"}))

    for name, an in (("Verlauf", ["verlauf_karte"]), ("Bäume und Fotos", ["fotos", "baeume"]), ("Bäume", ["baeume"])):
        for t in ("verlauf_karte", "fotos", "baeume"):
            w.findLayer(lay[t].id()).setItemVisibilityChecked(t in an)
        p.mapThemeCollection().insert(name, QgsMapThemeCollection.createThemeFromCurrentState(w, __import__("qgis.core", fromlist=["x"]).QgsLayerTreeModel(w)))
    for n in w.findLayers():
        n.setExpanded(False)

    tr = QgsCoordinateTransform(lay["baeume"].crs(), p.crs(), p)
    lay["baeume"].updateExtents(True)
    r = tr.transformBoundingBox(lay["baeume"].extent())
    r.grow(max(r.width(), r.height(), 20) * 0.12)
    p.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(r, p.crs()))
    p.viewSettings().setPresetFullExtent(QgsReferencedRectangle(r, p.crs()))
    p.setFilePathStorage(Qgis.FilePathType.Relative)
    for l in lay.values():
        fehler = l.saveStyleToDatabase("Obstbaum", "Darstellung für QGIS und QField", True, "")
        assert not fehler, fehler
    assert p.write(str(ordner / "obstbaum.qgz"))

    if bild:
        for n, an in (("", ["baeume"]), ("-fotos", ["fotos", "baeume"]), ("-verlauf", ["verlauf_karte", "baeume"])):
            m = QgsMapSettings()
            m.setLayers([lay[t] for t in an])
            m.setDestinationCrs(p.crs())
            m.setExtent(r)
            m.setOutputSize(QSize(1000, 1100))
            m.setOutputDpi(180)
            m.setBackgroundColor(QColor("#e3edd6"))
            j = QgsMapRendererParallelJob(m)
            j.start()
            j.waitForFinished()
            j.renderedImage().save(str(bild).replace(".png", f"{n}.png"))
        for t in SCHEMA:
            for f in list(lay[t].getFeatures())[:3]:
                from qgis.core import QgsExpression, QgsExpressionContext, QgsExpressionContextUtils
                x = QgsExpression(TITEL[t])
                k = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(lay[t]))
                k.setFeature(f)
                print(t, "→", x.evaluate(k), x.evalErrorString())
    p.clear()


if __name__ == "__main__":
    app = QgsApplication([], True)
    app.initQgis()
    main(pathlib.Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None)
    app.exitQgis()
    # QGIS hinterlässt den WAL-Modus mit Nebendateien; für die Weitergabe soll es eine einzelne Datei sein.
    db = sqlite3.connect(pathlib.Path(sys.argv[1]) / "obstbaum.gpkg")
    print("Journal:", db.execute("PRAGMA journal_mode=DELETE").fetchone()[0])
    db.close()
