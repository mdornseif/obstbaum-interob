#!/usr/bin/env python3
"""Rückt HTML menschenlesbar ein, ohne die Darstellung zu ändern (nur Standardbibliothek).

Aufruf: python3 tools/html_format.py docs/*.html

Umbrüche entstehen nur an Blockelementen und dort, wo schon Leerraum steht.
Der Inhalt von <pre>, <textarea> und <script> bleibt unberührt.
"""
import pathlib
import re
import sys

BREITE = 110
LEER = set("area base br col embed hr img input link meta source track wbr".split())
WOERTLICH = {"pre", "textarea", "script"}
BLOCK = WOERTLICH | set("""html head body title meta link style header footer main nav section article div
    h1 h2 h3 h4 h5 h6 p ul ol li dl dt dd table caption thead tbody tfoot tr th td
    details summary figure figcaption blockquote hr""".split())
TOKEN = re.compile(r"""<!--.*?-->|<![^>]*>|</?[a-zA-Z](?:"[^"]*"|'[^']*'|[^>"'])*>|[^<]+""", re.S)


def baum(html):
    """Knoten: [Öffnungstag, Name, Kinder]; Text und Kommentare sind Zeichenketten."""
    wurzel = ["", "", []]
    stapel, i = [wurzel], 0
    while i < len(html):
        m = TOKEN.match(html, i)
        if not m:
            raise ValueError(f"Kein gültiges HTML bei: {html[i:i + 60]!r}")
        t, i = m[0], m.end()
        n = re.match(r"</?([a-zA-Z][\w-]*)", t)
        if not n:
            stapel[-1][2].append(t)
        elif t.startswith("</"):
            if stapel[-1][1] != n[1].lower():
                raise ValueError(f"{t} schließt <{stapel[-1][1]}>")
            stapel.pop()
        else:
            k = [t, n[1].lower(), []]
            stapel[-1][2].append(k)
            if k[1] in WOERTLICH | {"style"}:
                ende = html.index(f"</{k[1]}>", i)
                k[2].append(html[i:ende])
                i = ende + len(k[1]) + 3
            elif k[1] not in LEER:
                stapel.append(k)
    if len(stapel) > 1:
        raise ValueError(f"<{stapel[-1][1]}> ist nicht geschlossen")
    return wurzel


def ist_block(k):
    return k[1] in BLOCK if isinstance(k, list) else k.startswith("<!")


def stuecke(knoten):
    """Zerlegt fortlaufenden Text in Teile; True heißt: Hier darf umbrochen werden."""
    for k in knoten:
        if isinstance(k, str):
            for x in re.split(r"([ \t\r\n]+)", k):
                if x:
                    yield True if x.isspace() else x
        elif ist_block(k):
            raise ValueError(f"Block {k[0]} in einem Textelement")
        else:
            yield k[0]
            yield from stuecke(k[2])
            if k[1] == "br":
                yield True
            elif k[1] not in LEER:
                yield f"</{k[1]}>"


def woerter(knoten):
    w = [""]
    for s in stuecke(knoten):
        if s is True:
            w.append("")
        else:
            w[-1] += s
    return [x for x in w if x]


def umbrechen(w, ein):
    zeilen, z = [], ein
    for x in w:
        if z != ein and len(z) + 1 + len(x) > BREITE:
            zeilen.append(z)
            z = ein
        z += x if z == ein else " " + x
    return zeilen + [z] if w else []


def css(text, ein):
    zeilen, tiefe = [], 0
    for x in re.findall(r"""(?:"[^"]*"|'[^']*'|[^{};"'])+|[{};]""", text):
        x = " ".join(x.split()) if x[0] not in "{};" else x
        if x == "}":
            tiefe -= 1
            zeilen.append(ein + "  " * tiefe + "}")
        elif x == "{":
            zeilen[-1] += " {"
            tiefe += 1
        elif x == ";":
            continue
        elif x:
            zeilen.append(ein + "  " * tiefe + x)
    # Erklärungen mit Strichpunkt abschließen, Auswahlausdrücke und Klammern nicht
    return [z if z.endswith(("{", "}")) else z + ";" for z in zeilen]


def zeilen(knoten, tiefe):
    ein, aus, lauf = "  " * tiefe, [], []

    def leeren():
        aus.extend(umbrechen(woerter(lauf), ein))
        lauf.clear()

    for k in knoten:
        if not ist_block(k):
            lauf.append(k)
            continue
        leeren()
        if isinstance(k, str):
            aus.append(ein + k)
            continue
        auf, name, kinder = k
        zu = "" if name in LEER else f"</{name}>"
        if name in WOERTLICH:
            aus.append(ein + auf + kinder[0] + zu)
        elif name == "style":
            aus += [ein + auf, *css(kinder[0], ein + "  "), ein + zu]
        elif any(map(ist_block, kinder)):
            innen = tiefe if name in ("html", "body", "head") else tiefe + 1
            aus += [ein + auf, *zeilen(kinder, innen), ein + zu]
        else:
            w = woerter(kinder)
            eine = ein + auf + " ".join(w) + zu
            if len(eine) <= BREITE or not w:
                aus.append(eine)
            else:
                aus += [ein + auf, *umbrechen(w, ein + "  "), ein + zu]
        if name in ("section", "header", "head") and tiefe == 0:
            aus.append("")
    leeren()
    return aus


def formatiere(html):
    return "\n".join(zeilen(baum(html)[2], 0)).replace("\n\n</", "\n</") + "\n"


if __name__ == "__main__":
    for n in sys.argv[1:]:
        p = pathlib.Path(n)
        alt = p.read_text("utf-8")
        neu = formatiere(alt)
        if neu != alt:
            p.write_text(neu, "utf-8")
            print(f"formatiert: {n}")
