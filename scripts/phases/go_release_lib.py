# Parsers and form mapping for lot 4b-2 (go_release). Developed here, then copied into phase4b2.py.
import collections, csv, json, re
from pathlib import Path

ROOT = Path("/workspace/pokedata")
MONTHS_EN = {n: i for i, n in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
MONTHS_EN.update({n[:3]: i for n, i in list(MONTHS_EN.items())})
MONTHS_FR = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
             "juillet": 7, "août": 8, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
             "décembre": 12, "decembre": 12}

def strip_comments(t):
    return re.sub(r"(?s)<!--.*?-->", "", t)

def templates(text, name):
    """Balanced {{name ...}} templates; name may be 'MSP/GO' or 'lop/shiny/GO'."""
    res, i, token = [], 0, "{{" + name
    while True:
        i = text.find(token, i)
        if i < 0:
            return res
        depth, j = 0, i
        while j < len(text):
            if text.startswith("{{", j):
                depth += 1; j += 2; continue
            if text.startswith("}}", j):
                depth -= 1; j += 2
                if depth == 0:
                    break
                continue
            j += 1
        res.append(text[i:j]); i = j

def parse_date(s, year=None):
    """Return YYYY-MM-DD or None. Takes the first calendar day if a range is given."""
    if not s:
        return None
    s = re.sub(r"&nbsp;|&thinsp;", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\{\{Nth\|(\d+)\}\}", r"\1", s)
    s = re.sub(r"[–—−]", "-", s)
    s = re.sub(r"\s+", " ", s).strip(" \t.|")
    # English: "Jul 6, 2016" / "July 6th 2016" / "March 25, 2018"
    m = re.search(
        r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
        r"Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+"
        r"(\d{1,2})(?:st|nd|rd|th)?(?:\s*(?:-|to|–)\s*\d{1,2}(?:st|nd|rd|th)?)?,?\s*(\d{4})?",
        s, re.I)
    if m:
        y = int(m.group(3) or year or 0)
        if y:
            return f"{y:04d}-{MONTHS_EN[m.group(1).lower()[:3]]:02d}-{int(m.group(2)):02d}"
    # French: "6 juillet" / "6 juillet 2016" / "12 décembre"
    m = re.search(
        r"\b(\d{1,2})(?:\s*er)?\s+(janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|"
        r"septembre|octobre|novembre|décembre|decembre)\s*(\d{4})?", s, re.I)
    if m:
        y = int(m.group(3) or year or 0)
        if y:
            return f"{y:04d}-{MONTHS_FR[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    # "2019-07-22"
    m = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", s)
    if m:
        return m.group(0)
    return None

# -------------------- form mapping --------------------
CODE_BY_DEX = {
    # Castform
    (351, "S"): "351-sunny", (351, "R"): "351-rainy", (351, "H"): "351-snowy",
    # Burmy / Wormadam
    (412, "G"): "412-sandy", (412, "S"): "412-trash",
    (413, "G"): "413-sandy", (413, "S"): "413-trash",
    # Shellos / Gastrodon
    (422, "E"): "422-east", (423, "E"): "423-east",
    # Cherrim
    (421, "S"): "421-sunshine",
    # Rotom
    (479, "O"): "479-heat", (479, "W"): "479-wash", (479, "R"): "479-frost",
    (479, "F"): "479-fan", (479, "L"): "479-mow",
    # Deoxys
    (386, "A"): "386-attack", (386, "D"): "386-defense", (386, "S"): "386-speed",
    # Shaymin, Giratina, Dialga, Palkia
    (492, "S"): "492-sky", (487, "O"): "487-origin", (483, "O"): "483-origin", (484, "O"): "484-origin",
    # Basculin
    (550, "B"): "550-blue-striped", (550, "W"): "550-white-striped",
    # Darmanitan
    (555, "Z"): "555-zen", (555, "G"): "555-galar-standard", (555, "GZ"): "555-galar-zen",
    # Deerling / Sawsbuck
    (585, "S"): "585-summer", (585, "A"): "585-autumn", (585, "W"): "585-winter",
    (586, "S"): "586-summer", (586, "A"): "586-autumn", (586, "W"): "586-winter",
    # Tornadus family
    (641, "T"): "641-therian", (642, "T"): "642-therian", (645, "T"): "645-therian", (905, "T"): "905-therian",
    # Kyurem, Keldeo, Meloetta
    (646, "B"): "646-black", (646, "W"): "646-white", (647, "R"): "647-resolute", (648, "P"): "648-pirouette",
    # Genesect drives (confirmed by Bulbapedia notes: R=Burn, B=Douse, Y=Shock, W=Chill)
    (649, "R"): "649-burn", (649, "B"): "649-douse", (649, "Y"): "649-shock", (649, "W"): "649-chill",
    # Flabébé line (default red)
    **{(d, c): f"{d}-{n}" for d in (669, 670, 671) for c, n in (("B", "blue"), ("O", "orange"), ("W", "white"), ("Y", "yellow"))},
    # Furfrou
    **{(676, c): f"676-{n}" for c, n in (("Da", "dandy"), ("De", "debutante"), ("Di", "diamond"), ("He", "heart"),
                                          ("Ka", "kabuki"), ("La", "la-reine"), ("Ma", "matron"), ("Ph", "pharaoh"), ("St", "star"))},
    # Aegislash, Pumpkaboo, Gourgeist
    (681, "B"): "681-blade",
    (710, "La"): "710-large", (710, "Sm"): "710-small", (710, "Su"): "710-super",
    (711, "La"): "711-large", (711, "Sm"): "711-small", (711, "Su"): "711-super",
    # Zygarde, Hoopa
    (718, "T"): "718-10", (718, "C"): "718-complete", (720, "U"): "720-unbound",
    # Oricorio, Lycanroc, Wishiwashi
    (741, "Pa"): "741-pau", (741, "Po"): "741-pom-pom", (741, "Se"): "741-sensu",
    (745, "Md"): "745", (745, "Mn"): "745-midnight", (745, "D"): "745-dusk",
    (746, "S"): "746-school",
    # Minior cores (empty code = meteor / default 774)
    **{(774, c): f"774-{n}" for c, n in (("R", "red"), ("O", "orange"), ("Y", "yellow"), ("G", "green"),
                                          ("B", "blue"), ("I", "indigo"), ("V", "violet"))},
    # Mimikyu, Necrozma
    (778, "B"): "778-busted", (800, "DM"): "800-dusk", (800, "DW"): "800-dawn",
    # Cramorant, Toxtricity, Sinistea
    (845, "Go"): "845-gorging", (845, "Gu"): "845-gulping",
    (849, "A"): "849", (849, "L"): "849-low-key",
    (854, "A"): "854-antique", (855, "A"): "855-antique",
    # Morpeko, Zacian, Zamazenta, Urshifu
    (877, "H"): "877-hangry", (888, "C"): "888-crowned", (889, "C"): "889-crowned",
    (892, "R"): "892-rapid-strike",
    # Oinkologne, Maushold, Squawkabilly, Tatsugiri, Dudunsparce
    (916, "f"): "916-female", (925, "T"): "925-family-of-three",
    (931, "B"): "931-blue-plumage", (931, "W"): "931-white-plumage", (931, "Y"): "931-yellow-plumage",
    (978, "D"): "978-droopy", (978, "S"): "978-stretchy", (982, "T"): "982-three-segment",
    (1012, "A"): "1012-artisan", (1013, "M"): "1013-masterpiece",
    # Paldean Tauros / Wooper
    (128, "PA"): "128-paldea-aqua-breed", (128, "PB"): "128-paldea-blaze-breed", (128, "PC"): "128-paldea-combat-breed",
    (194, "P"): "194-paldea",
    # Armored Mewtwo: no form in `form`
    (150, "A"): None,
}
# Vivillon / Scatterbug / Spewpa patterns
_VIV = {"Arc": "archipelago", "Con": "continental", "Ele": "elegant", "Fan": "fancy", "Gar": "garden",
        "Hig": "high-plains", "Icy": "icy-snow", "Jun": "jungle", "Mar": "marine", "Mod": "modern",
        "Mon": "monsoon", "Oce": "ocean", "Pok": "poke-ball", "Pol": "polar", "Riv": "river",
        "San": "sandstorm", "Sav": "savanna", "Sun": "sun", "Tun": "tundra", "Mea": "meadow"}
for dex in (664, 665, 666):
    for c, n in _VIV.items():
        fid = f"{dex}-{n}"
        # meadow / icy-snow may be the default for 666
        CODE_BY_DEX[(dex, c)] = fid

# Unown
for ch in "BCDEFGHIJKLMNOPQRSTUVWXYZ":
    CODE_BY_DEX[(201, ch)] = f"201-{ch.lower()}"
CODE_BY_DEX[(201, "A")] = "201"
CODE_BY_DEX[(201, "Ex")] = "201-exclamation"  # if used
# exclamation / question often use ! and ? in other wikis, not MSP codes

MEGA_CODE = {"M": "mega", "MX": "mega-x", "MY": "mega-y", "MZ": "mega-z"}

def load_catalog():
    forms = list(csv.DictReader(open(ROOT / "db/data/form.csv")))
    by_id = {r["id"]: r for r in forms}
    by_dex = collections.defaultdict(list)
    default = {}
    for r in forms:
        by_dex[int(r["species_id"])].append(r)
        if r["is_default"] in ("1", 1):
            default[int(r["species_id"])] = r["id"]
    names = collections.defaultdict(dict)  # (lang) -> text -> species_id (lower)
    form_names = {}
    with open(ROOT / "db/data/translation.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["field"] == "name" and r["entity_type"] == "species" and not r["game_id"]:
                names[r["language_id"]][r["text"].lower()] = int(r["entity_id"])
            if r["field"] == "form_name" and r["entity_type"] == "form" and r["language_id"] in ("en", "fr") and not r["game_id"]:
                form_names[(r["entity_id"], r["language_id"])] = r["text"]
    slugs = {int(r["species_id"]): r["slug"] for r in forms if r["is_default"] in ("1", 1)}
    go_forms = {r["form_id"] for r in csv.DictReader(open(ROOT / "db/data/go_pokemon.csv")) if not r.get("valid_to")}
    return {"forms": by_id, "by_dex": by_dex, "default": default, "names": names, "form_names": form_names,
            "slugs": slugs, "go_forms": go_forms}

def map_msp(cat, dex, code, label=""):
    """Map a Bulbapedia MSP/GO code to a form_id, or None if unknown / no form."""
    code, label = code or "", (label or "").strip()
    # flags in the "label" slot
    if re.search(r"(shadow|dynamax|gigantamax)\s*=\s*yes", label, re.I):
        label = re.sub(r"(shadow|dynamax|gigantamax)\s*=\s*yes\|?", "", label, flags=re.I).strip(" |")
    lab = re.sub(r"(?i)\b(form|forme|style|mode|cloak|variety|breed)\b", "", label).lower()
    lab = lab.replace("alolan", "alola").replace("galarian", "galar").replace("hisuian", "hisui").replace("paldean", "paldea")
    if (dex, code) in CODE_BY_DEX:
        fid = CODE_BY_DEX[(dex, code)]
        return fid if (fid is None or fid in cat["forms"]) else None
    if code in MEGA_CODE:
        suf = MEGA_CODE[code]
        fid = f"{dex}-{suf}"
        return fid if fid in cat["forms"] else None
    if code == "P" and dex in (382, 383):
        fid = f"{dex}-primal"
        return fid if fid in cat["forms"] else None
    if code in ("GMax", "RGMax"):
        return None
    if code in ("!", "Ex"):
        return "201-exclamation" if dex == 201 else None
    if code in ("?", "Qe"):
        return "201-question" if dex == 201 else None
    if code.lower() == "f" and f"{dex}-female" in cat["forms"]:
        return f"{dex}-female"
    # regional generic, when the species actually has that form
    regional = {"A": "alola", "G": "galar", "H": "hisui"}.get(code)
    if regional:
        fid = f"{dex}-{regional}"
        if fid in cat["forms"]:
            return fid
    if "alola" in lab:
        return f"{dex}-alola" if f"{dex}-alola" in cat["forms"] else None
    if "galar" in lab:
        return f"{dex}-galar" if f"{dex}-galar" in cat["forms"] else None
    if "hisui" in lab:
        return f"{dex}-hisui" if f"{dex}-hisui" in cat["forms"] else None
    if not code:
        return cat["default"].get(dex)
    # last resort: unique form whose id suffix equals the lowercased code
    cand = [r["id"] for r in cat["by_dex"].get(dex, []) if r["id"].endswith("-" + code.lower())]
    return cand[0] if len(cand) == 1 else None

# Fandom ci= / form= tokens → our suffix (applied after species is known)
CI_SUFFIX = {
    "alolan": "alola", "galarian": "galar", "hisuian": "hisui", "paldean": "paldea",
    "sunny": "sunny", "rainy": "rainy", "snowy": "snowy",
    "sandy": "sandy", "trash": "trash", "plant": None,  # default
    "east": "east", "west": None,
    "heat": "heat", "wash": "wash", "frost": "frost", "fan": "fan", "mow": "mow",
    "attack": "attack", "defense": "defense", "speed": "speed",
    "sky": "sky", "origin": "origin", "originel": "origin", "altered": None, "altered forme": None,
    "blue-striped": "blue-striped", "white-striped": "white-striped", "red-striped": None,
    "zen": "zen", "galarian zen": "galar-zen",
    "summer": "summer", "autumn": "autumn", "winter": "winter", "spring": None,
    "therian": "therian", "incarnate": None, "avatar": None, "totémique": "therian", "totemic": "therian",
    "black": "black", "white": "white", "resolute": "resolute", "pirouette": "pirouette", "aria": None,
    "burn": "burn", "chill": "chill", "douse": "douse", "shock": "shock",
    "blue": "blue", "orange": "orange", "yellow": "yellow",
    "dandy": "dandy", "debutante": "debutante", "diamond": "diamond", "heart": "heart",
    "kabuki": "kabuki", "la reine": "la-reine", "la-reine": "la-reine", "matron": "matron",
    "pharaoh": "pharaoh", "star": "star",
    "blade": "blade", "shield": None,
    "large": "large", "small": "small", "super": "super", "jumbo": "super", "average": None, "medium": None,
    "10percent": "10", "10%": "10", "complete": "complete", "50percent": None, "50%": None,
    "unbound": "unbound",
    "pa'u": "pau", "pau": "pau", "pom-pom": "pom-pom", "pompom": "pom-pom", "sensu": "sensu", "baile": None,
    "midday": None, "midnight": "midnight", "dusk": "dusk",
    "school": "school",
    "red core": "red", "orange core": "orange", "yellow core": "yellow", "green core": "green",
    "blue core": "blue", "indigo core": "indigo", "violet core": "violet",
    "busted": "busted", "dusk mane": "dusk", "dawn wings": "dawn",
    "gorging": "gorging", "gulping": "gulping",
    "lowkey": "low-key", "low-key": "low-key", "low key": "low-key", "amped": None,
    "antique": "antique", "phony": None, "counterfeit": None,
    "hangry": "hangry", "crowned": "crowned", "crowned sword": "crowned", "crowned shield": "crowned",
    "rapid-strike": "rapid-strike", "rapid strike": "rapid-strike", "single-strike": None,
    "female": "female", "male": None,
    "family of three": "family-of-three", "family-of-three": "family-of-three", "three": "family-of-three",
    "blue-plumage": "blue-plumage", "white-plumage": "white-plumage", "yellow-plumage": "yellow-plumage",
    "droopy": "droopy", "stretchy": "stretchy", "curly": None,
    "three-segment": "three-segment", "two-segment": None,
    "artisan": "artisan", "masterpiece": "masterpiece",
    "roaming": "roaming", "chest": None,
    "sunshine": "sunshine",
    "paldea aqua": "paldea-aqua-breed", "paldea blaze": "paldea-blaze-breed", "paldea combat": "paldea-combat-breed",
    "aqua breed": "paldea-aqua-breed", "blaze breed": "paldea-blaze-breed", "combat breed": "paldea-combat-breed",
    "combat": "paldea-combat-breed", "blaze": "paldea-blaze-breed", "aqua": "paldea-aqua-breed",
    "alola": "alola", "alola form": "alola", "galar": "galar", "galar form": "galar", "galarian form": "galar",
    "hisui": "hisui", "hisuian form": "hisui", "paldea": "paldea",
    "active": "active", "meadow": "meadow",
    "dusk mane": "dusk", "dawn wings": "dawn",
    "rapid": "rapid-strike", "white-striped": "white-striped", "white striped": "white-striped",
    "blue plumage": "blue-plumage", "white plumage": "white-plumage", "yellow plumage": "yellow-plumage",
}
# Vivillon pattern names
for n in _VIV.values():
    CI_SUFFIX[n.replace("-", " ")] = n
    CI_SUFFIX[n] = n

def apply_suffix(cat, dex, suffix):
    if not suffix:
        return cat["default"].get(dex)
    # Galarian Darmanitan is 555-galar-standard, not 555-galar
    if dex == 555 and suffix == "galar":
        return "555-galar-standard" if "555-galar-standard" in cat["forms"] else None
    if dex == 550 and suffix == "white":
        return "550-white-striped"
    if dex == 550 and suffix == "blue":
        return "550-blue-striped"
    if dex == 931 and suffix in ("white", "blue", "yellow"):
        return f"931-{suffix}-plumage" if f"931-{suffix}-plumage" in cat["forms"] else None
    if dex == 128 and suffix == "paldea":
        return None  # need the specific breed
    fid = f"{dex}-{suffix}"
    if fid in cat["forms"]:
        return fid
    # try inserting -standard for galarian forms like this
    if suffix == "galar" and f"{dex}-galar-standard" in cat["forms"]:
        return f"{dex}-galar-standard"
    return None

def map_fandom(cat, name, dex=None, extras=None):
    extras = extras or {}
    if dex is None:
        dex = lookup_name(cat, name, "en")
    if dex is None:
        return None
    if extras.get("mega") in ("t", "yes", "1") or extras.get("primal") in ("t", "yes", "1"):
        ct = (extras.get("ct") or "").lower()
        if "z" in ct or extras.get("mega") == "z":
            for suf in ("mega-z", "mega-x"):
                if f"{dex}-{suf}" in cat["forms"]:
                    return f"{dex}-{suf}"
        # X/Y from name or ci
        ci = (extras.get("ci") or extras.get("form") or "").lower()
        if " x" in (" " + ci + " " + (name or "").lower() + " ") or ci.endswith(" x"):
            return f"{dex}-mega-x" if f"{dex}-mega-x" in cat["forms"] else None
        if " y" in (" " + ci + " " + (name or "").lower() + " ") or ci.endswith(" y"):
            return f"{dex}-mega-y" if f"{dex}-mega-y" in cat["forms"] else None
        if extras.get("primal") in ("t", "yes", "1") or "primal" in ci:
            return f"{dex}-primal" if f"{dex}-primal" in cat["forms"] else None
        return f"{dex}-mega" if f"{dex}-mega" in cat["forms"] else None
    if extras.get("gigantamax") in ("t", "yes", "1"):
        return None
    raw = " ".join(filter(None, [extras.get("ci"), extras.get("form"), extras.get("f")])).lower()
    raw = re.sub(r"\bshiny\b", " ", raw)
    raw = re.sub(r"^.*?(\b(alolan|galarian|hisuian|paldean)\b)", r"\1", raw) if re.search(r"alolan|galarian|hisuian|paldean", raw) else raw
    # "Minior green core", "Rotom frost", "Furfrou heart", "Unown H", "Zygarde 10percent"
    raw = re.sub(r"^[a-z0-9' \-]+?(?=\s+(alolan|galarian|hisuian|paldean|core|striped|form|style|drive)\b)", "", raw).strip() or raw
    # drop leading species name
    nm = (name or "").lower()
    if nm and raw.startswith(nm):
        raw = raw[len(nm):].strip(" -")
    raw = raw.replace("ci=", "").strip()
    if raw in ("", "none"):
        return cat["default"].get(dex)
    # Unown
    if dex == 201:
        m = re.search(r"\b([a-z])\b", raw)
        if "!" in raw or "exclamation" in raw:
            return "201-exclamation"
        if "?" in raw or "question" in raw:
            return "201-question"
        if m:
            return "201" if m.group(1) == "a" else f"201-{m.group(1)}"
    if dex == 982 and raw == "three":
        return apply_suffix(cat, dex, "three-segment")
    # try CI_SUFFIX, longest key first
    for k in sorted(CI_SUFFIX, key=len, reverse=True):
        if k and (raw == k or raw.endswith(" " + k) or k in raw.split() or raw.replace("-", " ") == k):
            return apply_suffix(cat, dex, CI_SUFFIX[k])
    # pattern "color core"
    m = re.search(r"\b(red|orange|yellow|green|blue|indigo|violet)\s+core\b", raw)
    if m and dex == 774:
        return apply_suffix(cat, dex, m.group(1))
    return cat["default"].get(dex) if not raw else None

def lookup_name(cat, name, lang="en"):
    if not name:
        return None
    n = name.strip().lower().replace("’", "'").replace("é", "e")
    table = {k.replace("é", "e").replace("’", "'"): v for k, v in cat["names"].get(lang, {}).items()}
    if n in table:
        return table[n]
    # strip regional suffix in FR / EN
    n2 = re.sub(r"\s+(d['’]alola|de galar|de hisui|de paldea|alolan|galarian|hisuian|paldean)$", "", n)
    n2 = re.sub(r"^(méga-|mega-|primo-)", "", n2)
    return table.get(n2)

def parse_p_template(tmpl):
    """Parse {{P|Name|dex|type|...|ci=...|mega=t|a=n}} or {{PS|...}}."""
    inner = tmpl.strip()
    if inner.startswith("{{"):
        inner = inner[2:]
    if inner.endswith("}}"):
        inner = inner[:-2]
    parts, cur, depth = [], "", 0
    i = 0
    # skip template name
    bar = inner.find("|")
    if bar < 0:
        return {}
    rest = inner[bar + 1:]
    cur = ""
    depth = 0
    for ch in rest:
        if ch == "{" :
            depth += 1; cur += ch
        elif ch == "}":
            depth -= 1; cur += ch
        elif ch == "|" and depth == 0:
            parts.append(cur); cur = ""
        else:
            cur += ch
    parts.append(cur)
    kw, pos = {}, []
    for p in parts:
        if "=" in p:
            k, v = p.split("=", 1)
            kw[k.strip()] = v.strip()
        else:
            pos.append(p.strip())
    name = pos[0] if pos else kw.get("1")
    dex = None
    if len(pos) > 1 and re.fullmatch(r"\d{1,4}", pos[1] or ""):
        dex = int(pos[1])
    return {"name": name, "dex": dex, "extras": kw, "pos": pos}

# -------------------- parsers --------------------
def parse_bulba_availability(text, cat):
    """First-release dates from the main table, plus unreleased lists and mega table."""
    text = strip_comments(text)
    out = []  # dicts: form_id, variant, date, flags
    unreleased = []
    body = text
    m = re.search(r"(?s)==List of Pokémon by date==(.*?)===Unreleased Pokémon===", text)
    if m:
        body = m.group(1)
    # table rows: date cell then MSP cells
    rows = re.split(r"\n\|-\s*(?:style=background:#FFF)?\s*\n", body)
    for row in rows:
        cells = [c.strip() for c in re.split(r"\n\|\s*", "\n" + row) if c.strip()]
        if not cells:
            continue
        date = None
        for c in cells[:3]:
            date = parse_date(re.sub(r"\[\[File:.*?\]\]", "", c).split("<br>")[0])
            if date:
                break
        if not date:
            continue
        blob = "\n".join(cells)
        for tmpl in templates(blob, "MSP/GO"):
            flags = re.findall(r"(shadow|dynamax|gigantamax)\s*=\s*yes", tmpl, re.I)
            mm = re.match(r"\{\{MSP/GO\|(?:size=\d+\|)?(\d{3,4})\s*([A-Za-z0-9!?]*)\|([^}|]*)(?:\|([^}]*))?", tmpl)
            if not mm:
                # sometimes size= comes after
                mm = re.search(r"\|(\d{3,4})\s*([A-Za-z0-9!?]*)\|([^}|]*)", tmpl)
                if not mm:
                    out.append({"raw": tmpl, "date": date, "unmapped": True}); continue
                dex, code, name = int(mm.group(1)), mm.group(2), mm.group(3)
                label = ""
            else:
                dex, code, name, label = int(mm.group(1)), mm.group(2), mm.group(3), mm.group(4) or ""
            if flags:
                # shadow/dmax icons on a sprite in the availability page are not first-release of that variant
                pass
            if code in ("GMax", "RGMax") or "gigantamax=yes" in tmpl.lower():
                continue
            fid = map_msp(cat, dex, code, label or name)
            variant = "mega" if (fid and ("-mega" in fid or fid.endswith("-primal"))) else "normal"
            rec = {"form_id": fid, "dex": dex, "code": code, "name": name, "date": date, "variant": variant,
                   "unmapped": fid is None}
            out.append(rec)
    # unreleased species + forms
    u = re.search(r"(?s)===Unreleased Pokémon===(.*?)===Mega Evolution", text)
    if u:
        for tmpl in templates(u.group(1), "MSP/GO") + templates(u.group(1), "MS"):
            mm = re.search(r"\|(\d{3,4})([A-Za-z0-9]*)\|", tmpl) or re.search(r"\|(\d{3,4})\|", tmpl)
            if not mm:
                continue
            dex = int(mm.group(1))
            code = mm.group(2) if mm.lastindex and mm.lastindex >= 2 else ""
            formp = re.search(r"form=([A-Za-z])", tmpl)
            fid = map_msp(cat, dex, code or (formp.group(1) if formp else ""), "")
            if fid is None:
                fid = cat["default"].get(dex)
            unreleased.append({"form_id": fid, "dex": dex, "code": code, "raw": tmpl[:80]})
    # mega table
    meg = re.search(r"(?s)===Mega Evolution and Primal Reversion===(.*?)===Fusions===", text)
    mega_rows = []
    if meg:
        rows = re.split(r"\n\|-\s*(?:style=background:#FFF)?\s*\n", meg.group(1))
        for row in rows:
            date = parse_date(row)
            if not date:
                continue
            for tmpl in templates(row, "MSP/GO"):
                mm = re.search(r"\|(\d{3,4})([A-Za-z0-9]*)\|", tmpl)
                if not mm:
                    continue
                dex, code = int(mm.group(1)), mm.group(2)
                fid = map_msp(cat, dex, code, "")
                mega_rows.append({"form_id": fid, "dex": dex, "code": code, "date": date, "variant": "mega",
                                  "unmapped": fid is None})
    # fusions table (Necrozma Dusk Mane / Dawn Wings, Kyurem Black / White)
    fus = re.search(r"(?s)===Fusions===(.*?)(?:===|==|$)", text)
    if fus:
        rows = re.split(r"\n\|-\s*(?:style=background:#FFF)?\s*\n", fus.group(1))
        for row in rows:
            date = parse_date(row)
            if not date:
                continue
            for tmpl in templates(row, "MSP/GO"):
                mm = re.search(r"\|(\d{3,4})([A-Za-z0-9]*)\|", tmpl)
                if not mm:
                    continue
                dex, code = int(mm.group(1)), mm.group(2)
                fid = map_msp(cat, dex, code, "")
                out.append({"form_id": fid, "dex": dex, "code": code, "date": date, "variant": "normal",
                            "unmapped": fid is None})
    return {"releases": out, "unreleased": unreleased, "megas": mega_rows}

def parse_bulba_shiny(text, cat):
    """Per-form shiny dates from {{lop/shiny/GO}}."""
    text = strip_comments(text)
    recs = []
    for tmpl in templates(text, "lop/shiny/GO"):
        # |datesort=...|DATE <small>(Name)</small><br>DATE <small>(Name)</small>
        # sprites in params 3 (encounter) and 4 (evolution only)
        # structure: {{lop/shiny/GO|dex|family|encounter-sprites|evo-sprites|datesort=...|dates|event|...}}
        # Use MSP/GO sprites inside, and the date column with <small>(Name)</small>
        msps = []
        for sp in templates(tmpl, "MSP/GO"):
            # "0001 s" / "0003M s": the trailing s is the shiny sprite, not a form code
            sp_n = re.sub(r"(\\d{4})([A-Za-z0-9!?]*)\\s+s\\b", r"\\1\\2", sp)
            sp_n = re.sub(r"(\d{4})([A-Za-z0-9!?]*)\s+s\b", r"\1\2", sp)
            mm = re.search(r"\|(?:size=\d+\|)?(\d{3,4})\s*([A-Za-z0-9!?]*)", sp_n)
            if not mm:
                continue
            dex, code = int(mm.group(1)), mm.group(2)
            flags = re.findall(r"(shadow|dynamax|gigantamax)\s*=\s*yes", sp, re.I)
            fid = map_msp(cat, dex, code, "")
            variant = "mega" if (code in MEGA_CODE or (code == "P" and dex in (382, 383))) else "shiny"
            if "shadow=yes" in sp.lower() and "s" in sp:
                # shadow shiny icon on the same sprite: still the form's shiny; shadow-shiny handled separately if we want
                pass
            if code in ("GMax", "RGMax") or "gigantamax=yes" in sp.lower():
                continue
            msps.append({"form_id": fid, "dex": dex, "code": code, "variant": variant, "unmapped": fid is None, "sp": sp})
        # dates: after datesort or in the 6th arg
        date_col = ""
        m = re.search(r"\|datesort=[^|]*\|([^|]+)\|", tmpl)
        if m:
            date_col = m.group(1)
        else:
            # templates without datesort (some Galarian)
            parts = tmpl.split("|")
            # find first cell that looks like a date
            for p in parts[4:]:
                if parse_date(p) or re.search(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d", p, re.I):
                    date_col = p
                    break
        # per-name dates
        named = re.findall(r"([A-Z][a-z]+ \d{1,2}, \d{4})\s*<small>\(([^)]+)\)</small>", date_col)
        family_date = parse_date(date_col)
        recs.append({"msps": msps, "date_col": date_col, "named": named, "family_date": family_date})
    return recs

def parse_bulba_shadow(text, cat):
    recs = []
    for tmpl in templates(strip_comments(text), "lop/shadow/GO"):
        # {{lop/shadow/GO|0001|Bulbasaur|...|July 22, 2019|...|shiny=yes|form=...}}
        # Regional forms carry a suffix code on the dex number (0019A, 0037A, 0263G...); costumes/Apex return None via map_msp.
        mm = re.match(r"\{\{lop/shadow/GO\|(\d{3,4})([A-Za-z0-9]*)\|([^|]+)\|", tmpl)
        if not mm:
            continue
        dex, code, name = int(mm.group(1)), mm.group(2), mm.group(3)
        form = re.search(r"\|form=([^|}]+)", tmpl)
        shiny = bool(re.search(r"\|shiny=yes", tmpl))
        date = None
        for m in re.finditer(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}", tmpl):
            date = parse_date(m.group(0))
        if code:
            fid = map_msp(cat, dex, code, form.group(1) if form else "")
        elif form:
            label = form.group(1)
            fid = map_msp(cat, dex, "", label) or map_fandom(cat, name, dex, {"form": label})
        else:
            fid = cat["default"].get(dex)
        recs.append({"form_id": fid, "dex": dex, "name": name, "date": date, "shiny": shiny,
                     "unmapped": fid is None, "form": form.group(1) if form else code})
    return recs

def parse_fandom_yearly(text, year, cat, kind="Regular"):
    """kind is 'Regular' or 'Shiny'. Dates from ==Month {{Nth|D}}== headings."""
    recs = []
    # split by date headings
    parts = re.split(r"\n==([A-Za-z]+ \{\{Nth\|\d+\}\}(?:, \d{4})?)==\n", text)
    # parts[0] preamble, then heading, body, heading, body...
    for i in range(1, len(parts), 2):
        heading, body = parts[i], parts[i + 1]
        date = parse_date(heading, year=year)
        if not date:
            continue
        # isolate the requested tab: "Regular (N) =" ... until next tab or </tabber>
        tab = None
        m = re.search(r"(?is)" + kind + r"\s*\(\d+\)\s*=(.*?)(?:\|\-|</tabber>|$)", body)
        if m:
            tab = m.group(1)
        else:
            continue
        for tmpl in templates(tab, "P") + templates(tab, "PS"):
            if not re.match(r"\{\{PS?\|", tmpl):
                continue
            p = parse_p_template(tmpl)
            if not p.get("name"):
                continue
            fid = map_fandom(cat, p["name"], p.get("dex"), p.get("extras") or {})
            # Fandom default-sprite quirks: {{P|Unown||Psychic}} between E and G = Unown F;
            # {{P|Vivillon|Bug|Flying}} between marine and high plains = Vivillon Archipelago.
            if fid == "201" and recs and recs[-1]["date"] == date and recs[-1]["form_id"] == "201-e":
                fid = "201-f"
            elif fid == "666" and recs and recs[-1]["date"] == date and recs[-1]["form_id"] == "666-marine":
                fid = "666-archipelago"
            recs.append({"form_id": fid, "name": p["name"], "dex": p.get("dex"), "date": date,
                         "variant": "shiny" if kind == "Shiny" else ("mega" if (p.get("extras") or {}).get("mega") or (p.get("extras") or {}).get("primal") else "normal"),
                         "unmapped": fid is None, "extras": p.get("extras")})
    return recs

def parse_fandom_shiny_list(text, cat):
    """Presence only; a=n means in data but not available."""
    recs = []
    for tmpl in templates(text, "PS") + templates(text, "P"):
        if not re.match(r"\{\{PS?\|", tmpl):
            continue
        p = parse_p_template(tmpl)
        if not p.get("name"):
            continue
        a_val = (p.get("extras") or {}).get("a")
        if a_val and "{{#if:" in a_val:
            continue
        available = a_val != "n"
        fid = map_fandom(cat, p["name"], p.get("dex"), p.get("extras") or {})
        recs.append({"form_id": fid, "name": p["name"], "dex": p.get("dex"), "available": available,
                     "unmapped": fid is None, "extras": p.get("extras")})
    return recs

def parse_fandom_shadow_dates(text, cat):
    recs = []
    parts = re.split(r"\n==([A-Za-z]+ \{\{Nth\|\d+\}\}, \d{4})==\n", text)
    for i in range(1, len(parts), 2):
        heading, body = parts[i], parts[i + 1]
        date = parse_date(heading)
        if not date:
            continue
        # Regular and Shiny tabs
        for kind, variant in (("Regular", "shadow"), ("Shiny", "shadow-shiny")):
            m = re.search(r"(?is)" + kind + r"\s*\(\d+\)\s*=(.*?)(?:\|\-|</tabber>|$)", body)
            if not m:
                continue
            for tmpl in templates(m.group(1), "P") + templates(m.group(1), "PS"):
                if not re.match(r"\{\{PS?\|", tmpl):
                    continue
                p = parse_p_template(tmpl)
                if not p.get("name"):
                    continue
                fid = map_fandom(cat, p["name"], p.get("dex"), p.get("extras") or {})
                recs.append({"form_id": fid, "name": p["name"], "dex": p.get("dex"), "date": date,
                             "variant": variant, "unmapped": fid is None})
    return recs

# French form aliases (caption / parenthetical) → suffix
FR_FORM = {
    "forme normale": None, "forme normale de galar": "galar", "d'alola": "alola", "d’alola": "alola",
    "de galar": "galar", "de hisui": "hisui", "de paldea": "paldea",
    "forme solaire": "sunny", "forme eau de pluie": "rainy", "forme blizzard": "snowy",
    "forme attaque": "attack", "forme défense": "defense", "forme vitesse": "speed",
    "forme alternative": None, "forme originelle": "origin", "forme céleste": "sky", "forme terrestre": None,
    "forme avatar": None, "forme totémique": "therian",
    "forme diurne": None, "forme nocturne": "midnight", "forme crépusculaire": "dusk",
    "forme aigüe": None, "forme aiguë": None, "forme grave": "low-key",
    "forme parade": None, "forme tranchant": "blade",
    "forme chant": None, "forme danse": "pirouette",
    "forme double": None, "forme triple": "three-segment",
    "forme contrefaçon": None, "forme authentique": "antique",
    "forme marche": "roaming", "forme coffre": None,
    "sauvage": None, "coupe étoile": "star", "coupe diamant": "diamond", "coupe cœur": "heart",
    "coupe kabuki": "kabuki", "coupe pharaon": "pharaoh", "coupe reine": "la-reine",
    "coupe gentleman": "dandy", "coupe dame": "matron", "coupe débutante": "debutante",
    "printemps": None, "été": "summer", "automne": "autumn", "hiver": "winter",
    "mâle": None, "femelle": "female",
    "10 %": "10", "50 %": None, "parfait": "complete", "complete": "complete",
    "plumage blanc": "white-plumage", "plumage bleu": "blue-plumage", "plumage jaune": "yellow-plumage",
    "rayure blanche": "white-striped", "rayure bleue": "blue-striped",
    "rayé bleu": "blue-striped", "rayé blanc": "white-striped", "rayé rouge": None,
    "crinière du soir": "dusk", "ailes de l'aurore": "dawn",
    "forme exceptionnelle": "masterpiece", "forme médiocre": None,
    "motif archipel": "archipelago",
}

def parse_pokepedia_chrono(text, cat, section_start, section_end=None, variant="normal"):
    """Tables: Nº | Date | image | names | Total. Year from the heading 'ajoutés en YYYY'."""
    text = strip_comments(text)
    if section_end:
        m = re.search(re.escape(section_start) + r"(.*)" + re.escape(section_end), text, re.S)
    else:
        m = re.search(re.escape(section_start) + r"(.*)$", text, re.S)
    if not m:
        return []
    body = m.group(1)
    recs = []
    year = None
    # walk headings and rows
    for hm in re.finditer(r"(?m)^===+ *([^=]+?) *===+", body):
        ym = re.search(r"(20\d{2})", hm.group(1))
        if ym:
            year = int(ym.group(1))
        # don't parse the heading itself
    # process each table row starting with | dex-or-date
    # simpler: split by |-
    current_year = None
    pos = 0
    for hm in re.finditer(r"(?m)^===+ *([^=]+?) *===+", body):
        ym = re.search(r"(20\d{2})", hm.group(1))
        chunk_year = int(ym.group(1)) if ym else current_year
        start = hm.end()
        nxt = re.search(r"(?m)^===+", body[start:])
        chunk = body[start:start + nxt.start() if nxt else len(body)]
        current_year = chunk_year
        recs.extend(_poke_table(chunk, cat, current_year, variant))
    return recs

def _poke_table(chunk, cat, year, variant):
    recs = []
    chunk = chunk.split("\n|}", 1)[0]
    rows = re.split(r"\n\|-\s*\n", chunk)
    for row in rows:
        cells = [c.strip() for c in re.split(r"\n\|", "\n" + row)[1:]]
        if len(cells) < 3:
            continue
        # skip header / colspan announcements
        if any("colspan" in (c or "") and "Début" in (c or "") or "class=" in (c or "") and "rouge-bleu" in (c or "") for c in cells[:1]):
            # announcement rows may still have no date
            if not any(parse_date(c, year) for c in cells):
                continue
        date = None
        date_i = None
        for i, c in enumerate(cells[:4]):
            d = parse_date(re.sub(r"\[\[Fichier:.*?\]\]", "", c).split("<br>")[0], year)
            if d:
                date, date_i = d, i
                break
        if not date:
            continue
        # name cell is after the date (and optional image cell)
        name_cells = cells[date_i + 1:]
        blob = " ".join(name_cells)
        recs.extend(_extract_fr_names(blob, cat, date, variant))
    return recs

def _extract_fr_names(blob, cat, date, variant):
    recs = []
    # drop file links
    blob = re.sub(r"\[\[Fichier:[^\]]*\]\]", " ", blob)
    blob = re.sub(r"\[\[:Fichier:\s*([^|\]]+?)\|([^\]]+)\]\]", r" «\2» ", blob)
    blob = re.sub(r"\[\[:Fichier:\s*([^|\]]+?)\]\]", r" «\1» ", blob)
    # "Tous les Pokémon de la première génération (sauf A, B et C)"
    tous = re.search(r"Tous les \[\[Liste des Pokémon de la (première|deuxième|troisième) génération[^\]]*\]\]"
                     r"[^[]*?(?:sauf ([^]]+))?", blob)
    GEN = {"première": (1, 151), "deuxième": (152, 251), "troisième": (252, 386)}
    if tous:
        lo, hi = GEN.get(tous.group(1), (0, 0))
        except_names = re.findall(r"\[\[([^\]|]+)\]\]", tous.group(2) or "")
        except_ids = {lookup_name(cat, n.split("|")[-1], "fr") for n in except_names}
        for dex in range(lo, hi + 1):
            if dex in except_ids:
                continue
            fid = cat["default"].get(dex)
            recs.append({"form_id": fid, "dex": dex, "date": date, "variant": variant, "unmapped": fid is None,
                         "name": f"gen-{tous.group(1)}-{dex}"})
        return recs
    # "Reste des Pokémon et formes de la deuxième génération (sauf ...)"
    reste = re.search(r"Reste des \[\[Liste des Pokémon de la (première|deuxième|troisième) génération[^\]]*\]\]"
                      r"[^[]*?(?:sauf ([^]]+))?", blob)
    if reste:
        lo, hi = GEN.get(reste.group(1), (0, 0))
        except_names = re.findall(r"\[\[([^\]|]+)\]\]", reste.group(2) or "")
        except_ids = {lookup_name(cat, n.split("|")[-1], "fr") for n in except_names}
        for dex in range(lo, hi + 1):
            if dex in except_ids:
                continue
            fid = cat["default"].get(dex)
            recs.append({"form_id": fid, "dex": dex, "date": date, "variant": variant, "unmapped": fid is None,
                         "name": f"reste-{reste.group(1)}-{dex}"})
        return recs
    # [[Name]] optionally followed by (captions)
    for m in re.finditer(r"\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]((?:\s*\([^)]+\))?)", blob):
        title, trail = m.group(1).strip(), m.group(2) or ""
        if title.lower().startswith("liste des") or title.lower().startswith("fichier:"):
            continue
        # Méga-X / Primo-X
        if re.search(r"(?i)\bgigamax\b", title):
            continue
        is_mega = bool(re.match(r"(?i)méga-|primo-", title))
        core = re.sub(r"(?i)^(méga-|primo-)", "", title)
        mega_xy = None
        if is_mega:
            if re.search(r"(?i)\s+x$", core):
                mega_xy = "mega-x"; core = re.sub(r"(?i)\s+x$", "", core)
            elif re.search(r"(?i)\s+y$", core):
                mega_xy = "mega-y"; core = re.sub(r"(?i)\s+y$", "", core)
            elif re.search(r"(?i)\s+z$", core):
                mega_xy = "mega-z"; core = re.sub(r"(?i)\s+z$", "", core)
        regional = None
        rm = re.search(r"(?i)\s+(d['’]alola|de galar|de hisui|de paldea)$", core)
        if rm:
            regional = {"d'alola": "alola", "d’alola": "alola", "de galar": "galar",
                        "de hisui": "hisui", "de paldea": "paldea"}[rm.group(1).lower()]
            core = core[:rm.start()]
        # special French compound names
        SPECIAL_FR = {"necrozma crinière du couchant": (800, "dusk"), "necrozma ailes de l'aurore": (800, "dawn"),
                      "necrozma ailes de l’aurore": (800, "dawn"), "kyurem noir": (646, "black"), "kyurem blanc": (646, "white"),
                      "darumacho de galar": (555, "galar")}
        key = core.lower().replace("é","e")
        dex = lookup_name(cat, core, "fr")
        forced = SPECIAL_FR.get(core.lower()) or SPECIAL_FR.get(key)
        if forced:
            dex, regional = forced[0], (forced[1] if not regional else regional)
        suffixes = []
        # captions in trail or «Sprite 0487 Originelle GO.png»
        caps = re.findall(r"«([^»]+)»", trail)
        if not caps:
            caps = re.findall(r"\(([^)]+)\)", trail)
        # also form names inside the link text already handled
        blob_forms = re.findall(r"Forme [^])|]+|Coupe [^)]+|Sprite \d+ ([A-ZÉÈÂÎÔÛÄËÏÜÀÇ][^.]*) GO", trail)
        for cap in caps:
            cap_l = cap.lower()
            cap_l = re.sub(r"^sprite \d+ ", "", cap_l)
            cap_l = re.sub(r" go(?:\.png)?$", "", cap_l)
            matched = None
            for k, suf in sorted(FR_FORM.items(), key=lambda kv: -len(kv[0])):
                if k in cap_l:
                    matched = suf
                    break
            if "originelle" in cap_l:
                matched = "origin"
            if "alternative" in cap_l:
                matched = None  # Giratina default (Altered)
            suffixes.append(matched)
        if not suffixes:
            suffixes = [regional]
        elif regional and all(s is None for s in suffixes):
            suffixes = [regional]
        var = "mega" if is_mega or (variant == "mega") else variant
        if is_mega:
            mega_fid = None
            if dex:
                if f"{dex}-primal" in cat["forms"] and re.match(r"(?i)primo-", title):
                    mega_fid = f"{dex}-primal"
                elif mega_xy and f"{dex}-{mega_xy}" in cat["forms"]:
                    mega_fid = f"{dex}-{mega_xy}"
                elif f"{dex}-mega" in cat["forms"]:
                    mega_fid = f"{dex}-mega"
                elif f"{dex}-male-mega" in cat["forms"]:
                    mega_fid = f"{dex}-male-mega"
                elif f"{dex}-curly-mega" in cat["forms"]:
                    mega_fid = f"{dex}-curly-mega"
            recs.append({"form_id": mega_fid, "dex": dex, "date": date, "variant": "mega",
                         "unmapped": mega_fid is None, "name": title})
            continue
        for suf in suffixes or [None]:
            fid = apply_suffix(cat, dex, suf) if dex else None
            recs.append({"form_id": fid, "dex": dex, "date": date, "variant": var,
                         "unmapped": fid is None, "name": title, "suffix": suf})
    return recs

def parse_serebii_shiny(text, cat):
    recs = []
    # "#0001 ... Name ... Available when encountered" possibly with (Form)
    chunks = re.split(r"\n\s*#(\d{4})\s*\n", text)
    # chunks[0] preamble, then dex, body, dex, body
    for i in range(1, len(chunks), 2):
        dex = int(chunks[i])
        body = chunks[i + 1]
        # name line after pipes
        m = re.search(r"\|\s*\n\s*\|\s*\n\s*([^\n|]+)\s*\n", body)
        if not m:
            # looser
            m = re.search(r"\n\s*([A-Z][^\n|]{2,60})\s*\n", body)
        name = (m.group(1).strip() if m else "")
        if "Available when encountered" not in body and "Evolution" not in body:
            continue
        form = None
        fm = re.search(r"\(([^)]+)\)", name)
        if fm:
            form = fm.group(1)
            name_core = name[:name.find("(")].strip()
        else:
            name_core = name
        # skip costumes / hats / event
        if form and re.search(r"(?i)hat|halloween|party|visor|costume|flower|decorat|clone|holiday|bewitch|goggles|cap$|"
                             r"sunglass|fashion|detective|beanie|safari|explorer|carnival|fest|kariyushi|gracidea|"
                             r"summer style|winter |ribbon|flower|bow|crown|shirt|t-shirt|backpack|witch|ninja", form):
            continue
        extras = {"form": form} if form else {}
        # Mega / Alolan / Galarian in the name
        if re.search(r"(?i)^mega ", name_core):
            extras["mega"] = "t"
            name_core = re.sub(r"(?i)^mega ", "", name_core)
            if name_core.endswith(" X"):
                extras["ci"] = "x"; name_core = name_core[:-2].strip()
            elif name_core.endswith(" Y"):
                extras["ci"] = "y"; name_core = name_core[:-2].strip()
        if re.search(r"(?i)^primal ", name_core):
            extras["primal"] = "t"
            name_core = re.sub(r"(?i)^primal ", "", name_core)
        fid = map_fandom(cat, name_core, dex, extras)
        recs.append({"form_id": fid, "dex": dex, "name": name, "available": True,
                     "unmapped": fid is None, "variant": "shiny"})
    return recs

def parse_serebii_shadow(text, cat):
    """Presence (and a date if the reduced text still has one)."""
    recs = []
    chunks = re.split(r"\n\s*#(\d{4})\s*\n", text)
    for i in range(1, len(chunks), 2):
        dex = int(chunks[i])
        body = chunks[i + 1]
        m = re.search(r"\n\s*([A-Z][^\n|]{2,60})\s*\n", body)
        name = (m.group(1).strip() if m else "")
        form = None
        fm = re.search(r"\(([^)]+)\)", name)
        if fm:
            form = fm.group(1)
            name_core = name[:name.find("(")].strip()
        else:
            name_core = name
        if form and re.search(r"(?i)hat|halloween|party|costume|cap$", form):
            continue
        extras = {"form": form} if form else {}
        fid = map_fandom(cat, name_core, dex, extras)
        date = parse_date(body)
        recs.append({"form_id": fid, "dex": dex, "name": name, "date": date,
                     "unmapped": fid is None, "variant": "shadow"})
    return recs


def flatten_bulba_shiny(recs, cat):
    """One record per form_id: the best per-form date from <small> labels, else the family date."""
    out = {}
    for rec in recs:
        family = rec.get("family_date")
        # map English names mentioned in this family to form_ids
        by_name = {}
        for msp in rec["msps"]:
            if not msp.get("form_id"):
                continue
            # default / mega names from form id
            fid = msp["form_id"]
            dex = msp["dex"]
            slug = cat["slugs"].get(dex, "")
            by_name[slug] = fid
            # also species EN name
            # filled below
            if msp.get("code") in MEGA_CODE or (msp.get("code") == "P" and dex in (382, 383)):
                by_name["mega " + slug] = fid
        # EN species names
        en = {v: k for k, v in cat["names"].get("en", {}).items()}  # id -> name? wait names is text->id
        inv = {i: n for n, i in cat["names"].get("en", {}).items()}
        for msp in rec["msps"]:
            if not msp.get("form_id"):
                continue
            nm = inv.get(msp["dex"], "")
            if nm:
                if "-mega" in msp["form_id"] or "-primal" in msp["form_id"]:
                    pass
                else:
                    by_name[nm] = msp["form_id"]
                if "-mega" in msp["form_id"] or "-primal" in msp["form_id"]:
                    suf = msp["form_id"].split("-", 1)[1].replace("-", " ")
                    by_name["mega " + nm] = msp["form_id"]
                    by_name["mega " + nm + " x"] = msp["form_id"] if suf == "mega x" else by_name.get("mega " + nm + " x")
                    if suf == "mega x":
                        by_name["mega " + nm + " x"] = msp["form_id"]
                    if suf == "mega y":
                        by_name["mega " + nm + " y"] = msp["form_id"]
                    if suf == "primal":
                        by_name["primal " + nm] = msp["form_id"]
        # named dates
        used = set()
        for date_s, label in rec.get("named") or []:
            dt = parse_date(date_s)
            if not dt:
                continue
            lab = label.lower()
            if re.search(r"\b(shadow|dynamax|gigantamax)\b", lab) and not re.search(r"mega", lab):
                continue
            # split on ; and &
            for part in re.split(r";|&| and ", lab):
                part = re.sub(r"\s+by encounter", "", part).strip(" .")
                part = re.sub(r"^mega ", "mega ", part)
                matched = []
                for key, fid in by_name.items():
                    if key and (part == key or part.endswith(" " + key) or key in part):
                        matched.append(fid)
                # "mega charizard x & mega charizard y" already split by &
                if not matched and part.startswith("mega "):
                    # fuzzy: any mega form of a mentioned species
                    for key, fid in by_name.items():
                        if key.startswith("mega ") and key[5:] in part:
                            matched.append(fid)
                for fid in matched:
                    if fid not in out or dt < out[fid][0]:
                        out[fid] = (dt, "named")
                    used.add(fid)
        for msp in rec["msps"]:
            fid = msp.get("form_id")
            if not fid or fid in used or msp.get("unmapped"):
                continue
            # Spinda patterns etc. already unmapped
            if family and (fid not in out or family < out[fid][0]):
                out[fid] = (family, "family")
    return [{"form_id": fid, "date": dt, "how": how, "variant": "mega" if ("-mega" in fid or "-primal" in fid) else "shiny"}
            for fid, (dt, how) in out.items()]

def catalog_from_out(out, gp_rows):
    """Build the mapping catalog from in-memory import tables (the CSVs are not yet rewritten)."""
    fh, fr = out["form"]
    forms = [dict(zip(fh, r)) for r in fr]
    by_id = {r["id"]: r for r in forms}
    by_dex = collections.defaultdict(list)
    default = {}
    for r in forms:
        by_dex[int(r["species_id"])].append(r)
        if r["is_default"] in (1, "1"):
            default[int(r["species_id"])] = r["id"]
    th, tr = out["translation"]
    names = collections.defaultdict(dict)
    form_names = {}
    for row in tr:
        r = dict(zip(th, row))
        if r["field"] == "name" and r["entity_type"] == "species" and not r["game_id"]:
            names[r["language_id"]][r["text"].lower()] = int(r["entity_id"])
        if r["field"] == "form_name" and r["entity_type"] == "form" and r["language_id"] in ("en", "fr") and not r["game_id"]:
            form_names[(r["entity_id"], r["language_id"])] = r["text"]
    slugs = {int(r["species_id"]): r["slug"] for r in forms if r["is_default"] in (1, "1")}
    if gp_rows and isinstance(gp_rows[0], dict):
        go_forms = {r["form_id"] for r in gp_rows}
    else:
        go_forms = {r[0] for r in gp_rows}
    return {"forms": by_id, "by_dex": by_dex, "default": default, "names": names,
            "form_names": form_names, "slugs": slugs, "go_forms": go_forms}


# ----------------------------------------------------------------------------- lot 8t: Dynamax & Gigantamax parsers

def _map_fandom_max(cat, name, dex, extras):
    fid = map_fandom(cat, name, dex, extras)
    if fid:
        return fid
    form = (extras.get("form") or "").lower()
    ci = (extras.get("ci") or "").lower()
    if dex == 849:
        return "849-low-key" if ("low" in form or "lowkey" in ci) else "849"
    if dex == 892:
        return "892-rapid-strike" if ("rapid" in form or "rapid" in ci) else "892"
    return None

def parse_bulba_dynamax(text, cat):
    """Parse Bulbapedia Dynamax_(GO) release table -> dict form_id -> earliest ISO date."""
    text = strip_comments(text)
    i = text.find("==List of Pokémon capable of Dynamaxing")
    j = text.find("==Bugs and errors==", i) if i >= 0 else -1
    sec = text[i:j] if (i >= 0 and j > i) else (text[i:] if i >= 0 else "")
    out = {}
    for row in re.split(r"\n\|-", sec):
        date = parse_date(row)
        if not date:
            continue
        for tmpl in templates(row, "MSP/GO"):
            mm = re.search(r"\|(?:size=\d+\|)?(\d{3,4})\s*([A-Za-z0-9!?]*)\|([^}|]*)", tmpl)
            if not mm:
                continue
            dex, code, name = int(mm.group(1)), mm.group(2), mm.group(3)
            fid = map_msp(cat, dex, code, name) or (cat["default"].get(dex) if code in ("f", "m") else None)
            if fid and (fid not in out or date < out[fid]):
                out[fid] = date
    return out

def parse_bulba_gigantamax(text, cat):
    """Parse Bulbapedia Gigantamax_(GO) table -> dict base form_id -> earliest ISO date."""
    text = strip_comments(text)
    i = text.find("==List of Gigantamax")
    j = text.find("==References==", i) if i >= 0 else -1
    sec = text[i:j] if (i >= 0 and j > i) else (text[i:] if i >= 0 else "")
    out = {}
    for row in re.split(r"\n\|-", sec):
        m_d = re.search(r'data-sort-value="(\d{4}-\d{2}-\d{2})"', row)
        date = m_d.group(1) if m_d else parse_date(row)
        if not date:
            continue
        for tmpl in templates(row, "MSP/GO"):
            mm = re.search(r"\|(?:size=\d+\|)?(\d{3,4})\s*([A-Za-z0-9!?]*)\|([^}|]*)", tmpl)
            if not mm:
                continue
            dex, code, name = int(mm.group(1)), mm.group(2), mm.group(3)
            c2 = re.sub(r"GMax$", "", code)
            fid = map_msp(cat, dex, c2, name) or cat["default"].get(dex)
            if fid and (fid not in out or date < out[fid]):
                out[fid] = date
    return out

def parse_bulba_shiny_max(text, cat, dyn_forms, go_evo_children):
    """Parse Bulbapedia List_of_Shiny_Pokémon_in_Pokémon_GO for dynamax-shiny and gigantamax-shiny.
    Returns (dsh: dict[fid, date|None], gsh: dict[fid, date|None]).
    Propagates dynamax-shiny along GO evolutions (go_evo_children) to Dynamax-capable descendants in the same family."""
    text = strip_comments(text)
    dsh, gsh = {}, {}
    for tmpl in templates(text, "lop/shiny/GO"):
        inner = tmpl[2:-2]
        tparts, cur_s, d_b, d_sq = [], "", 0, 0
        for ch in inner:
            if ch == "{": d_b += 1
            elif ch == "}": d_b -= 1
            elif ch == "[": d_sq += 1
            elif ch == "]": d_sq -= 1
            if ch == "|" and d_b == 0 and d_sq == 0:
                tparts.append(cur_s); cur_s = ""
            else:
                cur_s += ch
        tparts.append(cur_s)
        datesort, date_col = None, ""
        for idx, p in enumerate(tparts):
            if p.strip().startswith("datesort="):
                datesort = parse_date(p.split("=", 1)[1])
                if idx + 1 < len(tparts):
                    date_col = tparts[idx + 1]
                break
        if not date_col:
            for p in tparts[4:]:
                if parse_date(p):
                    datesort = parse_date(p); date_col = p; break
        dyn_dates, gmax_dates = [], []
        for seg in re.split(r"<br\s*/?>", date_col, flags=re.I):
            sm = re.search(r"<small>\(([^)]*)\)</small>", seg, re.I)
            note = sm.group(1).lower() if sm else ""
            d_ = parse_date(seg)
            if "gigantamax" in note:
                if d_:
                    gmax_dates.append((d_, note))
            elif "dynamax" in note:
                if "tba" in seg.lower() and not d_:
                    dyn_dates.append(("TBA", note))
                elif d_:
                    dyn_dates.append((d_, note))
        fam_fids, dyn_fids, gmax_fids = [], [], []
        for sp in templates(tmpl, "MSP/GO"):
            sp_n = re.sub(r"(\d{4})([A-Za-z0-9!?]*)\s+s\b", r"\1\2", sp)
            mm = re.search(r"\|(?:size=\d+\|)?(\d{3,4})\s*([A-Za-z0-9!?]*)\|?([^}|]*)", sp_n)
            if not mm:
                continue
            dex, code, nm = int(mm.group(1)), mm.group(2), mm.group(3)
            if code.endswith("GMax") or "gigantamax=yes" in sp.lower():
                c2 = re.sub(r"GMax$", "", code)
                fid = map_msp(cat, dex, c2, nm) or cat["default"].get(dex)
                if fid:
                    gmax_fids.append((fid, nm.lower()))
            else:
                fid = map_msp(cat, dex, code, nm) or (cat["default"].get(dex) if code in ("f", "m") else None)
                if fid:
                    fam_fids.append(fid)
                    if "dynamax=yes" in sp.lower():
                        dyn_fids.append((fid, nm.lower()))
        for fid, nm in gmax_fids:
            dt = None
            for d_, note in gmax_dates:
                if nm and nm in note:
                    dt = d_; break
            if not dt and len(gmax_dates) == 1:
                dt = gmax_dates[0][0]
            if not dt and datesort and datesort >= "2024-10-26":
                dt = datesort
            if fid not in gsh or (dt and (not gsh[fid] or dt < gsh[fid])):
                gsh[fid] = dt
        if dyn_dates and all(d_ == "TBA" for d_, _ in dyn_dates):
            continue
        for fid, nm in dyn_fids:
            dt = None
            for d_, note in dyn_dates:
                if d_ == "TBA":
                    continue
                if nm and nm in note:
                    dt = d_; break
            if not dt:
                non_tba = [d_ for d_, _ in dyn_dates if d_ != "TBA"]
                if len(non_tba) == 1:
                    dt = non_tba[0]
                elif not dyn_dates and datesort and datesort >= "2024-09-04":
                    dt = datesort
            to_mark, seen, st = [fid], {fid}, [fid]
            while st:
                x = st.pop()
                for ch in go_evo_children.get(x, ()):
                    if ch not in seen and ch in dyn_forms and ch in fam_fids:
                        seen.add(ch); to_mark.append(ch); st.append(ch)
            for tf in to_mark:
                if tf not in dsh or (dt and (not dsh[tf] or dt < dsh[tf])):
                    dsh[tf] = dt
    return dsh, gsh

def parse_fandom_dynamax_dates(text, cat):
    """Parse Fandom List_of_Dynamax_Pokémon_by_release_date -> (dyn: dict, dsh: dict)."""
    text = strip_comments(text)
    dyn, dsh = {}, {}
    chunks = re.split(r"\n(==[^=\n]+==)\s*\n", text)
    cur_date = None
    for ch in chunks:
        if ch.startswith("==") and ch.endswith("=="):
            h = re.sub(r"\{\{Nth\|(\d+)\}\}", r"\1", ch.strip("= "))
            cur_date = parse_date(h)
            continue
        if not cur_date:
            continue
        m_sh = re.search(r"\|-\|\s*Shiny[^=]*=", ch)
        reg_part = ch[:m_sh.start()] if m_sh else ch
        sh_part = ch[m_sh.end():] if m_sh else ""
        for part, target in [(reg_part, dyn), (sh_part, dsh)]:
            for tname in ("P", "PS"):
                for tmpl in templates(part, tname):
                    p_ = parse_p_template(tmpl)
                    name, extras = p_.get("name"), p_.get("extras", {})
                    if not name:
                        continue
                    dex = p_.get("dex") or lookup_name(cat, name, "en")
                    fid = _map_fandom_max(cat, name, dex, extras)
                    if not fid:
                        continue
                    t_ = dsh if tname == "PS" else target
                    if fid not in t_ or cur_date < t_[fid]:
                        t_[fid] = cur_date
    return dyn, dsh

def parse_fandom_dynamax_list(text, cat):
    """Parse Fandom List_of_Dynamax_Pokémon for s=t shiny presence -> set[fid]."""
    text = strip_comments(text)
    dsh = set()
    for tmpl in templates(text, "P"):
        p_ = parse_p_template(tmpl)
        name, extras = p_.get("name"), p_.get("extras", {})
        if name and extras.get("s") in ("t", "yes", "1"):
            dex = p_.get("dex") or lookup_name(cat, name, "en")
            fid = _map_fandom_max(cat, name, dex, extras)
            if fid:
                dsh.add(fid)
    return dsh

def parse_fandom_gigantamax_list(text, cat):
    """Parse Fandom Gigantamax page Regular/Shiny tabs -> (gmax: set, gsh: set)."""
    text = strip_comments(text)
    gmax, gsh = set(), set()
    m_sh = re.search(r"\|-\|\s*Shiny\s*=", text)
    if not m_sh:
        return gmax, gsh
    for part, target in [(text[:m_sh.start()], gmax), (text[m_sh.end():], gsh)]:
        u_i = part.find("Unreleased Gigantamax")
        if u_i >= 0:
            part = part[:u_i]
        for tname in ("P", "PS"):
            for tmpl in templates(part, tname):
                p_ = parse_p_template(tmpl)
                name, extras = p_.get("name"), p_.get("extras", {})
                if extras.get("gigantamax") not in ("t", "yes", "1"):
                    continue
                extras2 = {k: v for k, v in extras.items() if k != "gigantamax"}
                dex = p_.get("dex") or lookup_name(cat, name, "en")
                fid = _map_fandom_max(cat, name, dex, extras2)
                if fid:
                    target.add(fid)
    return gmax, gsh

def parse_fandom_yearly_gigantamax(text, year, cat):
    """Parse Fandom yearly release page for Gigantamax Regular (P) and Shiny (PS) dates -> (gmax: dict, gsh: dict)."""
    text = strip_comments(text)
    gmax, gsh = {}, {}
    chunks = re.split(r"\n(==[^=\n]+==)\s*\n", text)
    cd = None
    for ch in chunks:
        if ch.startswith("==") and ch.endswith("=="):
            h = re.sub(r"\{\{Nth\|(\d+)\}\}", r"\1", ch.strip("= "))
            cd = parse_date(f"{h}, {year}")
            continue
        if not cd:
            continue
        for tname in ("P", "PS"):
            for tmpl in templates(ch, tname):
                if "gigantamax=t" not in tmpl.lower():
                    continue
                p_ = parse_p_template(tmpl)
                name, extras = p_.get("name"), p_.get("extras", {})
                extras2 = {k: v for k, v in extras.items() if k != "gigantamax"}
                dex = p_.get("dex") or lookup_name(cat, name, "en")
                fid = _map_fandom_max(cat, name, dex, extras2)
                if not fid:
                    continue
                target = gsh if tname == "PS" else gmax
                if fid not in target or cd < target[fid]:
                    target[fid] = cd
    return gmax, gsh

def parse_pokepedia_gigamax(text, cat, start_hdr, end_hdr, year_hdr_prefix):
    """Parse Poképédia Gigamax (normal or shiny) tables -> dict base form_id -> earliest ISO date."""
    i = text.find(start_hdr)
    j = text.find(end_hdr, i) if i >= 0 else -1
    if i < 0 or j < 0:
        return {}
    sec = text[i:j]
    out = {}
    for ysec in re.split(year_hdr_prefix, sec)[1:]:
        yr = int(ysec[:4])
        end_t = ysec.find("|}")
        if end_t > 0:
            ysec = ysec[:end_t]
        for row in re.split(r"\n\|-", ysec):
            if "Gigamax" not in row:
                continue
            cells = [c.strip() for c in re.split(r"\n\|", row)]
            d = None
            for c in cells[:4]:
                c_clean = re.sub(r"<sup>.*?</sup>", "", c).strip("| ")
                d = parse_date(f"{c_clean} {yr}")
                if d:
                    break
            if not d:
                continue
            for nm in re.findall(r"\[\[([^\]|]+?) Gigamax\]\]", row):
                dex = lookup_name(cat, nm, "fr")
                if dex:
                    fid = cat["default"].get(dex)
                    if fid and (fid not in out or d < out[fid]):
                        out[fid] = d
    return out

def parse_serebii_maxbattles(html, cat):
    """Parse Serebii maxbattles.shtml -> (dyn: set, dsh: set, gmax: set, gsh: set)."""
    gi = html.find("List of Gigantamax Capable")
    di = html.find("List of Dynamax Capable")
    def _sec(seg):
        out_p, out_s = set(), set()
        parts = re.split(r'(?=<td class="cen">\s*#\d{3,4})', seg)
        for row in parts[1:]:
            end_tbl = row.find("</table>\n</p>")
            if end_tbl > 0:
                row = row[:end_tbl]
            md = re.search(r"#(\d{3,4})", row)
            if not md:
                continue
            dex = int(md.group(1))
            img = re.search(r'/pokemongo/pokemon/([^"\']+?)\.png', row)
            img_s = img.group(1) if img else ""
            nm = re.search(r'<a href="/pokemongo/pokemon/[^"]+">([^<]+)</a>', row)
            name = nm.group(1).strip() if nm else ""
            is_sh = "icons/shiny.png" in row
            fid = None
            if "-a" in img_s and f"{dex}-alola" in cat["forms"]: fid = f"{dex}-alola"
            elif "-g" in img_s and not img_s.endswith("-gi") and f"{dex}-galar" in cat["forms"]: fid = f"{dex}-galar"
            elif "-h" in img_s and f"{dex}-hisui" in cat["forms"]: fid = f"{dex}-hisui"
            elif "-p" in img_s and f"{dex}-paldea" in cat["forms"]: fid = f"{dex}-paldea"
            elif dex == 849 and ("-l" in img_s or "low" in name.lower()): fid = "849-low-key"
            elif dex == 892 and ("-r" in img_s or "rapid" in name.lower()): fid = "892-rapid-strike"
            elif dex == 555 and "-z" in img_s: fid = "555-zen"
            else: fid = cat["default"].get(dex)
            if fid:
                out_p.add(fid)
                if is_sh:
                    out_s.add(fid)
        return out_p, out_s
    gmax, gsh = _sec(html[gi:di]) if (gi >= 0 and di > gi) else (set(), set())
    dyn, dsh = _sec(html[di:]) if di >= 0 else (set(), set())
    return dyn, dsh, gmax, gsh
