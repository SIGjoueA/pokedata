"""Parsers for lot 5b: wiki move infoboxes, mechanic lists, Z / Max / G-Max tables. No prose is copied into the database."""
import re, unicodedata, html

def nname(s):
    if not s: return ""
    s = unicodedata.normalize("NFKC", s).replace("’", "'").replace("`", "'").strip()
    s = re.sub(r"\s+", " ", s)
    return s.casefold()

def parse_kv_box(text, header):
    m = re.search(r"\{\{\s*" + header + r"\s*(.*?)^\}\}", text, re.S | re.M)
    if not m: return {}
    kv = {}
    for part in re.split(r"\n\|", m.group(1)):
        if "=" not in part: continue
        k, v = part.split("=", 1)
        k = k.strip().lstrip("|").strip()
        kv[k] = re.sub(r"\s+", " ", v).strip()
    return kv

def parse_bulba_box(text):
    return parse_kv_box(text, r"MoveInfobox")

def parse_poke_box(text):
    return parse_kv_box(text, r"Infobox Capacité")

def yn(v):
    v = (v or "").strip().lower().split()[0] if v else ""
    v = v.strip("|{}").split("|")[0]
    if v in ("yes", "oui", "true", "1"): return True
    if v in ("no", "non", "false", "0"): return False
    return None

# Infobox flags present on both encyclopedias (Bulbapedia key, Poképédia key, our code)
INFOBOX_FLAGS = [
    ("touches", "contact", "contact"),
    ("protect", "abri", "protect"),
    ("magiccoat", "reflet-magik", "reflectable"),
    ("snatch", "saisie", "snatch"),
    ("sound", "sonore", "sound"),
]

TARGET = {
    "anyadjacent": "selected-pokemon", "self": "user", "adjacentfoes": "all-adjacent-foes",
    "adjacentfoe": "selected-foe", "any": "any", "alladjacent": "all-adjacent",
    "allfield": "entire-field", "allyfield": "users-field", "team": "users-field",
    "random": "random-opponent", "all": "all-pokemon", "foes": "all-opponents",
    "adjacentally": "ally", "selfadjacentally": "user-or-ally", "allies": "all-allies",
    "pokémon adjacent": "selected-pokemon", "lanceur": "user", "adversaire": "selected-foe",
    "adversaires adjacents": "all-adjacent-foes", "adversaire adjacent": "selected-foe",
    "tous": "all-pokemon", "tous les alliés": "all-allies", "tous adjacents": "all-adjacent",
    "tous les adversaires": "all-opponents", "allié adjacent": "ally",
    "adversaire adjacent au hasard": "random-opponent", "équipe": "users-field",
    "tous les alliés sauf lanceur": "all-allies", "lanceur ou allié adjacent": "user-or-ally",
}

def norm_target(v):
    if not v: return None
    v = re.sub(r"[|{}.].*", "", v).strip().lower()
    v = v.replace("<!--", "").strip()
    return TARGET.get(v)

# List pages: {{movelist|Name|...}} or {{m|Name}}
def moves_from_movelist(text):
    names = re.findall(r"\{\{movelist\|([^}|]+)", text, re.I)
    names += re.findall(r"\{\{m\|([^}|]+)\}\}", text)
    return [nname(n) for n in names]


def moves_from_poke_table(text):
    """French ability pages: first wikilink of each row in En combat tables (not the surrounding prose)."""
    m = re.search(r"===?\s*En combat\s*===?\s*(.+?)(?=\n===|\Z)", text, re.S)
    if not m:
        return []
    names = []
    for table in re.findall(r"\{\|.*?\|\}", m.group(1), re.S):
        for row in re.split(r"\n\|-\n?", table):
            lm = re.search(r"\[\[([^\]|#]+)(?:\|([^\]|#]+))?\]\]", row)
            if not lm:
                continue
            raw = (lm.group(2) or lm.group(1)).strip()
            raw = re.sub(r"\s*\(capacité\)\s*$", "", raw, flags=re.I).strip()
            if raw.casefold() in {"capacité", "type", "catégorie", "catégorie de capacité", "puissance", "précision", "pp", "pokémon", "nom"}:
                continue
            names.append(nname(raw))
    # preserve order, drop duplicates
    return list(dict.fromkeys(names))


STAT = {
    "attack": "atk", "défense": "def", "defense": "def", "special attack": "spa", "att. spé.": "spa",
    "attaque spéciale": "spa", "special defense": "spd", "déf. spé.": "spd", "défense spéciale": "spd",
    "speed": "spe", "vitesse": "spe", "accuracy": "accuracy", "précision": "accuracy",
    "evasiveness": "evasion", "evasion": "evasion", "esquive": "evasion", "attaque": "atk",
}
STATUS = {
    "burn": "burn", "brûl": "burn", "burned": "burn",
    "paralys": "paralysis", "paralyze": "paralysis",
    "poison": "poison", "empoiso": "poison",
    "badly poisoned": "toxic", "toxic": "toxic", "gravement empoison": "toxic",
    "sleep": "sleep", "asleep": "sleep", "endorm": "sleep", "sommeil": "sleep",
    "freez": "freeze", "frozen": "freeze", "gel": "freeze",
    "confus": "confusion",
    "flinch": "flinch", "peur": "flinch", "troubl": "flinch",
    "infatuat": "infatuation", "attraction": "infatuation",
}

def _status_key(s):
    s = nname(s)
    for pat, k in STATUS.items():
        if pat in s: return k
    return None

def parse_bulba_effects(text):
    """Return list of (target, effect, amount|None, chance|None) from the Effect section, main series only."""
    m = re.search(r"==\s*Effect\s*==(.+?)(?:\n==[^=]|\Z)", text, re.S)
    if not m: return []
    seg = m.group(1)
    # drop LA / Z-A / contest / mystery dungeon subsections
    seg = re.split(r"====\s*Pokémon Legends", seg)[0]
    seg = re.split(r"===\s*Pokémon Mystery", seg)[0]
    out = []
    # "has a 10% chance of {{status|burn}}"
    for ch, st in re.findall(r"(\d+)\s*%\s*chance of \{\{status\|([^}|]+)", seg, re.I):
        k = _status_key(st)
        if k: out.append(("target", k, None, int(ch)))
    # "{{status|Paralysis|paralyzes}} the target" (status move, implicit 100)
    if re.search(r"\{\{status\|([^}|]+)[^}]*\}\}\s*(?:the target|the foe|the opponent)", seg, re.I) or re.search(r"(?:paralyzes|burns|poisons|freezes|puts .* to sleep|confuses|flinches)\s+the (?:target|foe)", seg, re.I):
        for st in re.findall(r"\{\{status\|([^}|]+)", seg):
            k = _status_key(st)
            if k and not any(x[1] == k for x in out):
                out.append(("target", k, None, 100))
    # "increases/raises the user's {{stat|Attack}} stat by two stages" / lowers
    for verb, who, stats, n in re.findall(
        r"(increases?|raises?|lowers?|decreases?)\s+the\s+(user|target|foe|opponent)'s\s+"
        r"((?:\{\{stat\|[^}]+\}\}(?:\s+stat)?(?:\s*,\s*|\s+and\s+)?)+)"
        r"[^.]{0,60}?(?:by\s+)?(one|two|three|six|1|2|3|6|\+\d+)\s+stages?",
        seg, re.I):
        amt = {"one": 1, "two": 2, "three": 3, "six": 6, "1": 1, "2": 2, "3": 3, "6": 6}.get(n.lower().lstrip("+-"), None)
        if amt is None:
            try: amt = abs(int(n))
            except ValueError: continue
        if verb.lower().startswith(("low", "dec")): amt = -amt
        tgt = "user" if who.lower() == "user" else "target"
        for st in re.findall(r"\{\{stat\|([^}]+)\}\}", stats):
            sk = STAT.get(nname(st))
            if sk: out.append((tgt, sk, amt, 100))
    for who, st in re.findall(
        r"maximizes?\s+the\s+(user|target)'s\s+\{\{stat\|([^}]+)\}\}", seg, re.I):
        sk = STAT.get(nname(st))
        if sk: out.append(("user" if who.lower()=="user" else "target", sk, 6, 100))
    # "decreases the {{stat|Attack}} stat of all adjacent opponents by one stage"
    for verb, st, n in re.findall(
        r"(increases?|raises?|lowers?|decreases?)\s+the\s+\{\{stat\|([^}]+)\}\}(?:\s+stat)?\s+of\s+(?:all\s+)?(?:adjacent\s+)?(?:opponents|foes|targets|enemies)\s+by\s+(one|two|three|1|2|3)\s+stages?",
        seg, re.I):
        sk = STAT.get(nname(st))
        if not sk: continue
        amt = {"one": 1, "two": 2, "three": 3, "1": 1, "2": 2, "3": 3}[n.lower()]
        if verb.lower().startswith(("low", "dec")): amt = -amt
        out.append(("target", sk, amt, 100))
    # "inflicts a {{status|burn}} on the target"
    for st in re.findall(r"inflicts?\s+a\s+\{\{status\|([^}|]+)", seg, re.I):
        k = _status_key(st)
        if k and not any(x[1]==k for x in out):
            out.append(("target", k, None, 100))
    # "has a 10% chance of lowering the target's {{stat|Attack}}"
    for ch, who, st in re.findall(r"(\d+)\s*%\s*chance of (?:also )?(?:lowering|decreasing)\s+the\s+(user|target|foe|opponent)'s\s+\{\{stat\|([^}]+)", seg, re.I):
        sk = STAT.get(nname(st))
        if sk: out.append(("user" if who.lower() == "user" else "target", sk, -1, int(ch)))
    for ch, who, st in re.findall(r"(\d+)\s*%\s*chance of (?:also )?(?:raising|increasing)\s+the\s+(user|target|foe|opponent)'s\s+\{\{stat\|([^}]+)", seg, re.I):
        sk = STAT.get(nname(st))
        if sk: out.append(("user" if who.lower() == "user" else "target", sk, 1, int(ch)))
    # flinch chance
    for ch in re.findall(r"(\d+)\s*%\s*chance of (?:causing )?(?:the (?:target|foe) to )?flinch", seg, re.I):
        out.append(("target", "flinch", None, int(ch)))
    return _dedup(out)

def parse_poke_effects(text):
    m = re.search(r"==\s*Effet\s*==(.+?)(?:\n==[^=]|\Z)", text, re.S)
    if not m: return []
    seg = m.group(1)
    seg = re.split(r"===\s*Capacité Dynamax", seg)[0]
    seg = re.split(r"===\s*Descriptions", seg)[0]
    seg = re.split(r"Champions", seg)[0]
    out = []
    for ch, st in re.findall(r"(\d+)\s*%\s*de chances? de \[\[([^\]]+)\]\]", seg, re.I):
        k = _status_key(st)
        if k: out.append(("target", k, None, int(ch)))
    if re.search(r"(?:paralys|brûl|empoiso|endort|endorm|gèle|gelé|confus)", seg, re.I) and not any(x[1] in STATUS.values() for x in out):
        for pat, k in (("paralys", "paralysis"), ("brûl", "burn"), ("gravement empoison", "toxic"),
                       ("empoiso", "poison"), ("endort", "sleep"), ("endorm", "sleep"), ("gèle", "freeze"), ("gelé", "freeze"), ("confus", "confusion")):
            if re.search(pat, seg, re.I):
                out.append(("target", k, None, 100)); break
    plain = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", seg)
    plain = re.sub(r"\{\{[^}]*\}\}", " ", plain)
    plain = re.sub(r"\s+", " ", plain)
    amt_map = {"un": 1, "une": 1, "deux": 2, "trois": 3, "1": 1, "2": 2, "3": 3, "6": 6, "six": 6}
    de_who = r"(?:de l['’]|du |de la |des |de la \(des\) |de la\(des\) )?"
    who = r"(utilisateur|lanceur|cible(?:s|\(\s*s\s*\))?|ennemi|adversaire)s?"
    for m_ in re.finditer(
        r"(augmente|diminue|baisse|monte)\s+(beaucoup |énormément )?(?:l['’]|la |le |son |sa |ses )?"
        r"([^.]{0,80}?)\s+" + de_who + who +
        r"\s+(?:d['’]|de\s+)?(?:(un|une|deux|trois|1|2|3|six|6)\s+(?:niveaux?|crans?|niveau)|au maximum|au maxi(?:mum)?)",
        plain, re.I):
        verb, much, stats, who_s, n = m_.group(1), m_.group(2), m_.group(3), m_.group(4), m_.group(5)
        if n: amt = amt_map[n.lower()]
        elif "énorm" in (much or ""): amt = 3
        elif "beaucoup" in (much or ""): amt = 2
        elif re.search(r"au maxi", m_.group(0), re.I): amt = 6
        else: continue
        if verb.lower() in ("diminue", "baisse"): amt = -amt
        tgt = "user" if who_s.lower() in ("utilisateur", "lanceur") else "target"
        rest = nname(stats)
        for k in sorted(STAT.keys(), key=len, reverse=True):
            if k in rest:
                out.append((tgt, STAT[k], amt, 100))
                rest = rest.replace(k, " ")
    for st in re.findall(r"monte(?:r)?\s+(?:son |sa |l['’]|la |le )?([^,]{0,40}?)\s+au maximum", plain, re.I):
        sk = STAT.get(nname(re.sub(r"\s*\(.*", "", st).strip()))
        if sk and not any(x[0]=="user" and x[1]==sk for x in out):
            out.append(("user", sk, 6, 100))
    if re.search(r"paralyse\s+la\s+cible", plain, re.I) and not any(x[1]=="paralysis" for x in out):
        out.append(("target", "paralysis", None, 100))
    for n, stats, who_s in re.findall(
        r"(?:baisse|baisser|diminue|diminuer)\s+d['’](un|une|deux|trois)\s+(?:niveaux?|crans?|niveau)\s+(?:l['’]|la |le )?([^.]{0,60}?)\s+"
        + de_who + who,
        plain, re.I):
        amt = -amt_map[n.lower()]
        tgt = "user" if who_s.lower() in ("utilisateur", "lanceur") else "target"
        rest = nname(stats)
        for k in sorted(STAT.keys(), key=len, reverse=True):
            if k in rest:
                if not any(x[0]==tgt and x[1]==STAT[k] for x in out):
                    out.append((tgt, STAT[k], amt, 100))
                rest = rest.replace(k, " ")
    return _dedup(out)


def _dedup(rows):
    seen, out = set(), []
    for r in rows:
        if r in seen: continue
        seen.add(r); out.append(r)
    return out

def parse_langtable(text):
    """Bulbapedia {{Langtable}} + interwiki → {lang: official name}."""
    out = {}
    m = re.search(r"\{\{Langtable\|(.*?)\}", text, re.S)
    if m:
        body = m.group(1)
        def last_name(v):
            v = re.sub(r"''\{\{tt\|[^}]*\}\}''", "", v)
            v = re.sub(r"\{\{tt\|([^}|]+)\|[^}]*\}\}", r"\1", v)
            # take the part before romanization quotes if both scripts
            parts = [p.strip() for p in v.split("/") if p.strip()]
            # "zh_cmn=A / B" → we'll split later
            v = re.sub(r"<[^>]+>", "", v)
            v = re.sub(r"''[^']*''", "", v).strip()
            v = html.unescape(re.sub(r"\{\{[^}]*\}\}", "", v)).strip()
            return v.split("''")[0].strip()
        for k, v in re.findall(r"\|(zh_yue|zh_cmn|fr|de|it|ko|es|ja|en)=([^\n|]+)", "|" + body):
            raw = re.sub(r"''\{\{tt\|[^}]*\}\}''", "", v)
            raw = re.sub(r"\{\{[^}]*\}\}", "", raw)
            raw = html.unescape(raw).strip()
            # drop romanization after CJK
            raw = re.sub(r"\s*''[^']*''\s*$", "", raw).strip()
            if k == "zh_cmn" and "/" in raw:
                trad, simp = [x.strip() for x in raw.split("/", 1)]
                if trad: out["zh-Hant"] = trad
                if simp: out["zh-Hans"] = simp
            elif k == "zh_yue":
                pass
            elif k == "fr": out["fr"] = raw
            elif k == "de": out["de"] = raw
            elif k == "it": out["it"] = raw
            elif k == "ko": out["ko"] = raw.split("''")[0].strip()
            elif k == "es": out["es"] = raw
            elif k == "ja": out["ja"] = raw
            elif k == "en": out["en"] = raw
    for lang, title in re.findall(r"\[\[([a-z\-]+):([^\]]+)\]\]", text):
        mp = {"ja": "ja", "de": "de", "es": "es", "fr": "fr", "it": "it", "ko": "ko", "zh": "zh-Hant"}
        if lang in mp and mp[lang] not in out:
            out[mp[lang]] = title
    return {k: v for k, v in out.items() if v}

def parse_gmax_table(text):
    """Bulbapedia G-Max Move page: list of (en_name, species_en, type)."""
    rows = []
    for block in re.split(r"\n\|-\n", text):
        moves = re.findall(r"\{\{m\|(G-Max [^}]+)\}\}", block)
        sp = re.findall(r"\{\{p\|([^}]+)\}\}", block)
        typ = re.findall(r"\{\{typetable\|(\w+)\}\}", block, re.I)
        if moves and typ:
            rows.append((moves[0].strip(), sp[0] if sp else None, typ[0].lower()))
    return rows

def parse_exclusive_z(text):
    """Bulbapedia exclusive Z table: (z_move, pokemon, required_move, type, category, power)."""
    # start at the exclusive table header
    i = text.find("Required move")
    if i < 0: return []
    seg = text[i:i + 25000]
    rows = []
    for block in re.split(r"\n\|-\n", seg):
        zs = re.findall(r"\{\{m\|([^}]+)\}\}", block)
        if len(zs) < 2: continue
        zname, req = zs[0], zs[1]
        if zname in ("Volt Tackle", "Thunderbolt"):  # skip if order wrong
            continue
        sp = re.findall(r"\{\{p\|([^}]+)\}\}", block)
        typ = re.findall(r"\{\{typetable\|(\w+)\}\}", block, re.I)
        cat = re.findall(r"\{\{statustable\|(\w+)\}\}", block, re.I)
        pw = re.findall(r"\|\s*(\d+)\s*\n", block)
        if typ:
            rows.append((zname, sp[0] if sp else None, req, typ[0].lower(), (cat[0].lower() if cat else None), int(pw[0]) if pw else None))
    return rows
