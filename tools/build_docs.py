#!/usr/bin/env python3
"""Erzeugt docs/format.html aus Schema, Obstartenliste und Beispiel.

Die Seite nie von Hand ändern: Texte stehen im Schema.
  python3 tools/build_docs.py           schreiben
  python3 tools/build_docs.py --check   nur prüfen, ob sie aktuell ist
  python3 tools/build_docs.py --site ORDNER   schlichte Webseite samt Dateien schreiben
"""
import json
import pathlib
import shutil
import sys
from html import escape as h

import html_format

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/format.html"


def load(p):
    return json.loads((ROOT / p).read_text("utf-8"))


def js(v):
    return h(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))


def typ(f):
    if "const" in f:
        return "fester Wert"
    if "enum" in f:
        return "Text, Auswahl"
    if f.get("type") == "array":
        m = (f.get("items") or {}).get("pattern", "")
        return "Liste von URIs" if m.startswith("^(https?") else "Liste von IDs" if m else "Liste"
    if f.get("pattern", "").startswith("^(https?://\\S+|"):
        return "Webadresse oder relativer Pfad"
    if f.get("pattern", "").startswith("^(https?"):
        return "URI"
    if f.get("pattern", "").startswith(r"^\d{4}"):
        return "Zeitpunkt"
    return {"string": "Text", "integer": "Ganzzahl", "number": "Zahl",
            "object": "Objekt"}.get(f.get("type"), "Objekt")


def grenzen(f):
    t = []
    if "minimum" in f:
        t.append(f"ab {f['minimum']}")
    if "maximum" in f:
        t.append(f"bis {f['maximum']}")
    i = f.get("items") or {}
    if "maxItems" in f and "maxLength" in i:
        t.append(f"höchstens {f['maxItems']} Einträge mit je {i['maxLength']} Zeichen")
    if "maxLength" in f:
        t.append(f"höchstens {f['maxLength']} Zeichen")
    return ", ".join(t)


def huelle(o):
    rows = "".join(
        f"<tr><th><code>{h(k)}</code></th><td>{typ(f)}</td>"
        f"<td>{h(f.get('description', ''))}"
        + (f" <code>{js(f['const'])}</code>" if "const" in f else "")
        + "</td></tr>" for k, f in o["properties"].items() if "description" in f)
    return f"<table>{rows}</table>"


def feld(k, f, pflicht, vor=""):
    p = f"<article id='feld-{vor}{h(k)}'><h3><code>{h(k)}</code> <span class='{'pf' if pflicht else 'op'}'>{'Pflicht' if pflicht else 'optional'}</span></h3>"
    g = grenzen(f)
    p += f"<p class='mut'>{typ(f)}{', ' + g if g else ''}</p><p>{h(f['description'])}</p>"
    if "enum" in f:
        w = f.get("x-werte", {})
        if w:
            p += "<dl>" + "".join(f"<dt><code>{h(e)}</code></dt><dd>{h(w.get(e, ''))}</dd>" for e in f["enum"]) + "</dl>"
        else:
            p += "<p>Erlaubte Werte: " + ", ".join(h(e) for e in f["enum"]) + ". Näheres unter <a href='#obstarten'>Obstarten</a>.</p>"
    for e in f.get("examples", []):
        p += f"<p>Beispiel: <code>{js(e)}</code></p>"
    if "x-entsprechung" in f:
        p += "<p class='mut'>" + "<br>".join(f"<b>{h(a)}:</b> {h(b)}" for a, b in f["x-entsprechung"].items()) + "</p>"
    return p + "</article>"


CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#111a13);--ink:light-dark(#18231a,#e9f0e6);--mut:light-dark(#4d5c50,#a9b8aa);--top:light-dark(#1f4d2b,#17361f);--soft:light-dark(#edf4e6,#1a281d);--line:light-dark(#c7d5c2,#35483a);--red:light-dark(#b3261e,#ff8d80)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 "Source Sans 3",system-ui,sans-serif;overflow-x:clip}
header,section{padding:clamp(26px,4vw,52px) max(5vw,16px)}header>*,section>*{max-width:1080px;margin-inline:auto}header{background:var(--top);color:#fff}.soft{background:var(--soft)}
h1,h2,h3{font-family:Bitter,Georgia,serif;line-height:1.15}h1{font-size:clamp(30px,4.5vw,48px);margin-block:0 14px}h2{font-size:clamp(24px,3vw,32px);margin-block:0 14px}h3{font-size:20px;margin:0}
h3 code{font-weight:700}h3 span{font:600 15px "Source Sans 3",sans-serif;margin-left:8px}.pf{color:var(--red)}.op,.mut{color:var(--mut)}.mut{font-size:15.5px}
a{color:inherit}code{font-size:.9em;overflow-wrap:anywhere}article{padding-block:20px;border-top:1px solid var(--line)}article p{margin:8px 0;max-width:46em}li{margin-block:6px;max-width:46em}
dl{display:grid;grid-template-columns:auto 1fr;gap:4px 18px;margin:10px 0}dd{margin:0}
table{width:100%;border-collapse:collapse;font-size:16px}th,td{text-align:left;vertical-align:top;padding:9px 12px 9px 0;border-bottom:1px solid var(--line)}
pre{overflow-x:auto;background:var(--soft);padding:16px;font-size:14px;line-height:1.45}.liste{columns:2 240px}.liste a{display:inline-block;padding-block:5px}
@media(max-width:600px){table,tbody{display:block}thead{display:none}tr{display:block;padding-block:10px;border-bottom:1px solid var(--line)}th,td{display:block;border:0;padding:2px 0}}"""


CSS_ENTWURF = """.entwurf{background:#ffd400;color:#000;border:4px solid #b00000;padding:1rem;font:600 1.1rem/1.4 system-ui,sans-serif}.entwurf strong{display:block;font-size:2rem;letter-spacing:.12em;color:#b00000}"""

KOPF = """<meta name="claude:search" content="Technische Dokumentation eines Austauschformats für Obstbäume auf Basis von GeoJSON. Man schlägt Felder, erlaubte Werte, Obstarten mit Kennungen und ein vollständiges Beispiel nach. Schema-Referenz in Grün, aus einem JSON-Schema erzeugt.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bitter:wght@600;700&family=Source+Sans+3:wght@400;600;700&display=swap">"""

# Webseite: ohne fremde Schriften, Skripte oder Bilder
CSS_SCHLICHT = """:root{color-scheme:light dark}
body{max-width:46rem;margin:2rem auto;padding:0 1rem;font:1rem/1.55 system-ui,sans-serif}
h1,h2,h3{line-height:1.25}h2{margin-top:2.5rem}h3{margin-top:2rem}h3 span{font-size:.85rem;font-weight:400}
code{overflow-wrap:anywhere}pre{overflow-x:auto;font-size:.85rem}.mut{font-size:.9rem}
table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:.4rem .8rem .4rem 0;border-bottom:1px solid #8886}
dt{font-weight:600}dd{margin:0 0 .4rem}
@media(max-width:600px){table,tbody,tr,th,td{display:block}thead{display:none}th,td{border:0;padding:.1rem 0}tr{padding:.6rem 0;border-bottom:1px solid #8886}}"""

DATEIEN = {"schema/obstbaum-kern.schema.json": "JSON-Schema",
           "schema/obstbaum-beobachtungen.schema.json": "Schema Beobachtungen",
           "schema/obstbaum-fotos.schema.json": "Schema Fotos",
           "data/obstarten.json": "Liste der Obstarten",
           "examples/synthetisch/einfach-SYNTHETISCH.geojson": "einfaches Beispiel (synthetisch)",
           "examples/synthetisch/komplex-SYNTHETISCH.geojson": "komplexes Beispiel (synthetisch)"}
REPO = "https://github.com/mdornseif/obstbaum-interob"



def merkmale(regeln):
    """Tabelle der vereinbarten Merkmale aus den if/then-Regeln."""
    z = ""
    for r in regeln:
        m, d = r["if"]["properties"]["merkmal"]["const"], r["then"]
        w = [f"<code>{h(k)}</code>: " + ", ".join(h(x) for x in f.get("enum", [f.get("const")]))
             for k, f in d["properties"].items() if "enum" in f or "const" in f]
        z += f"<tr><th><code>{h(m)}</code></th><td>{', '.join(f'<code>{h(k)}</code>' for k in d['required'])}</td><td>{'<br>'.join(w)}</td></tr>"
    return f"<table><thead><tr><th>Merkmal</th><th>Zusätzlich Pflicht</th><th>Erlaubte Werte</th></tr></thead><tbody>{z}</tbody></table>"


def verlauf():
    t = f"""<section class="soft" id="verlauf"><h2>Verlauf</h2><p>Der Kern sagt, was ein Baum ist. Der Verlauf sagt, was an ihm wann beobachtet wurde.
Er steht in eigenen Dateien neben den Bäumen: <code>baeume.geojson</code>, <code>beobachtungen.geojson</code>, <code>fotos.geojson</code> und der Ordner <code>fotos/</code>, zusammen als ZIP.
Alle Dateien sind flache Tabellen und über URIs verbunden. Wer nur Bäume braucht, liest nur die erste.</p>
<p>Ein Beispiel mit echten Daten ist die <a href="{REPO}/tree/main/examples/echt/aggerbogen">Streuobstwiese der Naturschule Aggerbogen</a>, auch als fertiges Projekt für QGIS und QField.</p></section>"""
    for n in ("beobachtungen", "fotos"):
        s = load(f"schema/obstbaum-{n}.schema.json")
        a, bsp = s["$defs"]["angaben"], load(f"examples/synthetisch/verlauf-SYNTHETISCH/{n}.geojson")["features"][0]
        bsp["properties"].pop("synthetisch")
        pf = set(a["required"])
        t += f"<section id='{n}'><h2>{n.capitalize()}</h2><p>{h(s['description'])}</p><p>{h(a['description'])}</p>"
        t += f"<p>Beispiel für einen Eintrag (synthetisch):</p><pre>{h(json.dumps(bsp, ensure_ascii=False, indent=2))}</pre>"
        if "allOf" in a:
            t += "<h3>Vereinbarte Merkmale</h3>" + merkmale(a["allOf"]) + "<p>Jede Beobachtung hat <code>wert</code> oder <code>stufe</code> oder beides.</p>"
        t += "".join(feld(k, f, k in pf, n + "-") for k, f in sorted(a["properties"].items(), key=lambda x: x[0] not in pf)) + "</section>"
    return t


def build(schlicht=False):
    s = load("schema/obstbaum-kern.schema.json")
    arten = load("data/obstarten.json")["obstarten"]
    einfach = (ROOT / "examples/synthetisch/einfach-SYNTHETISCH.geojson").read_text("utf-8")
    komplex = (ROOT / "examples/synthetisch/komplex-SYNTHETISCH.geojson").read_text("utf-8")
    baum, ang = s["$defs"]["baum"], s["$defs"]["angaben"]
    pf = set(ang["required"])
    keys = sorted(ang["properties"], key=lambda k: k not in pf)
    fehlt = [k for k in keys if not ang["properties"][k].get("description")]
    if fehlt:
        sys.exit(f"Ohne Beschreibung im Schema: {fehlt}")

    def link(u):
        k, i = u.split(":", 1)
        return f"<a href='{h(s['x-verzeichnisse'][k]['adresse'].format(id=i), True)}'>{h(u)}</a>"

    verz = "".join(f"<tr><th><code>{h(k)}:</code></th><td>{h(x['name'])}</td><td>{h(x['beschreibung'])}</td><td><code>{h(x['adresse'])}</code></td></tr>"
                   for k, x in s["x-verzeichnisse"].items())

    art = "".join(
        f"<tr><th>{h(a['obstart'])}</th><td><i>{h(a['obstart_lat'])}</i>"
        + (f"<br><span class='mut'>auch {h(', '.join(a['lat_synonyme']))}</span>" if a["lat_synonyme"] else "")
        + f"</td><td>{h(', '.join(a['weitere_namen']))}</td><td>{'<br>'.join(map(link, a['obstart_ids']))}</td></tr>" for a in arten)
    if schlicht:
        kopf = f"<style>{CSS_SCHLICHT}{CSS_ENTWURF}</style>"
        dateien = "<p><a href='./'>Startseite: Problem und Vergleich der Programme</a></p><p>Dateien: " + ", ".join(
            f"<a href='{p.rsplit('/', 1)[-1]}'>{n}</a>" for p, n in DATEIEN.items()
        ) + f". <a href='{REPO}'>Quellen auf GitHub</a>.</p>"
    else:
        kopf, dateien = KOPF + f"\n<style>{CSS}{CSS_ENTWURF}</style>", ""
    return html_format.formatiere(f"""<!DOCTYPE html>
<!-- Automatisch erzeugt von tools/build_docs.py. Nicht von Hand ändern. -->
<html lang="de"><head><meta charset="utf-8"><title>{h(s['title'])}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
{kopf}</head><body>
<div class="entwurf" role="note"><strong>ENTWURF</strong> {h(s['x-stand'])}</div>
<header><h1>{h(s['title'])}</h1><p>{h(s['description'])}</p>{dateien}</header>
<section><h2>Einfaches Beispiel (synthetisch)</h2><p>Ein Baum, nur mit den Pflichtangaben. Die Bäume in beiden Beispielen sind erfunden.</p><pre>{h(einfach)}</pre></section>
<section><h2>Komplexes Beispiel (synthetisch)</h2><p>Drei Bäume: ein Apfelbaum mit allen Feldern, sein gerodeter Vorgänger und eine Zwetschge mit unbestimmter Sorte aus einer anderen App.</p><pre>{h(komplex)}</pre></section>
<section class="soft"><h2>Felder im Überblick</h2><p><b>Pflicht:</b> {', '.join(f"<a href='#feld-{k}'><code>{k}</code></a>" for k in keys if k in pf)}, dazu der Standort.</p>
<p><b>Optional:</b></p><div class="liste">{'<br>'.join(f"<a href='#feld-{k}'><code>{k}</code></a>" for k in keys if k not in pf)}</div></section>
<section><h2>Regeln</h2><ul>{''.join(f'<li>{h(r)}</li>' for r in s['x-regeln'])}</ul></section>
<section><h2>Aufbau der Datei</h2>{huelle(s)}<h2 style="margin-top:32px">Aufbau eines Baums</h2>{huelle(baum)}<h2 style="margin-top:32px">Standort</h2>{huelle(baum['properties']['geometry'])}</section>
<section><h2>{h(ang['title'])}</h2><p>{h(ang['description'])} Unter jedem Feld steht, was ihm in den Apps entspricht.</p>{''.join(feld(k, ang['properties'][k], k in pf) for k in keys)}</section>
<section class="soft" id="obstarten"><h2>Obstarten</h2><table><thead><tr><th>Name</th><th>Botanisch</th><th>Weitere Namen</th><th>Kennungen</th></tr></thead><tbody>{art}</tbody></table>
<p>Dazu kommen <code>Sonstige</code> für nicht aufgeführte Arten und <code>unbekannt</code>.</p></section>
{verlauf()}
<section class="soft" id="verzeichnisse"><h2>Verzeichnisse</h2><p>Eine ID besteht aus Kürzel und Nummer. Setzt man die Nummer in die Adresse ein, entsteht ein Link. Weitere Kürzel sind erlaubt und sollten hier ergänzt werden. Solange es keines gibt, geht auch die vollständige Webadresse.</p>
<table><thead><tr><th>Kürzel</th><th>Verzeichnis</th><th>Wofür</th><th>Adresse</th></tr></thead><tbody>{verz}</tbody></table></section>
<section class="soft"><h2>JSON-Schema</h2><details><summary>Vollständiges Schema des Kerns anzeigen</summary><pre>{h(json.dumps(s, ensure_ascii=False, indent=2))}</pre></details></section>
</body></html>
""")


def site(ziel):
    ziel.mkdir(parents=True, exist_ok=True)
    for n in ("index.html", "anpassungen.html", "tests.html"):  # von Hand geschrieben
        shutil.copy(ROOT / "docs" / n, ziel)
    shutil.copytree(ROOT / "docs/tests", ziel / "tests", dirs_exist_ok=True)  # Bildschirmfotos
    (ziel / "format.html").write_text(build(schlicht=True), "utf-8")
    for p in DATEIEN:
        shutil.copy(ROOT / p, ziel)
    print(f"Webseite geschrieben: {ziel}")


if __name__ == "__main__":
    if "--site" in sys.argv:
        if len(sys.argv) != 3:
            sys.exit("Aufruf: build_docs.py --site ORDNER")
        site(pathlib.Path(sys.argv[2]))
        sys.exit()
    doc = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text("utf-8") != doc:
            sys.exit("docs/format.html ist veraltet: python3 tools/build_docs.py ausführen")
        print("Dokumentation ist aktuell")
    else:
        OUT.write_text(doc, "utf-8")
        print(f"geschrieben: {OUT}")
