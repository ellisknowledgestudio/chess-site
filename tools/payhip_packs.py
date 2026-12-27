"""Payhip links for translated chess packs. Same tool as the classroom site's tools/payhip_packs.py.

The rule (James, 24 Dec 2026): a translated page links to its pack on Payhip only when that
translated pack is live on Payhip and is not on TPT. English pages never link to Payhip,
even when the English pack is sold there.

Add a row to tools/payhip_packs.json for each translated pack on Payhip:

  {"page": "openings/ruy-lopez", "lang": "es", "payhip": "AbC12", "tpt": null, "live": true}

  page    the English page: its folder (openings/ruy-lopez, endgames), or the file name
          for a page that is not a folder (checkmate-academy.html)
  payhip  the code at the end of https://payhip.com/b/<code>
  tpt     the TPT product number, or null when the pack is not live on TPT
  live    false while the Payhip product is still hidden (a hidden product is a dead link)

Then run `python3 tools/i18n.py refresh`. It adds, updates or removes the link, and
`python3 tools/i18n.py check` fails if a page and the list disagree.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "payhip_packs.json")
START, END = "<!-- payhip-pack:start -->", "<!-- payhip-pack:end -->"
BLOCK_RE = re.compile(r"%s.*?%s\r?\n?" % (re.escape(START), re.escape(END)), re.S)
# Just above the page's footer, or at the end of the page if it has none.
SPOTS = (re.compile(r'[ \t]*<(?:footer|div) class="site-footer"'),
         re.compile(r"[ \t]*</main>"), re.compile(r"[ \t]*</body>"))
TEXT = {
    "es": "Consigue el paquete imprimible en español en Payhip →",
    "fr": "Obtenir le dossier d'exercices imprimable en français sur Payhip →",
    "el": "Βρείτε το εκτυπώσιμο πακέτο στα ελληνικά στο Payhip →",
    "de": "Das druckbare Übungspaket auf Deutsch bei Payhip ansehen →",
    "it": "Scopri il pacchetto stampabile in italiano su Payhip →",
    "pt": "Veja o pacote para imprimir em português na Payhip →",
}


def rows(path=DATA):
    with open(path, encoding="utf-8") as f:
        out = json.load(f)
    seen = set()
    for r in out:
        if set(r) != {"page", "lang", "payhip", "tpt", "live"}:
            raise ValueError("payhip_packs.json: wrong fields in %s" % r)
        key = (r["page"], r["lang"])
        if r["lang"] not in TEXT:
            raise ValueError("payhip_packs.json: %s is not a translation language (English never links to Payhip)" % (key,))
        if not re.fullmatch(r"\w{4,8}", r["payhip"]) or not (r["tpt"] is None or re.fullmatch(r"\d+", r["tpt"])):
            raise ValueError("payhip_packs.json: bad Payhip code or TPT number in %s" % (key,))
        if not isinstance(r["live"], bool):
            raise ValueError("payhip_packs.json: live must be true or false in %s" % (key,))
        if key in seen:
            raise ValueError("payhip_packs.json: %s is listed twice" % (key,))
        seen.add(key)
    return out


def links(data=None):
    """{(page, lang): Payhip code} for the packs that should be linked."""
    return {(r["page"], r["lang"]): r["payhip"] for r in (rows() if data is None else data)
            if r["live"] and r["tpt"] is None}


def page_key(en_rel):
    """openings/ruy-lopez/index.html -> openings/ruy-lopez; checkmate-academy.html stays as it is."""
    return en_rel[:-len("/index.html")] if en_rel.endswith("/index.html") else en_rel


def place(h, en_rel, lang, wanted):
    """The page with its Payhip link added, updated or removed."""
    eol = "\r\n" if "\r\n" in h else "\n"
    h = BLOCK_RE.sub("", h)
    code = wanted.get((page_key(en_rel), lang)) if lang else None
    if not code:
        return h
    block = (START + '<p class="ek-payhip" style="margin:28px 16px;text-align:center">'
             '<a href="https://payhip.com/b/%s" target="_blank" rel="noopener" style="display:inline-block;padding:11px 20px;'
             'border-radius:8px;background:#c9a24b;color:#171a13;font-weight:700;text-decoration:none">%s</a></p>' % (code, TEXT[lang]) + END + eol)
    for spot in SPOTS:
        m = spot.search(h)
        if m:
            return h[:m.start()] + block + h[m.start():]
    raise ValueError("%s (%s): nowhere to put the Payhip link" % (en_rel, lang))
