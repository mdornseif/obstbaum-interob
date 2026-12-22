#!/usr/bin/env python3
"""Höflicher HTTP-Abruf (nur Standardbibliothek).

- sequentiell, höchstens 1 Anfrage pro Sekunde und Host
- Exponential Backoff mit Jitter bei 429, 5xx, Timeout, Verbindungsfehler
  (2, 4, 8 ... höchstens 120 s; höchstens 6 Versuche)
- Retry-After wird voll respektiert; ist die Frist länger als MAX_WAIT,
  wird aufgegeben statt früher wiederzukommen
- robots.txt wird beachtet
- erkennbarer User-Agent
- Ergebnisse werden abgelegt, ein zweiter Aufruf fragt nicht erneut an

Aufruf: python3 -I politefetch.py ZIELORDNER URL [URL ...]
"""
import hashlib
import pathlib
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from email.utils import parsedate_to_datetime

UA = "obstbaum-interop-research/0.1 (polite sequential fetcher)"
MIN_INTERVAL, TRIES, MAX_WAIT = 1.0, 6, 900
_last, _robots = {}, {}


def _retry_after(v):
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        try:
            return max(0.0, parsedate_to_datetime(v).timestamp() - time.time())
        except (TypeError, ValueError):
            return None


def _pace(host):
    gap = time.monotonic() - _last.get(host, -MIN_INTERVAL)
    if gap < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - gap)


class _Redirect(urllib.request.HTTPRedirectHandler):
    """Weiterleitungen zählen als Anfrage und halten den Abstand ein."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = urllib.parse.urlsplit(newurl).netloc
        _last[urllib.parse.urlsplit(req.full_url).netloc] = time.monotonic()
        _pace(host)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(_Redirect)


def raw(url):
    """Rückgabe (status, endgültige URL, Content-Type, Inhalt)."""
    host = urllib.parse.urlsplit(url).netloc
    for i in range(TRIES):
        _pace(host)
        wait = None
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with _opener.open(req, timeout=60) as r:
                return r.status, r.url, r.headers.get("Content-Type", ""), r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                return e.code, url, e.headers.get("Content-Type", ""), e.read()
            err, wait = f"HTTP {e.code}", _retry_after(e.headers.get("Retry-After"))
            if wait is not None and wait > MAX_WAIT:
                raise RuntimeError(f"{url}: Retry-After {wait:.0f} s, aufgegeben")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = repr(e)
        finally:
            _last[host] = time.monotonic()
        if i == TRIES - 1:
            break
        own = min(120.0, 2.0 * 2 ** i) * (1 + random.random() * 0.3)
        delay = max(own, wait or 0)
        print(f"# {err}, neuer Versuch in {delay:.0f} s", file=sys.stderr, flush=True)
        time.sleep(delay)
    raise RuntimeError(f"{url}: nach {TRIES} Versuchen aufgegeben ({err})")


def allowed(url):
    p = urllib.parse.urlsplit(url)
    if p.netloc not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        status, _, ctype, body = raw(f"{p.scheme}://{p.netloc}/robots.txt")
        text = body.decode("utf-8", "replace")
        ok = status == 200 and "html" not in ctype
        rp.parse(text.splitlines() if ok else [])
        _robots[p.netloc] = rp
    return _robots[p.netloc].can_fetch(UA, url)


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for url in sys.argv[2:]:
        name = re.sub(r"[^A-Za-z0-9.]+", "_", url.split("://", 1)[1])[:90]
        f = out / f"{name}.{hashlib.sha1(url.encode()).hexdigest()[:6]}"
        if f.exists():
            print(f"CACHE {url} -> {f}")
            continue
        try:
            if not allowed(url):
                print(f"ROBOTS verbietet {url}")
                continue
            status, final, ctype, body = raw(url)
        except RuntimeError as e:
            print(f"FEHLER {e}")
            continue
        if status == 200:
            f.write_bytes(body)
        print(f"{status} {len(body)} {ctype} {final} -> {f}", flush=True)


if __name__ == "__main__":
    main()
