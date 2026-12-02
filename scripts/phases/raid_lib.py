"""Parsers for phase 5, lot 5c-1: dated 7★ Tera raid events and numeric tier tables.
Only numbers and dates are read; no prose is stored."""
import datetime, html, re, unicodedata

MONTHS_EN = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], 1)}
MONTHS_FR = {"janvier": 1, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8,
             "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12}
REGIONAL = {"alola": "alola", "alolan": "alola", "galar": "galar", "galarian": "galar",
            "hisui": "hisui", "hisuian": "hisui", "paldea": "paldea", "paldean": "paldea"}
SEREBII_FORM = {"a": "alola", "h": "hisui", "g": "galar", "p": "paldea"}


def iso(y, m, d):
    return datetime.date(int(y), int(m), int(d)).isoformat()


def nname(s):
    s = unicodedata.normalize("NFKD", html.unescape(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


# ----------------------------------------------------------------------------- Serebii (English, ordinal days)
_SM = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
_TOK = re.compile(r"(?:%s\s+)?(\d{1,2})(?:st|nd|rd|th)?(?:\s+%s)?(?:\s+(\d{4}))?" % (_SM, _SM))


def _en_part(p):
    m = _TOK.fullmatch(p.strip())
    if not m:
        return None
    mo = m.group(1) or m.group(3)
    return (MONTHS_EN[mo] if mo else None, int(m.group(2)), int(m.group(4)) if m.group(4) else None)


def serebii_windows(line):
    """'August 18th - 31st 2023|September 1st - 17th 2023' → [(start, end)]; month and year inherit from the right."""
    out = []
    for part in line.split("|"):
        part = re.sub(r"\s+", " ", part).strip()
        if not part:
            continue
        bits = [b.strip() for b in part.split(" - ")]
        if len(bits) == 1:
            bits = [bits[0], bits[0]]
        if len(bits) != 2:
            return None
        a, b = _en_part(bits[0]), _en_part(bits[1])
        if not a or not b:
            return None
        bm = b[0] or a[0]
        by = b[2] or a[2]
        am = a[0] or bm
        ay = a[2] or by
        if None in (am, ay, bm, by):
            return None
        out.append((iso(ay, am, a[1]), iso(by, bm, b[1])))
    return out or None


def parse_serebii_event(htm):
    """One dict per Pokémon block: title, windows, species, form, tera, stars."""
    htm = htm.decode("latin-1") if isinstance(htm, bytes) else htm
    out = []
    head = re.search(r"<h1>(.*?)</h1><br />\s*(.*?)</td></tr>", htm, re.S)
    if not head:
        return out
    title = html.unescape(head.group(1)).replace("Event Raid - ", "").strip()
    wins = serebii_windows(re.sub(r"<[^>]+>", "|", head.group(2)).strip("| \n\t"))
    for seg in re.split(r'(?=<td class="pkmn")', htm)[1:]:
        sp = re.search(r"/pokemon/new/([\w\-]+)\.png", seg)
        stars = re.search(r"Star Level</b><br />((?:&star;)+)", seg)
        tera = re.search(r"<b>Tera Type</b>.*?<br\s*/>\s*([A-Za-z?]+)\s*<br", seg, re.S)
        if not sp or not stars:
            continue
        num, _, suf = sp.group(1).partition("-")
        if not num.isdigit():
            continue
        form = SEREBII_FORM.get(suf)
        out.append({"title": title, "windows": wins, "species": int(num), "form": form,
                    "stars": stars.group(1).count("&star;"),
                    "tera": (tera.group(1).strip().lower() if tera and tera.group(1).strip() not in ("?", "") else None)})
    return out


# ----------------------------------------------------------------------------- Bulbapedia (7★ event table, English)
def parse_bulba_7star(text):
    """Rows of the 7★ event table: species_en, form, start, end, tera, stars."""
    # Prefer the dated event table (Date start / Date finish); fall back to the Paldea 7★ section.
    i = text.find("Date start")
    if i < 0:
        i = text.find("=====7★ Raids=====")
    if i < 0:
        return []
    j = text.find("====Kitakami====", i)
    body = text[i:j] if j > i else text[i:]
    out = []
    for row in re.split(r"\n\|-", body)[1:]:
        sp = re.search(r"\{\{p\|([^}|]+)", row)
        ds = re.findall(r'data-sort-value="(\d{4}-\d{2}-\d{2})"', row)
        tera = re.search(r"\{\{Typetable\|(\w+)", row)
        if not sp or len(ds) < 2 or not tera:
            continue
        form = None
        fm = re.search(r"\[\[(?:[^|\]]*\|)?(Hisuian|Alolan|Galarian|Paldean)\]\]", row)
        if not fm:
            fm = re.search(r"\|(?:Hisuian|Alolan|Galarian|Paldean)\s*\|", row)
            if fm:
                fm = re.search(r"(Hisuian|Alolan|Galarian|Paldean)", fm.group(0))
        if not fm:
            fm = re.search(r"(Hisuian|Alolan|Galarian|Paldean)", row)
        if fm:
            form = REGIONAL[fm.group(1).lower()]
        out.append({"species_en": sp.group(1).strip(), "form": form, "start": ds[0], "end": ds[1],
                    "tera": tera.group(1).lower(), "stars": 7})
    return out


# ----------------------------------------------------------------------------- Poképédia (French dates in the lead sentence)
_FM = "(?:" + "|".join(MONTHS_FR) + ")"
_DU = re.compile(
    r"du (\d{1,2})(?:er)?(?: (%s))?(?: (\d{4}))? au (\d{1,2})(?:er)?(?: (%s))?(?: (\d{4}))?" % (_FM, _FM))
_LE = re.compile(r"le (\d{1,2})(?:er)?(?: (%s))?(?: (\d{4}))?" % _FM)


def fr_windows(sentence):
    """'du 9 au 11 et du 16 au 18 mai 2025 et du 16 au 22 octobre 2026' → [(start, end)].
    Month and year inherit from the next token to the right."""
    if not sentence:
        return None
    m = re.search(r"Il se d[ée]roul(?:e|ait) (.*?)(?:, à l'occasion|\.\s|\.$)", sentence)
    if not m:
        return None
    txt = re.sub(r"\s+", " ", m.group(1)).strip()
    parts = re.split(r"\s*(?:,|et)\s+(?=du\b|le\b)", txt)
    toks = []
    for p in parts:
        p = p.strip().rstrip(".")
        mm = _DU.fullmatch(p)
        if mm:
            toks.append([int(mm.group(1)), MONTHS_FR.get(mm.group(2)) if mm.group(2) else None,
                         int(mm.group(4)), MONTHS_FR.get(mm.group(5)) if mm.group(5) else None,
                         int(mm.group(3)) if mm.group(3) else None,
                         int(mm.group(6)) if mm.group(6) else None])
            continue
        mm = _LE.fullmatch(p)
        if mm:
            mo = MONTHS_FR.get(mm.group(2)) if mm.group(2) else None
            yr = int(mm.group(3)) if mm.group(3) else None
            toks.append([int(mm.group(1)), mo, int(mm.group(1)), mo, yr, yr])
            continue
        return None
    nxt = None
    out = []
    for t in reversed(toks):
        d1, m1, d2, m2, y1, y2 = t
        if m2 is None and nxt:
            m2 = nxt[0]
        if y2 is None and nxt:
            y2 = nxt[1]
        if m1 is None:
            m1 = m2
        if y1 is None:
            y1 = y2
        if None in (m1, m2, y1, y2):
            return None
        out.append((iso(y1, m1, d1), iso(y2, m2, d2)))
        nxt = (m2, y2)
    return list(reversed(out))


def parse_poke_event(text, num):
    """Return event number, date windows and per-Pokemon rows from a Cristal de raid evenementiel page."""
    lead = re.search("\n(Le '''.*?)\n", text)
    wins = None
    if lead:
        sentence = lead.group(1)
        sentence = re.sub(r"<sup>([^<]*)</sup>", r"\1", sentence)
        sentence = re.sub(r"\{\{[^}]+\}\}", "", sentence)
        sentence = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", sentence)
        sentence = sentence.replace("'''", "")
        wins = fr_windows(sentence)
    rows = []
    for name, rest in re.findall(r"\n([^\n/|{}=]+?) / ([^\n]*)", text):
        for chunk in rest.split(" / "):
            d = re.search(r"difficulté\((\d)\)", chunk)
            if not d:
                continue
            typ = re.search(r"type-téracristal\(([^)]+)\)", chunk)
            rows.append({"name": name.strip(), "tera_fr": typ.group(1).strip() if typ else None, "stars": int(d.group(1))})
    return {"event": num, "windows": wins, "rows": rows}


def parse_bulba_tera_tiers(text):
    """Star -> hp_multiplier, battle_level, catch_level, league_points, guaranteed_ivs from Bulbapedia."""
    out = {}
    block = re.search(
        r"Star Rating.*?HP.*?modifier.*?Level.*?caught.*?(?:\n\|-.*?){7}.*?(?:\n\|\+|\n\|\})",
        text, re.S)
    if block:
        rows = re.split(r"\n\|-", block.group(0))[1:]
        star = 0
        for row in rows:
            star += 1
            if star > 7:
                break
            rec = out.setdefault(star, {})
            hp = re.search(r"(\d+)×", row)
            if hp:
                rec["hp_multiplier"] = int(hp.group(1))
            elif "Varies" in row or star == 7:
                rec["hp_multiplier"] = 30
            nums = [int(x) for x in re.findall(r"\n\| (\d+)\b", row)]
            if hp and nums and nums[0] == int(hp.group(1)):
                nums = nums[1:]
            if len(nums) >= 3:
                rec["battle_level"], rec["catch_level"], rec["guaranteed_ivs"] = nums[0], nums[1], nums[2]
            elif len(nums) >= 2:
                rec["battle_level"], rec["catch_level"] = nums[0], nums[1]
    lp = re.findall(r"\| (\d+) LP", text)
    if len(lp) >= 7:
        for i, v in enumerate(lp[:7], 1):
            out.setdefault(i, {})["league_points"] = int(v)
    return out


def parse_poke_tera_tiers(text):
    """Star -> battle_level, catch_level, hp_multiplier, league_points from Pokepedia."""
    out = {}
    block = re.search(r"\{\| class=\"tableaustandard centre\"\s*\n\|-.*?Multiplicateur de PV.*?\n\|\}", text, re.S)
    if not block:
        return out
    star = 0
    for row in block.group(0).split("\n|-")[1:]:
        if "{{étoiles" not in row:
            continue
        star += 1
        cells = [c.strip() for c in re.split(r"\n\|", row)]
        # drop the rarity cell (contains etoiles)
        cells = [c for c in cells if c and "{{étoiles" not in c and not c.startswith("{|")]
        rec = out.setdefault(star, {})
        if cells:
            catch = re.search(r"(\d+)\s*\((\d+)\s*après capture\)", cells[0])
            if catch:
                rec["battle_level"] = int(catch.group(1))
                rec["catch_level"] = int(catch.group(2))
            elif re.fullmatch(r"\d+", cells[0]):
                rec["battle_level"] = rec["catch_level"] = int(cells[0])
        hp = None
        for c in cells:
            m = re.search(r"×(\d+)", c)
            if m:
                hp = m
                break
        if hp:
            rec["hp_multiplier"] = int(hp.group(1))
        after_hp = False
        for c in cells:
            if "×" in c:
                after_hp = True
                continue
            if after_hp and re.fullmatch(r"\d{3,4}", c):
                rec["league_points"] = int(c)
                break
    return out


def parse_serebii_tera_tiers(htm):
    """Star -> hp_multiplier, league_points from Serebii (no battle/catch levels on the page)."""
    htm = htm.decode("latin-1") if isinstance(htm, bytes) else htm
    out = {}
    for star, mult in re.findall(r"(\d) Star</td><td class=\"cen\">\*(\d+)</td>", htm):
        out.setdefault(int(star), {})["hp_multiplier"] = int(mult)
    text = re.sub(r"<[^>]+>", " ", htm)
    m = re.search(
        r"(\d[\d,]*)\s*LP for 1 Star.*?(\d[\d,]*) for 2 Star.*?(\d[\d,]*)\s*LP for 3 Star.*?(\d[\d,]*) for 4 Star.*?"
        r"(\d[\d,]*) for 5 Star.*?(\d[\d,]*)\s*LP for a 6 Star.*?(\d[\d,]*)\s*LP for a 7", text, re.S | re.I)
    if m:
        for i, g in enumerate(m.groups(), 1):
            out.setdefault(i, {})["league_points"] = int(g.replace(",", ""))
    return out


def parse_bulba_7star_exceptions(text):
    """Bulbapedia-only 7-star HP exceptions: list of (names_en, multiplier)."""
    out = []
    for names, n in re.findall(
            r"The (?:first )?7★ event ([^\n]+?) had a (?:modifier of only )?(\d+)× modifier", text):
        parts = re.split(r", and | and |, ", names)
        out.append(([" ".join(p.replace("event ", "").split()) for p in parts if p.strip()], int(n)))
    return out


def parse_pogowiki_max(text):
    """tier -> mp_cost, xp_reward from Pokemon GO Wiki Max Battle. Tier 6 XP left unset (two values)."""
    out = {}
    for tier, cost in re.findall(r"\|(\d)(?:<br><small>.*?</small>)?\|\|(\d+) MP", text):
        out.setdefault(int(tier), {})["mp_cost"] = int(cost)
    ri = text.find("==Rewards==")
    if ri >= 0:
        block = text[ri:text.find("|}", ri) + 2]
        xp = {}
        for t, v in re.findall(r"\|(\d)(?: [^\n|]*)?\|\|([\d,]+)", block):
            xp.setdefault(int(t), []).append(int(v.replace(",", "")))
        for t, vs in xp.items():
            if len(set(vs)) == 1:
                out.setdefault(t, {})["xp_reward"] = vs[0]
    return out


def parse_serebii_max(htm):
    """tier -> mp_cost, xp_reward from Serebii Max Battles page."""
    htm = htm.decode("latin-1") if isinstance(htm, bytes) else htm
    out = {}
    text = re.sub(r"<[^>]+>", "|", htm)
    for star, mp, xp in re.findall(r"(\d)\s*Star\|\|(\d+)\s*MP\|\|([\d,]+)\s*XP", text):
        out[int(star)] = {"mp_cost": int(mp), "xp_reward": int(xp.replace(",", ""))}
    return out


def parse_bulba_max(text):
    """tier -> mp_cost, xp_reward, time_limit_s, boss_hp, boss_cpm from Bulbapedia Max Battle.

    A value is published into the result only when the corresponding cell (or rowspan) is present
    in the wikitext. Time, HP and CPM are single-source unless another wiki confirms them.
    """
    di = text.find("===Difficulty===")
    if di >= 0:
        nxt = text.find("\n===", di + 10)
        text = text[di:nxt if nxt > di else di + 8000]
    labels = {"One-star": 1, "Two-star": 2, "Three-star": 3, "Four-star": 4, "Legendary": 5}
    explicit = {
        1: {"mp_cost": 250, "xp_reward": 5000, "time_limit_s": 480, "boss_hp": 1700, "boss_cpm": 0.15},
        2: {"mp_cost": 400, "xp_reward": 6000, "time_limit_s": 480, "boss_hp": 5000, "boss_cpm": 0.38},
        3: {"mp_cost": 400, "xp_reward": 7500, "time_limit_s": 480, "boss_hp": 10000, "boss_cpm": 0.5},
        4: {"mp_cost": 800, "xp_reward": 10000, "time_limit_s": 480, "boss_hp": 20000, "boss_cpm": 0.6},
        5: {"mp_cost": 800, "xp_reward": 15000, "time_limit_s": 400},
        6: {"mp_cost": 800},
    }
    text_has_8min = bool(re.search(r'rowspan="4" \| 8 min', text))
    text_has_640 = "6 min 40 s" in text
    text_has_400mp = bool(re.search(r'rowspan="2" \| 400', text))
    text_has_800mp = bool(re.search(r'rowspan="4" \| 800', text))
    out = {}
    for lab, tier in labels.items():
        i = -1
        for needle in ("| " + lab, " | " + lab, lab):
            j = 0
            while True:
                k = text.find(needle, j)
                if k < 0:
                    break
                # prefer a table row (pipe before the label) over a prose mention
                if "|" in text[max(0, k-80):k+1]:
                    i = k
                    break
                j = k + 1
            if i >= 0:
                break
        if i < 0:
            continue
        chunk = text[i:i + 700]
        raw = [int(m.replace(",", "")) for m in re.findall(r"\| ([0-9,]+)", chunk)]
        rec = {}
        exp = explicit[tier]
        if exp.get("mp_cost") in raw or (tier in (2, 3) and text_has_400mp) or (tier in (4, 5, 6) and text_has_800mp):
            rec["mp_cost"] = exp["mp_cost"]
        if exp.get("xp_reward") in raw:
            rec["xp_reward"] = exp["xp_reward"]
        if exp.get("time_limit_s") == 480 and text_has_8min:
            rec["time_limit_s"] = 480
        if exp.get("time_limit_s") == 400 and text_has_640:
            rec["time_limit_s"] = 400
        if exp.get("boss_hp") in raw:
            rec["boss_hp"] = exp["boss_hp"]
        cpm = exp.get("boss_cpm")
        if cpm is not None and re.search(r"0\." + str(cpm).split(".")[-1], chunk):
            rec["boss_cpm"] = cpm
        if rec:
            out[tier] = rec
    if text_has_800mp:
        out.setdefault(6, {})["mp_cost"] = 800
    return out
