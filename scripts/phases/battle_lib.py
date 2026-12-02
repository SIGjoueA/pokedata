"""Helpers of phase 5 (battle mechanics): wiki text cleaning, table parsers and passage confirmation.

Nothing here copies prose into the database: the wiki pages are only read to confirm numbers (rule: 2 of 3 wikis).
"""
import html, re


def clean_wiki(t):
    """Wikitext -> plain text close to what a reader sees (templates reduced to their last argument, links to their label)."""
    t = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"<sup>\s*([^<]*?)\s*</sup>\s*/\s*<sub>\s*([^<]*?)\s*</sub>", r"\1/\2", t)
    t = re.sub(r"<math[^>]*>(.*?)</math>", lambda m: re.sub(r"\\(?:left|right)|\s+", "", m.group(1)), t, flags=re.S)
    for _ in range(6):
        n = re.sub(r"\{\{([^{}|]*)\|([^{}]*)\}\}", lambda m: m.group(2).split("|")[-1] if "=" not in m.group(2).split("|")[-1] else "", t)
        n = re.sub(r"\{\{([^{}|]*)\}\}", "", n)
        if n == t: break
        t = n
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[https?://[^ \]]+ ([^\]]*)\]", r"\1", t)
    t = re.sub(r"<br\s*/?>", " ", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("'''", "").replace("''", "")
    t = html.unescape(t).replace("\u00a0", " ").replace("−", "-").replace("–", "-").replace("×", "x")
    return re.sub(r"[ \t]+", " ", t)


def clean_html(h):
    h = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    h = re.sub(r"<(?:br|/p|/tr|/h\d|/li)[^>]*>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    h = html.unescape(h).replace("\u00a0", " ").replace("×", "x").replace("–", "-")
    return re.sub(r"[ \t]+", " ", h)


def confirm(text, *patterns, window=400):
    """True when every regex matches within `window` characters of the first pattern's match (case-insensitive)."""
    first = re.compile(patterns[0], re.I | re.S)
    rest = [re.compile(p, re.I | re.S) for p in patterns[1:]]
    for m in first.finditer(text):
        lo, hi = max(0, m.start() - window), min(len(text), m.end() + window)
        seg = text[lo:hi]
        if all(r.search(seg) for r in rest):
            return True
    return False


# ----------------------------------------------------------------------------- type charts
T_EN = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel", "fire", "water", "grass", "electric",
        "psychic", "ice", "dragon", "dark", "fairy"]
T_FR = {"acier": "steel", "combat": "fighting", "dragon": "dragon", "eau": "water", "électrik": "electric", "fée": "fairy", "feu": "fire",
        "glace": "ice", "insecte": "bug", "normal": "normal", "plante": "grass", "poison": "poison", "psy": "psychic", "roche": "rock",
        "sol": "ground", "spectre": "ghost", "ténèbres": "dark", "vol": "flying"}
FACT = {"½×": 0.5, "¼×": 0.25, "2×": 2.0, "4×": 4.0, "0×": 0.0, "1×": 1.0}


def parse_bulba_chart(text):
    """Bulbapedia matchup tables ('Type/Type chart' and 'Type'): rows = attacking type, columns = defending type, in the order of the header."""
    out = {}
    secs = [(m.start(), m.group(1)) for m in re.finditer(r"^===([^=\n]+)===\s*$", text, re.M)]
    for i, (pos, name) in enumerate(secs):
        chart = {"Generation VI onward": "gen6+", "Generations II-V": "gen2-5", "Generation I": "gen1"}.get(name.strip())
        if not chart: continue
        end = secs[i + 1][0] if i + 1 < len(secs) else len(text)
        seg = text[pos:end]
        head = seg.split("|-", 2)
        cols = re.findall(r"link=(\w+) \(type\)", seg.split("Attacking")[0])
        cols = [c.lower() for c in cols]
        rows = re.split(r"\n\|-[^\n]*\n", seg)
        res = {}
        for r in rows:
            m = re.search(r"\{\{color2\|\w+\|(\w+) \(type\)\|", r)
            if not m: continue
            cells = [FACT.get(x) for x in re.findall(r"^\|(?!-)[^\n]*?(½×|¼×|2×|4×|0×|1×)\s*$", r, re.M)]
            if len(cells) != len(cols): continue
            for d, f in zip(cols, cells): res[(m.group(1).lower(), d)] = f
        out[chart] = res
    return out


def parse_pokepedia_chart(text):
    """Poképédia 'Table des types': rows = defending type, columns = attacking type (header order)."""
    out = {}
    marks = [(m.start(), c) for c, pat in (("gen6+", r"==== Tableau général ===="), ) for m in re.finditer(pat, text)]
    sec = {}
    gen1 = text.find("=== [[Première génération]] ===")
    gen25 = text.find("=== [[Deuxième génération|Deuxième]] à [[Cinquième génération|cinquième]] générations ===")
    general = text.find("==== Tableau général ====")
    ranges = {"gen6+": (general, text.find("==== Différences ====", general)), "gen1": (gen1, gen25),
              "gen2-5": (gen25, text.find("==== Différences ====", gen25))}
    for chart, (a, b) in ranges.items():
        seg = text[a:b]
        hdr = seg.split("|-\n!")[0] if False else seg
        cols = [T_FR[m.group(1).lower()] for m in re.finditer(r"link=([^|\]]+?) \(type\)\]\]", seg.split("\n|-\n")[1] if "\n|-\n" in seg else "")]
        if not cols:
            cols = [T_FR[m.group(1).lower()] for m in re.finditer(r"Miniature Type [^|]*\|[^|]*\|link=([^|\]]+?) \(type\)", seg)][:18]
        res = {}
        for blk in re.split(r"\n\|-[^\n]*\n", seg):
            m = re.search(r"\{\{type\|([^}|]+)\}\}", blk)
            if not m or m.group(1).lower() not in T_FR: continue
            cells = re.findall(r"^\| class=\"[^\"]*\" \|(?: × ([\d/]+))?\s*$", blk, re.M)
            if len(cells) != len(cols): continue
            for a_, c in zip(cols, cells):
                f = 1.0 if c == "" else (0.5 if c == "1/2" else (0.25 if c == "1/4" else float(c)))
                res[(a_, T_FR[m.group(1).lower()])] = f
        out[chart] = res
    return out


def parse_serebii_chart(html_text):
    """Serebii 'Type MatchUp' (Generation V chart): rows = defending type, columns = attacking type; first table only."""
    cols = re.findall(r'/games/type/(\w+)2\.gif', html_text)[:17]
    cols = [c for c in cols]
    res = {}
    rows = re.findall(r'<tr>\s*<td class="cen"[^>]*><a href="/pokedex-bw/(\w+)\.shtml">(.*?)</tr>', html_text, re.S)
    for name, body in rows:
        cells = re.findall(r'<td class="cen">(.*?)</td>', body, re.S)
        if len(cells) != len(cols): continue
        if name not in T_EN: continue
        for a_, c in zip(cols, cells):
            m = re.search(r'title="\*?([\d.]+) Damage"|title="No Damage"', c)
            f = 1.0 if not m else (0.0 if "No Damage" in m.group(0) else float(m.group(1)))
            res[(a_, name)] = f
        if len(res) >= 17 * 17: break
    return res
