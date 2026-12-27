#!/usr/bin/env python3
"""Translations for the chess site (chess.ellisknowledgestudio.com).

The translated site mirrors the English one under a language folder:
  index.html                     -> es/index.html
  analysis-board.html            -> es/analysis-board.html
  openings/ruy-lopez/index.html  -> es/openings/ruy-lopez/index.html

Only the words are lifted out of a page (visible text, a few attributes and readable
strings in the page's own scripts). Code, chess moves and FENs are never touched.

  python3 tools/i18n.py plan [--budget 9000]      what to translate next (JSON)
  python3 tools/i18n.py extract <en page>         words to translate (JSON)
  python3 tools/i18n.py apply <en page> <lang> <translations.json>
  python3 tools/i18n.py refresh                   links, hreflang, language menu, sitemap
  python3 tools/i18n.py check                     must print "i18n OK"
  python3 tools/i18n.py status

See tools/I18N.md for the rules. Adapted from the classroom site's tools/i18n.py.
"""
import hashlib, html, json, os, posixpath, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://chess.ellisknowledgestudio.com"
# Order = the order languages are rolled out in. Add a language here to start it.
LANGS = [("es", "Español"), ("fr", "Français"), ("el", "Ελληνικά"),
         ("de", "Deutsch"), ("it", "Italiano"), ("pt", "Português")]
# Dutch (nl) and Polish (pl) dropped from the chess site, James 24 Dec 2026.
LANG_NAMES = dict(LANGS + [("en", "English")])
CODES = [c for c, _ in LANGS]
SKIP_DIRS = {".git", ".github", "tools", "docs", "node_modules"}
# English only: the AI Coach (it answers in English), James's UK coaching page, hidden notes.
EXCLUDE = ("coach/", "junior-coaching.html", "notes-")
FIRST = ["index.html", "openings/index.html", "middlegame/index.html", "checkmate-academy.html",
         "endgames/index.html", "openings-trainer.html", "analysis-board.html"]
BAR_START, BAR_END = "<!-- ELLIS-BAR:START -->", "<!-- ELLIS-BAR:END -->"
MENU_START, MENU_END = "<!-- LANG-MENU:START -->", "<!-- LANG-MENU:END -->"
SKIP_STARTS, SKIP_ENDS = (BAR_START, MENU_START), (BAR_END, MENU_END)
# Moves stay in English letters everywhere (the boards and trainers use them), so every
# translated page explains the letters once, in the language strip.
NOTATION = {
    "es": "Notación inglesa: K = rey, Q = dama, R = torre, B = alfil, N = caballo",
    "fr": "Notation anglaise : K = roi, Q = dame, R = tour, B = fou, N = cavalier",
    "el": "Αγγλική σημειογραφία: K = βασιλιάς, Q = βασίλισσα, R = πύργος, B = αξιωματικός, N = ίππος",
    "de": "Englische Notation: K = König, Q = Dame, R = Turm, B = Läufer, N = Springer",
    "it": "Notazione inglese: K = re, Q = donna, R = torre, B = alfiere, N = cavallo",
    "nl": "Engelse notatie: K = koning, Q = dame, R = toren, B = loper, N = paard",
    "pt": "Notação inglesa: K = rei, Q = dama, R = torre, B = bispo, N = cavalo",
    "pl": "Notacja angielska: K = król, Q = hetman, R = wieża, B = goniec, N = skoczek",
}


# ---------------------------------------------------------------- paths

def english_pages():
    out = []
    for dirpath, dirs, files in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT).replace(os.sep, "/")
        rel = "" if rel == "." else rel + "/"
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")
                         and not (rel == "" and d in CODES))
        out += [rel + f for f in sorted(files) if f.endswith(".html")]
    return [p for p in out if not p.startswith(EXCLUDE)]


def lang_rel(en_rel, lang):
    return lang + "/" + en_rel


def path_of(rel):
    return "/" + (rel[:-len("index.html")] if rel == "index.html" or rel.endswith("/index.html") else rel)


def url_of(rel):
    return SITE + path_of(rel)


def exists(rel):
    return os.path.isfile(os.path.join(ROOT, rel))


def versions(en_rel):
    return [("en", en_rel)] + [(c, lang_rel(en_rel, c)) for c in CODES if exists(lang_rel(en_rel, c))]


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()


def write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    open(p, "w", encoding="utf-8", newline="").write(text)


# ---------------------------------------------------------------- HTML tokens

TOK = re.compile(r"<!--.*?-->|<(script|style|pre|textarea)\b[^>]*>.*?</\1\s*>|<[!/a-zA-Z][^>]*>|[^<]+|<", re.S | re.I)
INLINE = {"a", "b", "strong", "i", "em", "span", "small", "sup", "sub", "mark", "abbr", "u", "s",
          "q", "cite", "dfn", "time", "bdi", "ins", "del"}
VOID_INLINE = {"br", "wbr", "img"}
ATOMIC = {"code", "kbd", "samp", "var"}
ATTRS = ("alt", "title", "placeholder", "aria-label")
META_TEXT = re.compile(r'^<meta\b(?=[^>]*\b(?:name|property)\s*=\s*"(?:description|og:title|og:description|twitter:title|twitter:description)")', re.I)
LETTERS = re.compile(r"[^\W\d_]{2}")
PH = re.compile(r"</?\d+/?>")


def tagname(t):
    m = re.match(r"</?\s*([a-zA-Z][\w-]*)", t)
    return m.group(1).lower() if m else ""


def tokens(src):
    out = []
    for m in TOK.finditer(src):
        t = m.group(0)
        if t.startswith("<!--"):
            k = "comment"
        elif m.group(1):
            k = "raw"
        elif t.startswith("<") and len(t) > 1:
            k = "tag"
        else:
            k = "text"
        out.append([k, t])
    return out


def esc_text(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\xa0", "&nbsp;")


def esc_attr(s):
    return esc_text(s).replace('"', "&quot;")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- JS strings

JS_CODE_BEFORE = re.compile(
    r"(getElementById|querySelector(All)?|getElementsBy\w+|classList\.\w+|addEventListener|removeEventListener|"
    r"setAttribute|getAttribute|removeAttribute|hasAttribute|createElement|createElementNS|matches|closest|"
    r"dispatchEvent|Event|getContext|setProperty|getPropertyValue|require|import|matchMedia|localStorage\.\w+|gtag|"
    r"indexOf|split|join|replace|match|test|toFixed|getItem|setItem|removeItem|postMessage)\s*\(\s*((['\"][^'\"]*['\"]|[\w.$]+)\s*,\s*)*$"
    r"|(className|id|type|href|src|rel|tagName|nodeName|cursor|display|position|font|color|background|fill|stroke|"
    r"fillStyle|strokeStyle|textAlign|textBaseline|lineCap|lineJoin|globalCompositeOperation|direction|mode|key|code)\s*[=:]\s*$"
    r"|\bcase\s*$|\btypeof\s+[\w.]+\s*[!=]==?\s*$|\.(key|code|type|which|tagName|nodeName|name|id|className|dataset\.\w+)\s*[!=]==?\s*$")
JS_STOP = {"true", "false", "null", "none", "auto", "block", "inline", "flex", "grid", "hidden", "visible", "absolute",
           "relative", "fixed", "center", "left", "right", "top", "bottom", "middle", "bold", "normal", "round",
           "butt", "square", "pointer", "default", "number", "string", "object", "function", "undefined", "click",
           "input", "change", "keydown", "keyup", "load", "resize", "scroll", "submit", "touchstart", "touchend",
           "mousedown", "mouseup", "mousemove", "pointerdown", "pointerup", "pointermove", "smooth", "polite",
           "assertive", "div", "span", "svg", "circle", "rect", "path", "line", "text", "polygon", "polyline",
           "ellipse", "button", "img", "canvas", "option", "li", "ul", "ol", "p", "td", "tr", "th", "on", "off",
           "active", "selected", "correct", "wrong", "show", "hide", "open", "disabled", "checked", "evenodd"}
REGEX_BEFORE = set("(,=:[!&|?{};+-*%<>~^")


def js_strings(code):
    """Yield (start, end, quote, raw) for every '...' or "..." string literal."""
    i, n = 0, len(code)
    last = ""     # last significant char
    lastword = ""
    while i < n:
        c = code[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "/" and i + 1 < n and code[i + 1] == "/":
            j = code.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and i + 1 < n and code[i + 1] == "*":
            j = code.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "'\"":
            j = i + 1
            while j < n and code[j] != c:
                if code[j] == "\\":
                    j += 1
                elif code[j] == "\n":
                    break
                j += 1
            yield i, j + 1, c, code[i + 1:j]
            i = j + 1
            last, lastword = c, ""
            continue
        if c == "`":
            j, depth = i + 1, 0
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == "`" and depth == 0:
                    break
                if code.startswith("${", j):
                    depth += 1
                elif code[j] == "}" and depth:
                    depth -= 1
                j += 1
            i = j + 1
            last, lastword = "`", ""
            continue
        if c == "/" and (last == "" or last in REGEX_BEFORE or lastword in ("return", "typeof", "case", "in", "of", "void", "delete", "throw")):
            j, cls = i + 1, False
            while j < n and code[j] != "\n":
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == "[":
                    cls = True
                elif code[j] == "]":
                    cls = False
                elif code[j] == "/" and not cls:
                    break
                j += 1
            i = j + 1
            while i < n and code[i].isalpha():
                i += 1
            last, lastword = "/", ""
            continue
        if c.isalnum() or c in "_$":
            j = i
            while j < n and (code[j].isalnum() or code[j] in "_$"):
                j += 1
            lastword = code[i:j]
            last = "a"
            i = j
            continue
        last, lastword = c, ""
        i += 1


def js_decode(raw):
    out, i = [], 0
    while i < len(raw):
        c = raw[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        nx = raw[i + 1:i + 2]
        if nx == "u" and re.match(r"[0-9a-fA-F]{4}", raw[i + 2:i + 6]):
            out.append(chr(int(raw[i + 2:i + 6], 16)))
            i += 6
        elif nx == "x" and re.match(r"[0-9a-fA-F]{2}", raw[i + 2:i + 4]):
            out.append(chr(int(raw[i + 2:i + 4], 16)))
            i += 4
        else:
            out.append({"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}.get(nx, nx))
            i += 2
    return "".join(out)


def js_encode(s, q):
    s = s.replace("\\", "\\\\").replace(q, "\\" + q).replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return s.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


_ATTR_VALUES = set()


SAN_TOKEN = r"(?:\d+\.(?:\.\.)?)?(?:\.\.\.)?(?:O-O(?:-O)?|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?)[+#]?[!?]{0,2}"
CHESS_ONLY = re.compile(r"(?:%s|1-0|0-1|1/2-1/2|\*|\d+\.+)(?:[\s,]+(?:%s|1-0|0-1|1/2-1/2|\*|\d+\.+))*" % (SAN_TOKEN, SAN_TOKEN))
FEN = re.compile(r"[1-8pnbrqkPNBRQK]+(?:/[1-8pnbrqkPNBRQK]+){7}(?:\s.*)?")


# Bare lowercase strings the pages use as keys, engine or tablebase values, or DOM names.
KEYS = set("""win draw loss hold promote bare busy gzip same tray snapback article table tbody thead screen copy cp
beginner club advanced all wins loses even pnbrqk""".split())
KEY_BEFORE = re.compile(r"\b(section|side|level|group|kind|status|strand|tab|view|theme|cat|category|state|result|cls|tone)\s*(?:[:=]|[!=]==?)\s*$")
BOOK_LINE = re.compile(r"[A-E]\d\d\|[^|]+\|[^|]+$")
PLURAL = re.compile(r"\?\s*(?:''|\"\")\s*:\s*$")


def is_chess(s):
    """True for a move, a list of moves or a FEN: never translated."""
    s = s.strip()
    return bool(CHESS_ONLY.fullmatch(s) or FEN.fullmatch(s))


# Words on screen that look like code to js_is_text (they match a class, id or key), by page.
# "*" = every page. Add to this list when a translated page still shows an English word.
SCREEN_WORDS = {
    "*": [" on "],
    "knights-tour.html": [" board"],
    "middlegame/pins/index.html": ["Absolute", "Relative"],
    "openings-trainer.html": [" due", " mastered", "Line "],
    "openings/index.html": ["Open ", "guide", "Show ", "all guides"],
}
_PAGE = ""


def js_is_text(s, before, after):
    if (s in SCREEN_WORDS.get(_PAGE, ()) or s in SCREEN_WORDS.get("*", ())) \
            and not re.search(r"(className\s*\+?=|indexOf\(|classList\.\w+\()\s*$", before):
        return True
    if is_chess(s):
        return False
    if re.fullmatch(r"\S+\.(wasm|gz|bin)", s) or re.fullmatch(r"[\w.-]+/[\w./-]*", s) and s == s.lower():
        return False                                   # file or folder path
    if re.search(r"<[a-zA-Z][^>]*$", s) and not LETTERS.search(re.sub(r"<[^>]*>|<[a-zA-Z][^>]*$", "", s)) \
            or re.fullmatch(r"[^<>]*\"[^<>]*>\s*", s):
        return False                                   # half a tag, joined up by the script
    toks = s.split()
    if s in KEYS or re.fullmatch(r"[pnbrqk]{2,5}", s) or re.fullmatch(r"[a-z][a-z-]*-", s) or s.startswith(("[", '"]')) \
            or re.fullmatch(r'"\s*(data-[\w-]+|aria-label)="', s.strip()) or re.search(r"^\S*\.bin\.gz$", s):
        return False
    if toks and s == s.lower() and all(x in _ATTR_VALUES for x in toks):
        return False                                   # a list of class names
    if re.fullmatch(r"[a-z][\w-]*", s.strip()) and KEY_BEFORE.search(before.rstrip()):
        return False                                   # data keys such as level: 'club'
    if s.strip() in _ATTR_VALUES:
        return False                                   # matches an id/class/data-/value in the page: a key
    if re.fullmatch(r"\s*(&\w+;|&#\d+;)\s*", s) or s.lstrip().startswith("[") and "=" in s:
        return False                                   # entity map or CSS selector
    t = re.sub(r"<[^>]*>", " ", s)
    if not LETTERS.search(t):
        return False
    # ". Your move." and "...h6, challenging the bishop" are sentences; "./x", "#id" and ".cls" are not
    if re.search(r"https?://|^[./#](?!\s+[A-Za-z(\d]|\.\.\S+ [a-z]|\.\.\S+, [a-z])|\.(html|png|jpe?g|svg|js|css|mp3|mp4|webp|json)\b", s):
        return False
    if re.search(r"[;{}]|\b(px|rgba?|hsla?)\(|^\s*-?\d", s) and not re.search(r"[.!?]\s*$", t):
        if re.search(r":\s*[^ ]+;|[{}]|\brgba?\(|\d(px|em|rem|%)\b", s):
            return False
    b = before.rstrip()
    a = after.lstrip()
    if JS_CODE_BEFORE.search(b):
        return False
    if re.search(r"\$\(\s*[\w.]+\s*\+$", b):
        return False                                   # an id built from pieces: $(px + "Text")
    if a.startswith(":") and (b.endswith("{") or b.endswith(",")):
        return False                                   # object key
    if re.fullmatch(r"[a-z0-9]+([_-][a-z0-9]+)+", s) or re.fullmatch(r"[a-z]+[A-Z]\w*", s):
        return False                                   # snake/kebab/camel identifiers
    if s.strip() in JS_STOP or s.isupper() and s.lower() in JS_STOP and s not in ("ON", "OFF"):
        return False                                   # "show" is a key; "Show " and "ON" are words on screen
    if re.fullmatch(r"[a-z]+( [a-z-]+)*", s):
        if not re.search(r"[\[,(:?]$|\+$|return$", b):
            return False                               # bare lowercase words outside data
        if re.search(r"class(Name|List)|\.id\s*=|setAttribute\(|\.style\b|createElement", b[-70:]):
            return False                               # very likely a class name or id
    return True


# ---------------------------------------------------------------- the one walker

def placeholderise(pieces):
    """pieces: list of ('t', text) or ('g', tagtext). Return (unit text, {num: tag})."""
    out, mp, stack, n = [], {}, [], 0
    for kind, s in pieces:
        if kind == "t":
            out.append(s)
            continue
        name = tagname(s)
        if s.startswith("</"):
            k = None
            for idx in range(len(stack) - 1, -1, -1):
                if stack[idx][0] == name:
                    k = stack.pop(idx)[1]
                    break
            if k is None:
                n += 1
                k = n
            out.append("</%d>" % k)
            mp["</%d>" % k] = s
        elif name in VOID_INLINE or name in ATOMIC or s.endswith("/>"):
            n += 1
            out.append("<%d/>" % n)
            mp["<%d/>" % n] = s
        else:
            n += 1
            stack.append((name, n))
            out.append("<%d>" % n)
            mp["<%d>" % n] = s
    return "".join(out), mp


def unplaceholderise(text, mp, escape):
    out, pos = [], 0
    for m in PH.finditer(text):
        out.append(escape(text[pos:m.start()]))
        out.append(mp.get(m.group(0), ""))
        pos = m.end()
    out.append(escape(text[pos:]))
    return "".join(out)


def trim_run(pieces):
    """Indexes (a, b) of the part of a run worth translating: no whitespace, <br> or
    a single wrapping tag pair at the edges."""
    a, b = 0, len(pieces)
    ws = lambda p: p[0] == "t" and not p[1].strip()
    while True:
        while a < b and ws(pieces[a]):
            a += 1
        while b > a and ws(pieces[b - 1]):
            b -= 1
        if a < b and pieces[a][0] == "g" and tagname(pieces[a][1]) in ("br", "wbr"):
            a += 1
            continue
        if b > a and pieces[b - 1][0] == "g" and tagname(pieces[b - 1][1]) in ("br", "wbr"):
            b -= 1
            continue
        if b - a >= 2 and pieces[a][0] == "g" and pieces[b - 1][0] == "g":
            o, c = pieces[a][1], pieces[b - 1][1]
            name = tagname(o)
            if not o.startswith("</") and c.startswith("</") and tagname(c) == name and name not in ATOMIC:
                depth, ok = 0, True
                for k in range(a, b):
                    if pieces[k][0] == "g" and tagname(pieces[k][1]) == name:
                        depth += -1 if pieces[k][1].startswith("</") else 1
                        if depth == 0 and k != b - 1:
                            ok = False
                            break
                if ok:
                    a += 1
                    b -= 1
                    continue
        return a, b


def walk(src, fn):
    """Rebuild src, calling fn(key, kind, ctx) for each translatable unit.
    fn returns the translation or None (keep the original bytes)."""
    toks = tokens(src)
    in_nav = False
    global _ATTR_VALUES
    _ATTR_VALUES = set()
    for t in toks:
        if t[0] == "tag":
            for name, v in re.findall(r'\s([\w:-]+)\s*=\s*"([^"]*)"', t[1]):
                if name.lower() not in ATTRS and name.lower() not in ("content", "href", "src", "style"):
                    _ATTR_VALUES.add(v.strip())
                    _ATTR_VALUES.update(v.split())

    # class names in the page's own CSS are keys too
    for t in toks:
        if t[0] == "raw" and t[1][:6].lower() == "<style":
            _ATTR_VALUES.update(x for x in re.findall(r"\.([a-z][\w-]*)", re.sub(r"url\([^)]*\)", "", t[1])))

    def unit(key, kind, ctx=""):
        return fn(key, kind, ctx) if key else None

    # attributes inside tags
    for t in toks:
        if t[0] == "comment":
            if any(x in t[1] for x in SKIP_STARTS):
                in_nav = True
            if any(x in t[1] for x in SKIP_ENDS):
                in_nav = False
            continue
        if in_nav or t[0] != "tag" or t[1].startswith("</"):
            continue
        tag = t[1]
        names = list(ATTRS) + (["content"] if META_TEXT.match(tag) else [])

        def rep(m):
            val = html.unescape(m.group(3))
            key = norm(val)
            if not LETTERS.search(key):
                return m.group(0)
            tr = unit(key, "attr")
            return m.group(0) if tr is None else '%s%s="%s"' % (m.group(1), m.group(2), esc_attr(tr))
        t[1] = re.sub(r'(\s)(%s)\s*=\s*"([^"]*)"' % "|".join(names), rep, tag)

    out, i, in_nav, skip_depth = [], 0, False, 0
    n = len(toks)
    while i < n:
        k, s = toks[i]
        if k == "comment":
            if any(x in s for x in SKIP_STARTS):
                in_nav = True
            if any(x in s for x in SKIP_ENDS):
                in_nav = False
            out.append(s)
            i += 1
            continue
        if in_nav:
            out.append(s)
            i += 1
            continue
        if k == "raw":
            out.append(do_raw(s, unit))
            i += 1
            continue
        if k == "tag" and not (tagname(s) in INLINE or tagname(s) in VOID_INLINE or tagname(s) in ATOMIC) or k == "tag" and tagname(s) in ("title",):
            out.append(s)
            i += 1
            continue
        # collect an inline run
        pieces, j = [], i
        while j < n:
            kk, ss = toks[j]
            if kk == "text":
                pieces.append(("t", ss))
                j += 1
            elif kk == "tag" and tagname(ss) in ATOMIC and not ss.startswith("</"):
                name, depth, e = tagname(ss), 0, j
                while e < n:
                    if toks[e][0] == "tag" and tagname(toks[e][1]) == name:
                        depth += -1 if toks[e][1].startswith("</") else (0 if toks[e][1].endswith("/>") else 1)
                        if depth <= 0:
                            break
                    e += 1
                pieces.append(("g", "".join(x[1] for x in toks[j:e + 1])))
                j = e + 1
            elif kk == "tag" and (tagname(ss) in INLINE or tagname(ss) in VOID_INLINE):
                pieces.append(("g", ss))
                j += 1
            else:
                break
        if j == i:      # lone tag that couldn't start a run
            out.append(s)
            i += 1
            continue
        orig = "".join(p[1] for p in pieces)
        a, b = trim_run(pieces)
        core = pieces[a:b]
        text_only = "".join(p[1] for p in core if p[0] == "t")
        if not core or not LETTERS.search(html.unescape(text_only)) or is_chess(html.unescape(text_only)):
            out.append(orig)
            i = j
            continue
        lead = "".join(p[1] for p in pieces[:a])
        trail = "".join(p[1] for p in pieces[b:])
        core_pieces = [(kk, html.unescape(ss) if kk == "t" else ss) for kk, ss in core]
        if core_pieces[0][0] == "t":
            raw0 = core[0][1]
            lead += raw0[:len(raw0) - len(raw0.lstrip())]
            core_pieces[0] = ("t", core_pieces[0][1].lstrip())
        if core_pieces[-1][0] == "t":
            raw1 = core[-1][1]
            trail = raw1[len(raw1.rstrip()):] + trail
            core_pieces[-1] = ("t", core_pieces[-1][1].rstrip())
        utext, mp = placeholderise(core_pieces)
        key = norm(utext)
        tr = unit(key, "html")
        if tr is None:
            out.append(orig)
        else:
            out.append(lead + unplaceholderise(tr, mp, esc_text) + trail)
        i = j
    return "".join(out)


def do_raw(s, unit):
    m = re.match(r"(<script\b([^>]*)>)(.*)(</script\s*>)$", s, re.S | re.I)
    if not m:
        return s          # style, pre, textarea: untouched
    attrs = m.group(2)
    if re.search(r"\bsrc\s*=", attrs) or "googletagmanager" in s or "gtag(" in m.group(3)[:200]:
        return s
    typ = re.search(r'type\s*=\s*"([^"]+)"', attrs)
    if typ and typ.group(1).lower() not in ("text/javascript", "application/javascript", "module", "application/ld+json"):
        return s
    code = m.group(3)
    ld = bool(typ and "ld+json" in typ.group(1).lower())
    out, pos = [], 0
    for a, b, q, raw in js_strings(code):
        val = js_decode(raw)
        if ld:
            if not re.search(r'"(name|description|headline|text|alternateName|abstract)"\s*:\s*$', code[max(0, a - 40):a]):
                continue
        elif BOOK_LINE.match(val):
            # openings hub: "ECO|Name|moves" -> "ECO|Translated name|moves|Name" (the page matches guides by the English name)
            eco, name, mv = val.split("|")[:3]
            tr = unit(name, "js", "opening name")
            if tr is not None:
                out.append(code[pos:a] + q + js_encode("|".join([eco, tr.replace("|", "/"), mv, name]), q) + q)
                pos = b
            continue
        elif re.search(r"\b(families|names)\s*:\s*\[[^\]]*$", code[max(0, a - 200):a]):
            continue                                   # English opening names used for matching
        elif val == "s" and PLURAL.search(code[max(0, a - 12):a]):
            tr = unit("s", "js", norm(code[max(0, a - 70):a] + "«»" + code[b:b + 15]))    # plural ending
            if tr is not None:
                out.append(code[pos:a] + q + js_encode(tr, q) + q)
                pos = b
            continue
        elif not js_is_text(val, code[max(0, a - 80):a], code[b:b + 20]):
            continue
        lead = val[:len(val) - len(val.lstrip())]
        trail = val[len(val.rstrip()):]
        core = val.strip()
        if "<" in core and re.search(r"<[a-zA-Z/][^>]*>", core):
            parts = re.split(r"(<[a-zA-Z/][^>]*>)", core)
            pieces = [("g" if p.startswith("<") and re.match(r"<[a-zA-Z/]", p) else "t", p) for p in parts if p]
            utext, mp = placeholderise(pieces)
        else:
            utext, mp = core, {}
        if not LETTERS.search(PH.sub(" ", utext)):
            continue
        ctx = ""
        if len(utext.split()) <= 3:
            ctx = norm(code[max(0, a - 50):a] + "«»" + code[b:b + 25])
        tr = unit(utext, "js", ctx)
        if tr is None:
            continue
        new = lead + unplaceholderise(tr, mp, lambda x: x) + trail
        out.append(code[pos:a])
        out.append(q + js_encode(new, q) + q)
        pos = b
    out.append(code[pos:])
    return m.group(1) + "".join(out) + m.group(4)


# ---------------------------------------------------------------- links

def page_at(path):
    """Site path (no leading slash) -> English page rel, or None."""
    first = path.split("/")[0]
    if first in CODES:
        path = path[len(first) + 1:]
    if path == "" or path.endswith("/"):
        path += "index.html"
    return path if path.endswith(".html") and exists(path) else None


def resolve(value, base):
    """A relative or site-absolute URL in an English page at folder base -> 'path' or None."""
    if not value or re.match(r"[a-zA-Z][\w+.-]*:|//|[#?{$]", value) or re.search(r"[\s<>\"'+]", value):
        return None
    p = value.lstrip("/") if value.startswith("/") else posixpath.normpath(posixpath.join(base, value))
    p = "" if p == "." else p
    if value.endswith("/") and p and not p.endswith("/"):
        p += "/"
    return None if p.startswith("..") else p


def localise(value, base, lang):
    """New value for a link or file path in a translated page, or None to leave it alone."""
    m = re.match(r"([^?#]*)([?#].*)?$", value, re.S)
    p, extra = resolve(m.group(1), base), m.group(2) or ""
    if p is None:
        return None
    en = page_at(p)
    if en:
        t = lang_rel(en, lang)
        return path_of(t if exists(t) else en) + extra
    if exists(p) or (p.endswith("/") and os.path.isdir(os.path.join(ROOT, p))):
        return "/" + p + extra
    return None


LINK_ATTR = re.compile(r'(\s(?:href|src|action|data-src)=)(["\'])([^"\']*)\2')
PATHISH = re.compile(r"/?[\w.-]+(?:/[\w.-]*)*(?:[?#].*)?")


def relink(h, base, lang):
    """Point every link and file path at the translated page if there is one, else the English file."""
    def attr(m):
        v = localise(html.unescape(m.group(3)), base, lang)
        return m.group(0) if v is None else m.group(1) + m.group(2) + esc_attr(v) + m.group(2)

    def script(m):
        if re.search(r"\bsrc\s*=", m.group(1)):
            return m.group(0)
        code, out, pos = m.group(2), [], 0
        for a, b, q, raw in js_strings(code):
            new = None
            if "<" in raw:
                new = LINK_ATTR.sub(attr, raw)
            elif PATHISH.fullmatch(raw) and ("/" in raw or re.search(r"\.(html|js|wasm)\b", raw)):
                # server-only folder of tablebase files (not in git)
                new = "/" + base + raw if raw.startswith("tables/") else localise(raw, base, lang)
            if new is not None and new != raw:
                out.append(code[pos:a] + q + new + q)
                pos = b
        return m.group(1) + "".join(out) + code[pos:] + m.group(3)

    parts = re.split(r"(<script\b[^>]*>.*?</script\s*>|<style\b.*?</style\s*>|%s.*?%s)" % (re.escape(MENU_START), re.escape(MENU_END)), h, flags=re.S | re.I)
    for k, p in enumerate(parts):
        if p.startswith(MENU_START) or p[:6].lower() == "<style":
            continue
        if p[:7].lower() == "<script":
            p = re.sub(r"^<script\b[^>]*>", lambda m: LINK_ATTR.sub(attr, m.group(0)), p, flags=re.I)
            parts[k] = re.sub(r"^(<script\b[^>]*>)(.*)(</script\s*>)$", script, p, flags=re.S | re.I)
        else:
            parts[k] = LINK_ATTR.sub(attr, p)
    h = "".join(parts)
    # the analysis board's editable engine path
    return re.sub(r'(id="enginePathBox" value=")(?!/)', r"\1/", h)


# ---------------------------------------------------------------- extract / apply

MENU_RE = re.compile(r"\r?\n?%s.*?%s" % (re.escape(MENU_START), re.escape(MENU_END)), re.S)
ALT_RE = re.compile(r'[ \t]*<link rel="alternate" hreflang="[^"]*" href="[^"]*">\r?\n?')
_UNITS = {}


def units_of(en_rel):
    global _PAGE
    _PAGE = en_rel
    if en_rel not in _UNITS:
        seen = {}

        def fn(key, kind, ctx):
            if key not in seen or (ctx and not seen[key][1]):
                seen[key] = (seen[key][0] if key in seen else kind, ctx)
            return None
        walk(MENU_RE.sub("", read(en_rel)), fn)
        _UNITS[en_rel] = seen
    return _UNITS[en_rel]


def source_hash(en_rel):
    """Hash of the whole English page (minus the generated blocks), so a changed line,
    move or fix in the English page marks the translation stale, not only changed words."""
    h = ALT_RE.sub("", MENU_RE.sub("", read(en_rel)))
    h = re.sub(r"%s.*?%s" % (re.escape(BAR_START), re.escape(BAR_END)), "", h, flags=re.S)
    h = re.sub(r'<link rel="canonical"[^>]*>', "", h)
    return hashlib.sha1(re.sub(r"\s+", " ", h).encode("utf-8")).hexdigest()[:12]


def words(en_rel):
    return sum(len(PH.sub(" ", k).split()) for k in units_of(en_rel))


def cmd_extract(en_rel):
    items = []
    for n, (k, (kind, ctx)) in enumerate(units_of(en_rel).items(), 1):
        d = {"id": "u%d" % n, "t": k}
        if kind == "js" and ctx:
            d["code"] = ctx
        items.append(d)
    out = {"page": en_rel, "url": url_of(en_rel), "units": items}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=0)
    print()


def cmd_memory(en_rel, lang):
    """Translations already used on other pages of this language for identical English units."""
    mem = load_memory(lang)
    us = list(units_of(en_rel))
    json.dump({"u%d" % n: mem[k] for n, k in enumerate(us, 1) if k in mem}, sys.stdout, ensure_ascii=False, indent=0)
    print()


def mem_path(lang):
    return os.path.join(ROOT, "tools", "i18n-memory", lang + ".json")


def load_memory(lang):
    p = mem_path(lang)
    return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}


def moves_in(text):
    return sorted(re.findall(r"(?<![\w])(?:O-O(?:-O)?|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8]|[a-h][1-8])(?![\w])", PH.sub(" ", text)))


def cmd_apply(en_rel, lang, tr_path):
    if lang not in CODES:
        sys.exit("ERROR: unknown language %s" % lang)
    if en_rel not in english_pages():
        sys.exit("ERROR: %s is not a translatable English page" % en_rel)
    us = list(units_of(en_rel))
    ids = {"u%d" % n: k for n, k in enumerate(us, 1)}
    mem = load_memory(lang)
    tr = json.load(open(tr_path, encoding="utf-8"))
    problems, table = [], {}
    for uid, key in ids.items():
        val = tr.get(uid, mem.get(key))
        if not isinstance(val, str):
            problems.append("missing %s: %r" % (uid, key[:60]))
        elif sorted(PH.findall(key)) != sorted(PH.findall(val)):
            problems.append("%s placeholders differ: %r -> %r" % (uid, key[:80], val[:80]))
        elif moves_in(key) != moves_in(val):
            problems.append("%s chess moves or squares differ: %r -> %r" % (uid, key[:110], val[:110]))
        else:
            table[key] = val
    extra = set(tr) - set(ids)
    if extra:
        problems.append("unknown ids (page changed since extract?): " + ", ".join(sorted(extra)[:10]))
    if problems:
        sys.exit("ERROR: " + "\n  ".join(problems))
    src = ALT_RE.sub("", MENU_RE.sub("", read(en_rel)))
    out = walk(src, lambda key, kind, ctx: table.get(key))
    out = re.sub(r'(<html\b[^>]*\blang=")[^"]*', r"\g<1>" + lang, out, count=1)
    rel = lang_rel(en_rel, lang)
    base = os.path.dirname(en_rel)
    out = relink(out, base + "/" if base else "", lang)
    out = re.sub(r'\s*<link rel="canonical"[^>]*>', "", out)
    out = re.sub(r"(</title>)", lambda m: m.group(1) + '\n<link rel="canonical" href="%s">' % url_of(rel), out, count=1)
    out = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url_of(rel), out, count=1)
    meta = '<meta name="eks-i18n" content="%s; source %s">' % (lang, source_hash(en_rel))
    out, k = re.subn(r'(<meta charset="[^"]*"\s*/?>)', lambda m: m.group(1) + "\n" + meta, out, count=1, flags=re.I)
    if not k:
        sys.exit("ERROR: no <meta charset> in " + en_rel)
    write(rel, out)
    mem.update({k: v for k, v in table.items()})
    os.makedirs(os.path.dirname(mem_path(lang)), exist_ok=True)
    json.dump(mem, open(mem_path(lang), "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print("wrote", rel, "(%d units)" % len(table))


# ---------------------------------------------------------------- refresh

MENU_CSS = ("<style>#lang-menu{background:#171a13;color:#b9c0ae;font:500 12px/1.5 Inter,system-ui,sans-serif}"
            "#lang-menu .lm-in{max-width:1180px;margin:0 auto;padding:5px 18px;display:flex;flex-wrap:wrap;gap:2px 14px}"
            "#lang-menu a{color:#efe7d2;text-decoration:underline;text-underline-offset:2px}"
            "#lang-menu b{color:#c9a24b;font-weight:600}#lang-menu .lm-note{margin-left:auto}"
            "@media (max-width:600px){#lang-menu .lm-in{padding:5px 12px}#lang-menu .lm-note{margin-left:0;flex-basis:100%}}"
            "@media print{#lang-menu{display:none}}</style>")


def menu(en_rel, lang):
    vs = versions(en_rel)
    if len(vs) < 2:
        return ""
    items = "".join(("<b>%s</b>" % LANG_NAMES[c]) if c == (lang or "en") else
                    '<a href="%s" hreflang="%s" lang="%s">%s</a>' % (path_of(r), c, c, LANG_NAMES[c]) for c, r in vs)
    note = '<span class="lm-note">%s</span>' % NOTATION[lang] if lang else ""
    return (MENU_START + MENU_CSS + '<div id="lang-menu" role="navigation" aria-label="Language"><div class="lm-in">'
            + '<span aria-hidden="true">🌐</span>' + items + note + "</div></div>" + MENU_END)


def payhip():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import payhip_packs
    return payhip_packs


def refresh_text(rel, en_rel, lang, payhip_links):
    h = read(rel)
    eol = "\r\n" if "\r\n" in h else "\n"
    h = ALT_RE.sub("", MENU_RE.sub("", h))
    if lang:
        h = relink(h, "", lang)
    vs = versions(en_rel)
    if len(vs) > 1:
        lines = ['<link rel="alternate" hreflang="%s" href="%s">' % (c, url_of(r)) for c, r in vs]
        lines.append('<link rel="alternate" hreflang="x-default" href="%s">' % url_of(en_rel))
        if not re.search(r'<link rel="canonical"', h):
            h = h.replace("</title>", '</title>%s<link rel="canonical" href="%s">' % (eol, url_of(rel)), 1)
        h = re.sub(r'(<link rel="canonical"[^>]*>)(\r?\n)?', lambda m: m.group(1) + eol + eol.join(lines) + eol, h, count=1)
        m = re.search(re.escape(BAR_END), h) or re.search(r"<body[^>]*>", h)
        h = h[:m.end()] + eol + menu(en_rel, lang) + h[m.end():]
    return payhip().place(h, en_rel, lang, payhip_links)


def all_pages():
    for en in english_pages():
        for c, r in versions(en):
            yield r, en, (None if c == "en" else c)


def sitemap_text():
    s = read("sitemap.xml")
    s = re.sub(r"[ \t]*<url><loc>%s/(?:%s)/[^<]*</loc></url>\r?\n?" % (re.escape(SITE), "|".join(CODES)), "", s)
    add = "".join("  <url><loc>%s</loc></url>\n" % url_of(r) for r, _, l in all_pages() if l)
    return s.replace("</urlset>", add + "</urlset>")


def cmd_refresh():
    n = 0
    payhip_links = payhip().links()
    for rel, en, lang in list(all_pages()):
        new = refresh_text(rel, en, lang, payhip_links)
        if new != read(rel):
            write(rel, new)
            n += 1
    if sitemap_text() != read("sitemap.xml"):
        write("sitemap.xml", sitemap_text())
        n += 1
    print("refreshed %d file(s)" % n)


def cmd_check():
    errs = []
    payhip_links = payhip().links()
    pages = set()
    for rel, en, lang in all_pages():
        h = read(rel)
        pages.add((payhip().page_key(en), lang))
        if refresh_text(rel, en, lang, payhip_links) != h:
            errs.append(rel + ": links, language menu, hreflang or Payhip pack link out of date")
        if not lang:
            if "payhip.com" in h:
                errs.append(rel + ": English pages do not link to Payhip")
            continue
        if not re.search(r'<html\b[^>]*\blang="%s"' % lang, h):
            errs.append("%s: html lang is not %s" % (rel, lang))
        if '<link rel="canonical" href="%s">' % url_of(rel) not in h:
            errs.append(rel + ": wrong canonical")
        if h.count("gtag('config', 'G-HEX75KWYM8')") != 1:
            errs.append(rel + ": GA4 tag should appear once")
        body = re.sub(r"<script\b[^>]*>.*?</script\s*>", "", h, flags=re.S)
        for _, v in re.findall(r'\s(href|src)="([^"]*)"', body):
            p = v.split("#")[0].split("?")[0]
            if re.match(r"[a-z]+:|//", v) or not p:
                continue
            if not v.startswith("/"):
                errs.append("%s: relative link %s" % (rel, v))
            elif not (exists(p[1:]) or exists(p[1:] + "index.html")) and not p.startswith("/coach/"):
                errs.append("%s: broken link %s" % (rel, v))
    for page, lang in sorted(set(payhip_links) - pages):
        errs.append("tools/payhip_packs.json: no page %s in %s" % (page, lang))
    if sitemap_text() != read("sitemap.xml"):
        errs.append("sitemap.xml out of date")
    if errs:
        sys.exit("ERROR:\n  " + "\n  ".join(errs[:40]) + "\nRun: python3 tools/i18n.py refresh")
    print("i18n OK")


# ---------------------------------------------------------------- status / plan

def page_state(en_rel, lang):
    r = lang_rel(en_rel, lang)
    if not exists(r):
        return "missing"
    m = re.search(r'<meta name="eks-i18n" content="[^;"]*; source ([0-9a-f]+)', read(r))
    return "done" if m and m.group(1) == source_hash(en_rel) else "stale"


def ordered():
    def key(p):
        if p in FIRST:
            return (0, FIRST.index(p), p)
        return (1, ["openings", "middlegame"].index(p.split("/")[0]) if p.split("/")[0] in ("openings", "middlegame") else 2, p)
    return sorted(english_pages(), key=key)


def new_words(p, lang, mem):
    return sum(len(PH.sub(" ", k).split()) for k in units_of(p) if k not in mem)


def cmd_status():
    pages = ordered()
    print("%d pages, %d words" % (len(pages), sum(words(p) for p in pages)))
    for c, name in LANGS:
        st = [page_state(p, c) for p in pages]
        print("%-3s %-10s done %3d  stale %3d  missing %3d" % (c, name, st.count("done"), st.count("stale"), st.count("missing")))


def cmd_plan(budget):
    pages = ordered()
    states = {c: {p: page_state(p, c) for p in pages} for c in CODES}
    begun = [c for c in CODES if any(s != "missing" for s in states[c].values())]
    nxt = next((c for c in CODES if c not in begun), None)
    # finish (and keep up to date) every language already begun before starting the next
    todo = [(c, p) for c in begun + ([nxt] if nxt else []) for p in pages if states[c][p] != "done"]
    batch, total = [], 0
    mems = {c: load_memory(c) for c in CODES}
    for c, p in todo:
        w = new_words(p, c, mems[c])
        if batch and total + w > budget:
            break
        batch.append({"lang": c, "page": p, "state": states[c][p], "new_words": w, "writes": lang_rel(p, c)})
        total += w
    json.dump({"current_language": todo[0][0] if todo else None, "batch": batch, "batch_words": total,
               "pages_left": {c: sum(1 for p in pages if states[c][p] != "done") for c in CODES}},
              sys.stdout, ensure_ascii=False, indent=1)
    print()


def main(a):
    if not a:
        sys.exit(__doc__)
    if a[0] == "extract":
        cmd_extract(a[1])
    elif a[0] == "memory":
        cmd_memory(a[1], a[2])
    elif a[0] == "apply":
        cmd_apply(a[1], a[2], a[3])
    elif a[0] == "plan":
        cmd_plan(int(a[a.index("--budget") + 1]) if "--budget" in a else 9000)
    elif a[0] in ("refresh", "check", "status"):
        {"refresh": cmd_refresh, "check": cmd_check, "status": cmd_status}[a[0]]()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
