# Lot 4c: parsers for event costumes (Bulbapedia "Event Pokémon (GO)", Pokémon GO Wiki release-date list, Poképédia chronology).
import collections, json, re, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("go_release_lib", ROOT / "scripts/phases/go_release_lib.py")
gr = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(gr)

MON = "January|February|March|April|May|June|July|August|September|October|November|December"
MONTH_RE = re.compile(r"\b(%s)\s+\d{1,2}\b" % MON)
def parse_range_start(s):
    """'October 20 - November 2, 2017' -> 2017-10-20; 'December 16 - 31, 2021'; 'December 31, 2022 - January 4, 2023'."""
    s = re.sub(r"\{\{[^}]*\}\}|<[^>]+>|\[\[|\]\]|'''|''", "", s or "")
    s = re.sub(r"[–—−]", "-", s)
    m = re.search(r"\b(%s)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?" % MON, s)
    if not m: return None
    mon = gr.MONTHS_EN[m.group(1).lower()]
    y = m.group(3)
    if not y:
        years = re.findall(r"\b(20\d\d)\b", s[m.end():])
        if not years: return None
        y = int(years[0])
        # range crossing the new year: start month later than the end month
        m2 = re.search(r"-\s*(%s)\s+\d{1,2}" % MON, s[m.end():])
        if m2 and gr.MONTHS_EN[m2.group(1).lower()] < mon: y -= 1
    return f"{int(y):04d}-{mon:02d}-{int(m.group(2)):02d}"

MSP_RE = re.compile(r"\{\{MSP/GO\|(?:[^|{}]*=[^|{}]*\|)*?(\d{3,4})([A-Za-z0-9_]*)\|([^{}|]*)")

def _cells(row):
    cells, cur = [], None
    for line in row.split("\n"):
        if line.startswith("|") and not line.startswith("|}") and not line.startswith("|+"):
            if cur is not None: cells.append(cur)
            cur = line[1:]
        elif cur is not None:
            cur += "\n" + line
    if cur is not None: cells.append(cur)
    out = []
    for c in cells:
        # "rowspan="2" | label"
        m = re.match(r'^\s*(?:[a-z]+="[^"]*"\s*)+\|(.*)$', c, re.S)
        out.append((m.group(1) if m else c).strip("\n"))
    return out

def parse_bulba_events(text):
    """-> list of dict(dex, code, label, event, start, end, shiny, only, line). One per (cell species, availability bullet)."""
    t = gr.strip_comments(text)
    i = t.find("==List of Event Pokémon==")
    j = t.find("\n==", i + 10)
    t = t[i:j if j > 0 else len(t)]
    rows = re.split(r"\n\|-[^\n]*", t)
    res, label, span = [], None, 0
    for row in rows[1:]:
        cells = _cells(row)
        if not cells: continue
        raw0 = row
        # label cell present when 4 cells (or rowspan label)
        if len(cells) >= 4:
            label = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", cells[0]).strip()
            sp, evo, av = cells[1], cells[2], cells[3]
        elif len(cells) == 3:
            sp, evo, av = cells
        else:
            continue
        pairs = [(int(d), c, n.strip()) for d, c, n in MSP_RE.findall(sp + "\n" + evo)]
        if not pairs: continue
        entries = []
        for line in av.split("\n"):
            if re.match(r"^\*\*", line):
                if entries: entries[-1]["sub"].append(line.lstrip("* ").strip())
            elif line.startswith("*"):
                entries.append({"line": line.lstrip("* ").strip(), "sub": []})
        for e in entries:
            ln = e["line"]
            shiny = "Shinystar/GO" in ln
            mm = MONTH_RE.search(re.sub(r"\{\{[^}]*\}\}", "", ln))
            name = ln[:mm.start()].rstrip(" :") if mm else ln
            rest = ln[mm.start():] if mm else ""
            date = parse_range_start(rest)
            # end date: second day in the range, same month or next
            only = None
            for s in e["sub"]:
                m = re.match(r"^(.*?) only\b", s)
                if m: only = {x.strip() for x in re.split(r",| and ", re.sub(r"\[\[|\]\]|\{\{GO\||\}\}", "", m.group(1))) if x.strip()}
            clean = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", re.sub(r"\{\{[^}]*\}\}", "", name)).strip()
            for dex, code, nm in pairs:
                if only and nm not in only and nm.replace("’", "'") not in only:
                    continue
                res.append({"dex": dex, "code": code, "name": nm, "label": label, "event": clean, "start": date, "shiny": shiny,
                            "rest": re.sub(r"\{\{[^}]*\}\}", "", rest).strip(), "sub": e["sub"]})
    return res

# ----------------------------------------------------------------------------- Bulbapedia: windows (start, end) of each event entry
def parse_range_end(s, start):
    s = re.sub(r"\{\{[^}]*\}\}|<[^>]+>|\[\[|\]\]|'''|''", "", s or "")
    s = re.sub(r"[–—−]", "-", s)
    m = re.search(r"\b(%s)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?" % MON, s)
    if not m or not start: return start
    rest = s[m.end():]
    m2 = re.match(r"\s*-\s*(?:(%s)\s+)?(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?" % MON, rest)
    if not m2: return start
    y0, mo0, d0 = (int(x) for x in start.split("-"))
    mo = gr.MONTHS_EN[m2.group(1).lower()] if m2.group(1) else mo0
    y = int(m2.group(3)) if m2.group(3) else y0
    if not m2.group(3) and mo < mo0: y += 1
    return f"{y:04d}-{mo:02d}-{int(m2.group(2)):02d}"

# ----------------------------------------------------------------------------- Fandom
def species_maps(rows):
    """rows = translation.csv rows -> {lang: {normalized name: dex}}"""
    res = collections.defaultdict(dict)
    for r in rows:
        if r["entity_type"] == "species" and r["field"] == "name" and not r["game_id"] and r["entity_id"].isdigit():
            res[r["language_id"]][_nn(r["text"])] = int(r["entity_id"])
    return res

def _nn(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", (s or "").replace("’", "'").lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)))

def parse_fandom_release(text, en2dex):
    """== Month {{Nth|D}}, YYYY == sections with {{PC|Species|code|s=t}} -> [{dex, fcode, date, shiny}]"""
    t = gr.strip_comments(text)
    secs = re.split(r"\n==([^=\n][^\n]*?)==\n", "\n" + t)
    res = []
    for i in range(1, len(secs), 2):
        head = re.sub(r"\{\{Nth\|(\d+)\}\}", r"\1", secs[i])
        date = parse_range_start(head)
        if not date: continue
        for m in re.finditer(r"\{\{PC\|([^}]*)\}\}", secs[i + 1]):
            parts = m.group(1).split("|")
            name, code = parts[0].strip(), (parts[1].strip() if len(parts) > 1 else "")
            extras = dict(p.split("=", 1) for p in parts[2:] if "=" in p)
            dex = en2dex.get(_nn(name))
            if dex:
                res.append({"dex": dex, "fcode": code, "date": date, "shiny": extras.get("s") == "t", "name": name})
    return res

def parse_fandom_labels(text, en2dex):
    """Event Pokémon page: {{PC|Species|code|form=Label}} (regular tab) -> {(dex, fcode): label}"""
    res = {}
    t = gr.strip_comments(text)
    for m in re.finditer(r"\{\{PC\|([^}]*)\}\}", t):
        parts = m.group(1).split("|")
        extras = dict(p.split("=", 1) for p in parts[2:] if "=" in p)
        dex = en2dex.get(_nn(parts[0]))
        if dex and len(parts) > 1 and extras.get("form") and extras.get("s") != "t":
            res.setdefault((dex, parts[1].strip()), extras["form"].strip())
    return res

# ----------------------------------------------------------------------------- Poképédia
SPRITE_RE = re.compile(r"\[\[:Fichier:Sprite (\d{4}) [^|\]]*?GO\.png\|([^\]]+)\]\]")

def parse_pokepedia_events(text, start_header, end_header, shiny=False):
    """'Formes d'événements' tables -> [{dex, label_fr, date}]. Date = day/month of the row + year of the section."""
    t = gr.strip_comments(text)
    i = t.find(start_header); j = t.find(end_header, i + 10)
    t = t[i:j if j > 0 else len(t)]
    res = []
    for sec in re.split(r"\n===\s*", t)[1:]:
        ym = re.match(r"[^\n]*?(\d{4})\s*===", sec)
        if not ym: continue
        year = int(ym.group(1))
        for row in re.split(r"\n\|-[^\n]*\n", sec):
            cells = [c for c in re.split(r"\n\| ?", "\n" + row.strip("\n")) if c.strip()]
            cells = [re.sub(r'^[a-z]+="[^"]*"\s*\|\s*', "", c.strip()) for c in cells]
            date = None
            for c in cells[:3]:
                d = gr.parse_date(re.sub(r"<sup>.*?</sup>", "", re.sub(r"\[\[Fichier:.*?\]\]", "", c)).split("<br>")[0], year)
                if d and re.search(r"\d", c) and not re.search(r"\d{4}\s", c[:6]):
                    date = d; break
            if not date: continue
            for m in SPRITE_RE.finditer(row):
                res.append({"dex": int(m.group(1)), "label_fr": re.sub(r"\s+", " ", m.group(2)).strip(), "date": date})
    return res

# ----------------------------------------------------------------------------- linking
def build_windows(bulba_events):
    """(dex, code) -> sorted list of {start,end,shiny,event}"""
    W = collections.defaultdict(list)
    for e in bulba_events:
        if not e["start"]: continue
        W[(e["dex"], e["code"])].append({"start": e["start"], "end": parse_range_end(e["rest"], e["start"]), "shiny": e["shiny"], "event": e["event"]})
    for k in W: W[k].sort(key=lambda w: (w["start"], w["end"]))
    return W

def link_by_window(entries, W, shiny_windows=False, debut_only=True):
    """entries: [{dex, date, ...}] -> list of (entry, code or None, reason). A code is linked only when it is the only code of the
    species whose window contains the date AND the entry is the only entry of that species in that window."""
    by_dex = collections.defaultdict(list)
    for (d, c), ws in W.items():
        if shiny_windows: ws = [w for w in ws if w["shiny"]]
        if not ws: continue
        by_dex[d].append((c, ws[:1] if debut_only else ws))
    out = []
    for e in entries:
        cands = [c for c, ws in by_dex.get(e["dex"], []) if any(w["start"] <= e["date"] <= w["end"] for w in ws)]
        out.append((e, cands))
    # uniqueness on both sides
    res = []
    cnt = collections.Counter((e["dex"], tuple(sorted(c))) for e, c in out)
    for e, c in out:
        if len(c) == 1 and cnt[(e["dex"], tuple(sorted(c)))] == 1:
            res.append((e, c[0], "window"))
        else:
            res.append((e, None, "ambiguous" if c else "no-window"))
    return res

def link_fandom_codes(fr_entries, labels, W, bulba_labels):
    """(dex, fcode) -> Bulbapedia code. Label equality (unique both sides), else the date window (every entry of the fcode must agree)."""
    inv = collections.defaultdict(list)
    for k, v in bulba_labels.items(): inv[(k[0], _nn(v))].append(k[1])
    fl = collections.defaultdict(list)
    for k, v in labels.items(): fl[(k[0], _nn(v))].append(k[1])
    by_label = {}
    for (d, n), fcodes in fl.items():
        cs = inv.get((d, n), [])
        if len(fcodes) == 1 and len(cs) == 1: by_label[(d, fcodes[0])] = cs[0]
    res, why = dict(by_label), {k: "label" for k in by_label}
    reg = [e for e in fr_entries if not e["shiny"]]
    byw = collections.defaultdict(set)
    for e, c, r in link_by_window(reg, W):
        byw[(e["dex"], e["fcode"])].add(c)
    for k, cs in byw.items():
        if k in res: continue
        if len(cs) == 1 and None not in cs:
            res[k] = next(iter(cs)); why[k] = "window"
    # a code reached by two fandom codes of the same species is ambiguous
    cnt = collections.Counter((k[0], c) for k, c in res.items())
    for k in list(res):
        if cnt[(k[0], res[k])] > 1: del res[k]; why.pop(k, None)
    return res, why

def _year(s):
    m = re.findall(r"(20\d\d)", s or "")
    return m[-1] if m else None

def link_gm(gm_items, W, labels):
    """gm_items: [{dex, suffix, template}] -> ({template: (code, rule)}, used).
    R1 exact normalized equality; R2 unique mutual prefix (>= 4 characters); R3 (species, year) 1:1 with the first Bulbapedia
    appearance year; R4 suffix is a bare year and a single unused code of the species carries that year in its code or label."""
    codes = collections.defaultdict(dict)
    for (d, c), ws in W.items(): codes[d][c] = ws
    link, used = {}, set()
    for g in gm_items:
        for c in codes[g["dex"]]:
            if _nn(c) == _nn(g["suffix"]):
                link[g["template"]] = (c, "exact"); used.add((g["dex"], c))
    def _year_ok(g, c):
        gy, cy = _year(g["suffix"]), _year(c)
        if gy and cy:
            return gy == cy
        if gy and not cy:
            ws = codes[g["dex"]].get(c) or []
            return bool(ws) and ws[0]["start"][:4] == gy
        return not (cy and not gy)
    for g in gm_items:
        if g["template"] in link: continue
        cs = [c for c in codes[g["dex"]] if (g["dex"], c) not in used and len(_nn(c)) >= 4
              and (_nn(g["suffix"]).startswith(_nn(c)) or _nn(c).startswith(_nn(g["suffix"])))
              and _year_ok(g, c)]
        if len(cs) == 1:
            link[g["template"]] = (cs[0], "prefix"); used.add((g["dex"], cs[0]))
    groups = collections.defaultdict(list)
    for g in gm_items:
        if g["template"] not in link and _year(g["suffix"]): groups[(g["dex"], _year(g["suffix"]))].append(g)
    for (d, y), items in sorted(groups.items()):
        cs = [c for c, ws in codes[d].items() if (d, c) not in used and ws and ws[0]["start"][:4] == y]
        if len(items) == 1 and len(cs) == 1:
            link[items[0]["template"]] = (cs[0], "year"); used.add((d, cs[0]))
    for g in gm_items:
        if g["template"] in link or not re.fullmatch(r"\d{4}", g["suffix"]): continue
        cs = [c for c in codes[g["dex"]] if (g["dex"], c) not in used and (g["suffix"] in c or g["suffix"] in (labels.get((g["dex"], c)) or ""))]
        if len(cs) == 1:
            link[g["template"]] = (cs[0], "year-label"); used.add((g["dex"], cs[0]))
    return link, used

# ----------------------------------------------------------------------------- Apex Shadow (Lugia, Ho-Oh)
def _split_top(t):
    parts, depth, cur, i = [], 0, "", 0
    while i < len(t):
        if t.startswith("{{", i) or t.startswith("[[", i): depth += 1; cur += t[i:i + 2]; i += 2; continue
        if t.startswith("}}", i) or t.startswith("]]", i): depth -= 1; cur += t[i:i + 2]; i += 2; continue
        if t[i] == "|" and depth == 0: parts.append(cur); cur = ""; i += 1; continue
        cur += t[i]; i += 1
    parts.append(cur); return parts

def parse_bulba_apex(text):
    """{{lop/shadow/GO|0249A|Lugia|…|5|date|…}} -> {dex: date}"""
    res = {}
    for tpl in gr.templates(gr.strip_comments(text), "lop/shadow/GO"):
        p = _split_top(tpl[2:-2])
        m = re.fullmatch(r"(\d{4})A", p[1].strip()) if len(p) > 7 else None
        if m:
            res[int(m.group(1))] = gr.parse_date(re.sub(r"\{\{tt\|([^|}]*)\|[^}]*\}\}", r"\1", p[7]))
    return res

def parse_fandom_apex(text):
    """Section date + {{P|Species|…|form=Apex Shadow}} -> {dex-name: date}"""
    t = gr.strip_comments(text)
    secs = re.split(r"\n==([^=\n][^\n]*?)==\n", "\n" + t)
    res = {}
    for i in range(1, len(secs), 2):
        head = re.sub(r"\{\{Nth\|(\d+)\}\}", r"\1", secs[i])
        for m in re.finditer(r"\{\{P\|([^|}]+)\|[^}]*form=Apex Shadow", secs[i + 1]):
            res[m.group(1).strip()] = parse_range_start(head)
    return res

def parse_pokepedia_apex(text):
    """'== Pokémon Obscurs ==' rows containing '[[Name]] (Apex)' -> {name: date}"""
    t = gr.strip_comments(text)
    i = t.find("== Pokémon Obscurs =="); j = t.find("== Notes et références", i)
    t = t[i:j if j > 0 else len(t)]
    res = {}
    for sec in re.split(r"\n===\s*", t)[1:]:
        ym = re.match(r"[^\n]*?(\d{4})\s*===", sec)
        if not ym: continue
        for row in re.split(r"\n\|-[^\n]*\n", sec):
            if "(Apex)" not in row: continue
            cells = [c for c in re.split(r"\n\| ?", "\n" + row.strip("\n")) if c.strip()]
            date = None
            for c in cells[:3]:
                d = gr.parse_date(re.sub(r"\[\[Fichier:.*?\]\]", "", c).split("<br>")[0], int(ym.group(1)))
                if d and not re.search(r"\d{4}\s", c[:6]): date = d; break
            for m in re.finditer(r"\[\[([^\]|]+)\]\] \(Apex\)", row):
                res[m.group(1)] = date
    return res
