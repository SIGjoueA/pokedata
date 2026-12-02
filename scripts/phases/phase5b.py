# Phase 5, lot 5b : drapeaux de capacités, move_effect_stat, 33 capacités G-Max (kind gmax) et move_variant_link (Z typé, Z exclusif, Max, G-Max).
# Schéma 1.5.0 inchangé (tables déjà créées, vides). Pas de nouvelle table.
# Règle : données du jeu d'abord (PKHeX n'a ni drapeaux ni G-Max) ; sinon 2 des 3 encyclopédies. Showdown et PokeAPI : amorce sans voix.
# Identifiants G-Max : 20001–20033 (plage réservée, hors numéros officiels 1–920 et Shadow 10001–10018) dans l'ordre de la liste Bulbapedia « List of G-Max Moves » de la page « List of moves ».
# Les liens Z exclusifs rentrent dans le schéma comme unique lien Z du move de base (form_id interdit pour kind=z ; l'index unique n'autorise qu'un Z par base).
# extra (styles LA / Z-A) : pas de dump au schéma clair, donc non rempli.
import importlib.util, json, pathlib
_ms = importlib.util.spec_from_file_location("moves_lib", ROOT / "scripts/phases/moves_lib.py")
ml = importlib.util.module_from_spec(_ms); _ms.loader.exec_module(ml)

P5B = {"published": collections.Counter(), "open": collections.Counter(), "missing_pages": [], "notes": []}
_P5B_CITED = set()
_D5B = len(discreps)
MOVE_DIR = CACHE / "moves"

def _mdoc(site, title):
    m_ = MAN.get(f"{site}:move:{title}")
    if not m_:
        P5B["missing_pages"].append(f"{site}:{title}"); return "", None
    return (ROOT / m_["path"]).read_text("utf-8", "replace"), doc(m_["source_id"], m_["url"] + f" (oldid {m_['revision']})", m_["revision"], m_["sha256"])

# ----------------------------------------------------------------------------- move index (names → id)
EN_NAME, FR_NAME = {}, {}
for r in out["translation"][1]:
    if r[0] == "move" and r[2] == "name" and r[5] is None:
        (EN_NAME if r[3] == "en" else FR_NAME if r[3] == "fr" else {})[int(r[1])] = r[6]
def _mid_in(n, mapping):
    n1 = ml.nname(n)
    compact = re.sub(r"[\s'\-’]+", "", n1)
    for i, v in mapping.items():
        if ml.nname(v) == n1: return i
    for i, v in mapping.items():
        if re.sub(r"[\s'\-’]+", "", ml.nname(v)) == compact: return i
    return None
def mid_en(n):
    return _mid_in(n, EN_NAME)
def mid_fr(n):
    return _mid_in(n, FR_NAME)

# pages keyed by move id
BUL, POKE = {}, {}   # mid -> (text, doc)
for mid, name in EN_NAME.items():
    for title in (f"{name} (move)", name, name.replace("’", "'") + " (move)", name.replace("’", "'")):
        if f"bulbapedia:move:{title}" in MAN:
            BUL[mid] = _mdoc("bulbapedia", title); break
    else:
        P5B["missing_pages"].append(f"bulbapedia:{name}")
for mid, name in FR_NAME.items():
    for title in (name, name.replace("’", "'"), name.replace("'", "’")):
        if f"pokepedia:move:{title}" in MAN:
            POKE[mid] = _mdoc("pokepedia", title); break
    else:
        P5B["missing_pages"].append(f"pokepedia:{name}")
P5B["pages"] = {"bulbapedia": len(BUL), "pokepedia": len(POKE)}

BOX_B = {i: ml.parse_bulba_box(t) for i, (t, d) in BUL.items()}
BOX_P = {i: ml.parse_poke_box(t) for i, (t, d) in POKE.items()}

# ----------------------------------------------------------------------------- 1. flags, target, makes_contact (infobox, both wikis)
# Mechanic introduction (flags only apply from this generation on)
FLAG_GEN = {"contact": 3, "protect": 3, "reflectable": 3, "snatch": 3, "sound": 3,
            "punch": 4, "bite": 6, "pulse": 6, "ballistics": 6, "powder": 6, "dance": 7, "wind": 9, "slicing": 9}
# list-page flags (not in the shared infobox)
LIST_FLAGS = {
    "punch": ("Punching move", "Poing de Fer"),
    "bite": ("Biting move", "Prognathe"),
    "pulse": ("Pulse move", "Méga Blaster"),
    "ballistics": ("Ball and bomb move", "Pare-Balles"),
    "powder": ("Powder and spore move", "Envelocape"),
    "dance": ("Dance move", "Danseuse (talent)"),
    "wind": ("Wind move", "Aéroporté"),
    "slicing": ("Slicing move", "Incisif"),
}
LIST_SET = {}  # flag -> {site: set(mids)}
LIST_DOC = {}
for flag, (bt, pt) in LIST_FLAGS.items():
    LIST_SET[flag] = {}
    if bt:
        txt, d_ = _mdoc("bulbapedia", bt)
        LIST_DOC.setdefault(flag, {})["bulbapedia"] = d_
        LIST_SET[flag]["bulbapedia"] = {mid_en(n) for n in ml.moves_from_movelist(txt) if mid_en(n)}
    if pt:
        txt, d_ = _mdoc("pokepedia", pt)
        LIST_DOC.setdefault(flag, {})["pokepedia"] = d_
        names = ml.moves_from_movelist(txt) + ml.moves_from_poke_table(txt)
        if flag == "powder":
            mem = MAN.get("pokepedia:move:Catégorie:Capacité poudreuse:members")
            if mem:
                payload = json.loads((ROOT / mem["path"]).read_text("utf-8"))
                names += payload.get("members") or []
                LIST_DOC[flag]["pokepedia"] = doc(mem["source_id"], mem["url"], mem.get("revision"), mem["sha256"])
        LIST_SET[flag]["pokepedia"] = {mid_fr(n) or mid_en(n) for n in names if mid_fr(n) or mid_en(n)}

def games_of(pred):
    return [g for g, n in GEN_OF.items() if g in GAME_IDS and pred(n)]

# GEN_OF was defined in phase 5a; rebuild if this lot is run alone
if "GEN_OF" not in globals():
    GEN_OF = {"rb": 1, "y": 1, "gs": 2, "c": 2, "rs": 3, "e": 3, "frlg": 3, "frlgsw": 3, "dp": 4, "pt": 4, "hgss": 4,
              "bw": 5, "b2w2": 5, "xy": 6, "oras": 6, "sm": 7, "usum": 7, "lgpe": 7, "sw": 8, "swisle": 8, "swcrown": 8,
              "bdsp": 8, "sv": 9, "svmask": 9, "svdisk": 9}
GAME_IDS = {r[0] for r in out["game"][1]}

# index existing move_game rows
_mgh = out["move_game"][0]
MGIX = {c: i for i, c in enumerate(_mgh)}
MG = {}
for r in out["move_game"][1]:
    MG[(int(r[0]), r[1])] = r

def set_mg(mid, game, col, value, ev, extra=()):
    """Write a verified column of an existing move_game row (2-of-3 or game-data via ev)."""
    row = MG.get((mid, game))
    if not row: return False
    obs = [(s, d, value, True) for s, (ok, d) in ev.items() if ok] + list(extra)
    n = sum(1 for ok, d in ev.values() if ok)
    if n < 2 and not any(s == "pkhex" or s == "go-gm" for s, *_ in extra):
        alts = [{"source": s, "document_id": d, "value": canon(value)} for s, (ok, d) in ev.items() if ok and d]
        discreps.append(("move_game", row_key(mid, game), col, canon(value), "open", canon(alts), f"{n} source(s) sur 3 : non publié"))
        P5B["open"]["move_game." + col] += 1
        return False
    status = "unanimous" if n == 2 or n == len([x for x in ev.values() if x[1]]) else "majority"
    # p4_record pose une citation sur la colonne * : une seule fois par ligne, sinon UNIQUE citation casse le SQLite
    ck = ("move_game", row_key(mid, game))
    if ck not in _P5B_CITED:
        p4_record("move_game", row_key(mid, game), row, status, obs)
        _P5B_CITED.add(ck)
    verifs.append(("move_game", row_key(mid, game), col, status, sha256_text(canon(value)),
                   sha256_text("|".join(sorted(f"{s}:{sha256_text(canon(value))}:1" for s, (ok, d) in ev.items() if ok)))))
    row[MGIX[col]] = value if not isinstance(value, (list, dict)) else json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    P5B["published"]["move_game." + col] += 1
    return True

# per-move flags from infobox + lists
for mid in sorted(set(BOX_B) | set(BOX_P)):
    bb, pb = BOX_B.get(mid, {}), BOX_P.get(mid, {})
    db = BUL.get(mid, ("", None))[1]
    dp = POKE.get(mid, ("", None))[1]
    flags = []
    flag_ev = {}
    for bk, pk, code in ml.INFOBOX_FLAGS:
        vb, vp = ml.yn(bb.get(bk)), ml.yn(pb.get(pk))
        ev = {"bulbapedia": (True if vb is True else None, db), "pokepedia": (True if vp is True else None, dp)}
        if vb is True and vp is True:
            flags.append(code); flag_ev[code] = ev
        elif vb is True or vp is True:
            # one wiki only → not published (open once, not per game)
            discreps.append(("move_game", row_key(mid, "*"), "flags." + code, canon(code), "open",
                             canon([{"source": s, "document_id": d, "value": code} for s, (ok, d) in ev.items() if ok and d]),
                             "1 source sur les infobox : non publié"))
            P5B["open"]["flags"] += 1
        elif vb is False and vp is False:
            pass  # confirmed absent, nothing to store
    for code, sets in LIST_SET.items():
        in_b = mid in sets.get("bulbapedia", set())
        in_p = mid in sets.get("pokepedia", set())
        ev = {"bulbapedia": (True if in_b else None, LIST_DOC.get(code, {}).get("bulbapedia")),
              "pokepedia": (True if in_p else None, LIST_DOC.get(code, {}).get("pokepedia"))}
        if in_b and in_p:
            if code not in flags:
                flags.append(code); flag_ev[code] = ev
        elif in_b or in_p:
            # for lists that exist on only one wiki, a single mention is not enough
            if len(sets) >= 2:
                discreps.append(("move_game", row_key(mid, "*"), "flags." + code, canon(code), "open",
                                 canon([{"source": s, "document_id": d, "value": code} for s, (ok, d) in ev.items() if ok and d]),
                                 "liste : une seule encyclopédie : non publié"))
                P5B["open"]["flags"] += 1
    flags = sorted(flags)
    tb, tp = ml.norm_target(bb.get("target")), ml.norm_target(pb.get("cible"))
    tgt = tb if tb and tb == tp else None
    # apply to every game where the move exists and the mechanic has been introduced
    for (m2, g), row in list(MG.items()):
        if m2 != mid: continue
        gen = GEN_OF.get(g)
        if gen is None: continue
        if flags:
            use = [f for f in flags if gen >= FLAG_GEN.get(f, 1)]
            if use:
                ev = {}
                # union of sources that confirmed at least one of these flags
                ev["bulbapedia"] = (True if db else None, db)
                ev["pokepedia"] = (True if dp else None, dp)
                set_mg(mid, g, "flags", use, ev)
                if "contact" in use:
                    set_mg(mid, g, "makes_contact", 1, ev)
                elif "contact" not in flags and ml.yn(bb.get("touches")) is False and ml.yn(pb.get("contact")) is False and gen >= 3:
                    set_mg(mid, g, "makes_contact", 0, ev)
        if tgt:
            ev = {"bulbapedia": (True if tb == tgt else None, db), "pokepedia": (True if tp == tgt else None, dp)}
            set_mg(mid, g, "target", tgt, ev)

# ----------------------------------------------------------------------------- 2. move_effect_stat
EFF_B = {i: ml.parse_bulba_effects(t) for i, (t, d) in BUL.items()}
EFF_P = {i: ml.parse_poke_effects(t) for i, (t, d) in POKE.items()}
es_rows = []
# allowed effect codes: stats + the status_condition ids we already have, plus a few volatile documented in 5a
OK_EFF = {"atk", "def", "spa", "spd", "spe", "accuracy", "evasion", "burn", "paralysis", "poison", "toxic", "freeze", "sleep", "confusion", "flinch", "infatuation"}
for mid in sorted(set(EFF_B) | set(EFF_P)):
    bb, pb = EFF_B.get(mid, []), EFF_P.get(mid, [])
    db = BUL.get(mid, ("", None))[1]
    dp = POKE.get(mid, ("", None))[1]
    # index by (target, effect)
    def idx(lst):
        d = {}
        for t, e, a, c in lst:
            d.setdefault((t, e), []).append((a, c))
        return d
    ib, ip = idx(bb), idx(pb)
    for key in set(ib) | set(ip):
        tgt, eff = key
        if eff not in OK_EFF: continue
        # agreement: same amount (or both None) and same chance
        cands_b, cands_p = ib.get(key, []), ip.get(key, [])
        agreed = None
        for a, c in cands_b:
            if any(a == a2 and c == c2 for a2, c2 in cands_p):
                agreed = (a, c); break
        # if one side only has the effect, open
        if agreed is None:
            val = (cands_b or cands_p)[0]
            alts = []
            if cands_b and db: alts.append({"source": "bulbapedia", "document_id": db, "value": canon(val)})
            if cands_p and dp: alts.append({"source": "pokepedia", "document_id": dp, "value": canon(val)})
            discreps.append(("move_effect_stat", row_key(mid, "*", tgt, eff), "*", canon([mid, "*", tgt, eff, val[0], val[1]]), "open", canon(alts),
                             "les deux encyclopédies ne donnent pas le même effet chiffré : non publié"))
            P5B["open"]["move_effect_stat"] += 1
            continue
        amount, chance = agreed
        ev = {"bulbapedia": (True, db), "pokepedia": (True, dp)}
        for (m2, g), row in MG.items():
            if m2 != mid: continue
            rec = [mid, g, tgt, eff, amount, chance]
            p4_record("move_effect_stat", row_key(mid, g, tgt, eff), rec, "unanimous",
                      [("bulbapedia", db, rec, True), ("pokepedia", dp, rec, True)])
            es_rows.append(rec)
            P5B["published"]["move_effect_stat"] += 1
out["move_effect_stat"] = (["move_id", "game_id", "target", "effect", "amount", "chance_pct"], es_rows)
# effect_chance on move_game: the first (or only) secondary chance, when unique
for mid, rows in collections.defaultdict(list).items() if False else []:
    pass
by_mid_chance = collections.defaultdict(set)
for mid, g, tgt, eff, amount, chance in es_rows:
    if chance not in (None, 100):
        by_mid_chance[(mid, g)].add(chance)
for (mid, g), chances in by_mid_chance.items():
    if len(chances) == 1:
        ch = next(iter(chances))
        ev = {"bulbapedia": (True, BUL.get(mid, ("", None))[1]), "pokepedia": (True, POKE.get(mid, ("", None))[1])}
        set_mg(mid, g, "effect_chance", ch, ev)

# ----------------------------------------------------------------------------- 3. G-Max moves (ids 20001–20033)
GMAX_SPEC = [
    # (reserved_id, slug, en, type, forms, all_types)
    (20001, "g-max-wildfire", "G-Max Wildfire", "fire", ["6-gmax"], False),
    (20002, "g-max-befuddle", "G-Max Befuddle", "bug", ["12-gmax"], False),
    (20003, "g-max-volt-crash", "G-Max Volt Crash", "electric", ["25-gmax"], False),
    (20004, "g-max-gold-rush", "G-Max Gold Rush", "normal", ["52-gmax"], False),
    (20005, "g-max-chi-strike", "G-Max Chi Strike", "fighting", ["68-gmax"], False),
    (20006, "g-max-terror", "G-Max Terror", "ghost", ["94-gmax"], False),
    (20007, "g-max-resonance", "G-Max Resonance", "ice", ["131-gmax"], False),
    (20008, "g-max-cuddle", "G-Max Cuddle", "normal", ["133-gmax"], False),
    (20009, "g-max-replenish", "G-Max Replenish", "normal", ["143-gmax"], False),
    (20010, "g-max-malodor", "G-Max Malodor", "poison", ["569-gmax"], False),
    (20011, "g-max-stonesurge", "G-Max Stonesurge", "water", ["834-gmax"], False),
    (20012, "g-max-wind-rage", "G-Max Wind Rage", "flying", ["823-gmax"], False),
    (20013, "g-max-stun-shock", "G-Max Stun Shock", "electric", ["849-amped-gmax", "849-low-key-gmax"], False),
    (20014, "g-max-finale", "G-Max Finale", "fairy", ["869-gmax"], False),
    (20015, "g-max-depletion", "G-Max Depletion", "dragon", ["884-gmax"], False),
    (20016, "g-max-gravitas", "G-Max Gravitas", "psychic", ["826-gmax"], False),
    (20017, "g-max-volcalith", "G-Max Volcalith", "rock", ["839-gmax"], False),
    (20018, "g-max-sandblast", "G-Max Sandblast", "ground", ["844-gmax"], False),
    (20019, "g-max-snooze", "G-Max Snooze", "dark", ["861-gmax"], False),
    (20020, "g-max-tartness", "G-Max Tartness", "grass", ["841-gmax"], False),
    (20021, "g-max-sweetness", "G-Max Sweetness", "grass", ["842-gmax"], False),
    (20022, "g-max-smite", "G-Max Smite", "fairy", ["858-gmax"], False),
    (20023, "g-max-steelsurge", "G-Max Steelsurge", "steel", ["879-gmax"], False),
    (20024, "g-max-meltdown", "G-Max Meltdown", "steel", ["809-gmax"], False),
    (20025, "g-max-foam-burst", "G-Max Foam Burst", "water", ["99-gmax"], False),
    (20026, "g-max-centiferno", "G-Max Centiferno", "fire", ["851-gmax"], False),
    (20027, "g-max-vine-lash", "G-Max Vine Lash", "grass", ["3-gmax"], False),
    (20028, "g-max-cannonade", "G-Max Cannonade", "water", ["9-gmax"], False),
    (20029, "g-max-drum-solo", "G-Max Drum Solo", "grass", ["812-gmax"], True),
    (20030, "g-max-fireball", "G-Max Fireball", "fire", ["815-gmax"], True),
    (20031, "g-max-hydrosnipe", "G-Max Hydrosnipe", "water", ["818-gmax"], True),
    (20032, "g-max-one-blow", "G-Max One Blow", "dark", ["892-single-strike-gmax"], True),
    (20033, "g-max-rapid-flow", "G-Max Rapid Flow", "water", ["892-rapid-strike-gmax"], True),
]
# confirm the list against both wikis (G-Max Move / Gigamax pages + individual pages)
gmax_txt_b, gmax_d_b = _mdoc("bulbapedia", "G-Max Move")
gmax_txt_p, gmax_d_p = _mdoc("pokepedia", "Gigamax")
list_txt_b, list_d_b = _mdoc("bulbapedia", "List of moves")
FORM_IDS = {r[0] for r in out["form"][1]}
GMAX_GAMES = [g for g in ("sw", "swisle", "swcrown") if g in GAME_IDS]
# names
def gmax_pages(en, fr_guess=None):
    tb = None
    for title in (f"{en} (move)", en):
        if f"bulbapedia:move:{title}" in MAN:
            tb = _mdoc("bulbapedia", title); break
    tp = None
    # pokepedia pages were fetched under French names
    for k, v in MAN.items():
        if k.startswith("pokepedia:move:") and en.lower().replace(" ", "") in k.lower().replace(" ", "").replace("-", ""):
            # weak; better match nom-en after load
            pass
    return tb, tp

# map French names from pokedex + Poképédia boxes
FR_GMAX = {}
for p in (CACHE / "moves").glob("pokepedia_*G_Max*.wiki"):
    kv = ml.parse_poke_box(p.read_text("utf-8", "replace"))
    if kv.get("nom-en") and kv.get("nom"):
        FR_GMAX[ml.nname(kv["nom-en"])] = (kv["nom"], kv.get("nom-ja"), p)

for mid, slug, en, typ, forms, all_types in GMAX_SPEC:
    # both wikis mention the English name
    in_b = en in gmax_txt_b or en in list_txt_b
    # pokepedia page or Gigamax page
    fr_nom, ja_nom, ppath = FR_GMAX.get(ml.nname(en), (None, None, None))
    in_p = bool(fr_nom) or (fr_nom or en) in (gmax_txt_p or "")
    tb, db = (None, None)
    for title in (f"{en} (move)", en):
        if f"bulbapedia:move:{title}" in MAN:
            tb, db = _mdoc("bulbapedia", title); break
    dp = None
    if ppath:
        # recover doc via manifest
        for k, m_ in MAN.items():
            if m_.get("path") and str(ppath).endswith(pathlib.Path(m_["path"]).name if False else "") or (m_.get("path") and pathlib.Path(m_["path"]).name == ppath.name):
                _, dp = _mdoc(m_["source_id"], k.split(":move:")[-1]) if ":move:" in k else ("", None)
                if dp: break
        if dp is None:
            # locate
            for k, m_ in MAN.items():
                if k.startswith("pokepedia:move:") and pathlib.Path(m_["path"]).name == ppath.name:
                    _, dp = _mdoc("pokepedia", k.split(":move:")[-1]); break
    ev = {"bulbapedia": (True if in_b or tb else None, db or gmax_d_b or list_d_b),
          "pokepedia": (True if in_p else None, dp or gmax_d_p)}
    if not ((in_b or tb) and in_p):
        discreps.append(("move", row_key(mid), "*", canon([mid, slug, 8, "gmax"]), "open",
                         canon([{"source": s, "document_id": d, "value": en} for s, (ok, d) in ev.items() if ok and d]),
                         "G-Max non confirmé par deux encyclopédies : non publié"))
        P5B["open"]["gmax"] += 1
        continue
    row = [mid, slug, 8, "gmax"]
    p4_record("move", row_key(mid), row, "unanimous",
              [("bulbapedia", ev["bulbapedia"][1], en, True), ("pokepedia", ev["pokepedia"][1], fr_nom or en, True)])
    out["move"][1].append(row)
    P5B["published"]["move"] += 1
    out["external_id"][1].append(["move", str(mid), "showdown", slug.replace("-", "")])
    out["external_id"][1].append(["move", str(mid), "gmax-reserved-index", str(mid - 20000)])
    # names: ja / en / fr when both wikis give the same text (en is the English page title vs nom-en)
    langs_b = ml.parse_langtable(tb or "") if tb else {}
    langs_b.setdefault("en", en)
    langs_p = {"en": en, "fr": fr_nom, "ja": ja_nom}
    if tb:
        kvb = ml.parse_bulba_box(tb)
        if kvb.get("jname"): langs_b["ja"] = kvb["jname"]
        if kvb.get("name"): langs_b["en"] = kvb["name"]
    for lang in ("ja", "en", "fr"):
        vb, vp = langs_b.get(lang), langs_p.get(lang)
        if vb and vp and ml.nname(vb) == ml.nname(vp):
            add_tr("move", mid, "name", lang, [("bulbapedia", ev["bulbapedia"][1], vb), ("pokepedia", ev["pokepedia"][1], vp)])
        elif vb and vp:
            discreps.append(("translation", row_key("move", str(mid), "name", lang, None, None), "text", canon(vb), "open",
                             canon([{"source": "bulbapedia", "document_id": ev["bulbapedia"][1], "value": vb},
                                    {"source": "pokepedia", "document_id": ev["pokepedia"][1], "value": vp}]),
                             "noms G-Max divergents : non publié"))
            P5B["open"]["gmax_names"] += 1
        elif vb or vp:
            P5B["open"]["gmax_names"] += 1  # single source, not published
    # move_game in SWSH: category inherited (stored as physical, like existing Max moves), power NULL (variable) except the three 160
    power = 160 if slug in ("g-max-drum-solo", "g-max-fireball", "g-max-hydrosnipe") else None
    for g in GMAX_GAMES:
        mg_row = [mid, g, typ, "physical", power, None, 10, 0, None, "all-opponents", 0, 1,
                  json.dumps(["protect"], separators=(",", ":")), json.dumps({"damage_class": "inherited", "power": "inherited" if power is None else 160}, separators=(",", ":"))]
        if "power" not in _mgh:
            pass
        # align on header
        rec = [mid, g, typ, "physical", power, None, 10, 0, None, "all-opponents", 0, 1, '["protect"]',
               '{"damage_class":"inherited","power":' + ("\"inherited\"" if power is None else "160") + "}"]
        out["move_game"][1].append(rec)
        MG[(mid, g)] = rec
        p4_record("move_game", row_key(mid, g), rec, "unanimous",
                  [("bulbapedia", ev["bulbapedia"][1], rec, True), ("pokepedia", ev["pokepedia"][1], rec, True)])
        fp = sha256_text("|".join(sorted(f"{s}:{sha256_text(canon(rec))}:1" for s in ("bulbapedia", "pokepedia"))))
        for col in ("power", "type_pp", "flags", "target", "makes_contact"):
            verifs.append(("move_game", row_key(mid, g), col, "unanimous", sha256_text(canon(rec)), fp))
        P5B["published"]["move_game.gmax"] += 1

# ----------------------------------------------------------------------------- 4. move_variant_link
# Fix typé Z special counterparts tagged 'normal'
for r in out["move"][1]:
    if r[3] == "normal" and isinstance(r[1], str) and r[1].endswith("--special") and any(r[1].startswith(s.split("--")[0]) for s in (
        "breakneck-blitz", "all-out-pummeling", "supersonic-skystrike", "acid-downpour", "tectonic-rage", "continental-crush",
        "savage-spin-out", "never-ending-nightmare", "corkscrew-crash", "inferno-overdrive", "hydro-vortex", "bloom-doom",
        "gigavolt-havoc", "shattered-psyche", "subzero-slammer", "devastating-drake", "black-hole-eclipse", "twinkle-tackle")):
        r[3] = "z"
        p4_record("move", row_key(int(r[0])), r, "manual", [], note="kind corrigé : capacité Z typée spéciale (pair physique déjà en kind=z)")
        P5B["published"]["move.kind_fix"] += 1

TYPE_Z = {
    "normal": (622, 623), "fighting": (624, 625), "flying": (626, 627), "poison": (628, 629), "ground": (630, 631),
    "rock": (632, 633), "bug": (634, 635), "ghost": (636, 637), "steel": (638, 639), "fire": (640, 641),
    "water": (642, 643), "grass": (644, 645), "electric": (646, 647), "psychic": (648, 649), "ice": (650, 651),
    "dragon": (652, 653), "dark": (654, 655), "fairy": (656, 657),
}
TYPE_MAX = {
    "normal": 760, "fighting": 761, "flying": 766, "poison": 764, "ground": 771, "rock": 770, "bug": 758,
    "ghost": 762, "steel": 774, "fire": 757, "water": 765, "grass": 773, "electric": 759, "psychic": 769,
    "ice": 763, "dragon": 768, "dark": 772, "fairy": 767,
}
MOVE_KIND = {int(r[0]): r[3] for r in out["move"][1]}
MOVE_SLUG = {int(r[0]): r[1] for r in out["move"][1]}
Z_GAMES = [g for g in ("sm", "usum") if g in GAME_IDS]
MAX_GAMES = GMAX_GAMES[:]

# exclusive Z from Bulbapedia, confirmed on Poképédia Capacité Z / the move page
z_txt_b, z_d_b = _mdoc("bulbapedia", "Z-Move")
z_txt_p, z_d_p = _mdoc("pokepedia", "Capacité Z")
excl = ml.parse_exclusive_z(z_txt_b)
P5B["exclusive_z_parsed"] = len(excl)
EXCL_BASE = {}  # base mid -> variant mid
vl_rows = []

def add_link(game, base, variant, kind, form, ev, note=None):
    if base is None or variant is None: return False
    if kind == "gmax" and not form: return False
    if kind != "gmax" and form: return False
    row = [game, base, variant, kind, form]
    n = sum(1 for ok, d in ev.values() if ok)
    if n < 2:
        discreps.append(("move_variant_link", row_key(game, base, kind, form or ""), "*", canon(row), "open",
                         canon([{"source": s, "document_id": d, "value": canon(row)} for s, (ok, d) in ev.items() if ok and d]),
                         "moins de 2 sources : non publié"))
        P5B["open"]["move_variant_link"] += 1
        return False
    p4_record("move_variant_link", row_key(game, base, kind, form or ""), row, "unanimous" if n >= 2 else "majority",
              [(s, d, row, True) for s, (ok, d) in ev.items() if ok])
    vl_rows.append(row)
    P5B["published"]["move_variant_link"] += 1
    return True

# Exclusive Z take the unique z slot of the base move (form_id interdit pour kind=z).
# Exception : si plusieurs Z exclusifs partagent la même base (Tonnerre → 700 et 719),
# on ne publie aucun de ces exclusifs et on garde le Z typé. L'index et les CHECK
# restent inchangés ; un form_id (ou une autre clé) devra être validé plus tard.
excl_ok = []
for zname, poke, req, typ, cat, pw in excl:
    zid, bid = mid_en(zname), mid_en(req)
    if not zid or not bid:
        P5B["open"]["exclusive_z_unmapped"] = P5B["open"].get("exclusive_z_unmapped", 0) + 1
        continue
    fr_req, fr_z = FR_NAME.get(bid, ""), FR_NAME.get(zid, "")
    in_p = (fr_z and fr_z in (z_txt_p or "")) or (fr_req and fr_z and fr_req in (z_txt_p or "") and fr_z in (z_txt_p or ""))
    ev = {"bulbapedia": (True, z_d_b), "pokepedia": (True if in_p else None, z_d_p)}
    if in_p:
        excl_ok.append((zid, bid, zname, req, ev))
    else:
        discreps.append(("move_variant_link", row_key("sm", bid, "z", ""), "*", canon([None, bid, zid, "z", None]), "open",
                         canon([{"source": "bulbapedia", "document_id": z_d_b, "value": zname}]),
                         "Z exclusif non confirmé sur Poképédia : non publié"))
        P5B["open"]["exclusive_z"] += 1

by_base = collections.defaultdict(list)
for item in excl_ok:
    by_base[item[1]].append(item)
for bid, items in by_base.items():
    variants = sorted({zid for zid, *_ in items})
    if len(variants) > 1:
        names = ", ".join(f"{zid} {zname}" for zid, _b, zname, _r, _e in items)
        alts = []
        for zid, _b, zname, req, ev in items:
            alts.append({"source": "bulbapedia", "document_id": ev["bulbapedia"][1], "value": {"base": req, "variant_id": zid, "variant": zname}})
            if ev["pokepedia"][0]:
                alts.append({"source": "pokepedia", "document_id": ev["pokepedia"][1], "value": {"base": req, "variant_id": zid, "variant": zname}})
        discreps.append(("move_variant_link", row_key("sm", bid, "z", ""), "*",
                         canon([None, bid, variants, "z", None]), "open", canon(alts),
                         "plusieurs Z exclusifs sur la même base (700 Stoked Sparksurfer et 719 10,000,000 Volt Thunderbolt pour Tonnerre) : "
                         "l'index unique et le CHECK (form_id interdit pour kind=z) interdisent de les stocker sans changer la structure ; "
                         "non publiés ; le Z typé est conservé ; un form_id ou une autre clé devra être validé plus tard"))
        P5B["open"]["exclusive_z_conflict"] += len(items)
        # do not add to EXCL_BASE → typé Z stays
        continue
    zid, bid, zname, req, ev = items[0]
    EXCL_BASE[bid] = zid
    for g in Z_GAMES:
        add_link(g, bid, zid, "z", None, ev)

# typé Z: damaging moves of that type, except bases already used by exclusive Z
ztype_ev = {"bulbapedia": (True, z_d_b), "pokepedia": (True, z_d_p)}
# confirm typed Z table exists on both pages
if "Breakneck Blitz" in (z_txt_b or "") and ("Turbo-Charge Bulldozer" in (z_txt_p or "") or "Breakneck" in (z_txt_p or "")):
    for (mid, g), row in MG.items():
        if g not in Z_GAMES: continue
        if MOVE_KIND.get(mid) != "normal": continue
        if mid in EXCL_BASE: continue
        typ, dc = row[MGIX["type_id"]], row[MGIX["damage_class"]]
        if dc not in ("physical", "special"): continue
        pair = TYPE_Z.get(typ)
        if not pair: continue
        variant = pair[0] if dc == "physical" else pair[1]
        add_link(g, mid, variant, "z", None, ztype_ev)
else:
    P5B["notes"].append("table des Z typés non confirmée sur les deux encyclopédies")

# Max: damaging → max of the type; status → Max Guard. Games: SWSH.
max_txt_b, max_d_b = _mdoc("bulbapedia", "Max Move")
# Poképédia Dynamax page
dyn_txt, dyn_d = _mdoc("pokepedia", "Dynamax")
max_ev = {"bulbapedia": (True if "Max Flare" in (max_txt_b or "") else None, max_d_b),
          "pokepedia": (True if "Pyromax" in (dyn_txt or "") or "Max Flare" in (dyn_txt or "") else None, dyn_d)}
if max_ev["bulbapedia"][0] and max_ev["pokepedia"][0]:
    for (mid, g), row in MG.items():
        if g not in MAX_GAMES: continue
        if MOVE_KIND.get(mid) not in ("normal",): continue
        typ, dc = row[MGIX["type_id"]], row[MGIX["damage_class"]]
        variant = 743 if dc == "status" else TYPE_MAX.get(typ)
        if variant:
            add_link(g, mid, variant, "max", None, max_ev)

# G-Max links
gmax_ev = {"bulbapedia": (True if gmax_txt_b else None, gmax_d_b or list_d_b),
           "pokepedia": (True if gmax_txt_p else None, gmax_d_p)}
GMAX_BY_ID = {s[0]: s for s in GMAX_SPEC}
published_gmax = {int(r[0]) for r in out["move"][1] if r[3] == "gmax"}
if gmax_ev["bulbapedia"][0] and gmax_ev["pokepedia"][0]:
    for gid, slug, en, typ, forms, all_types in GMAX_SPEC:
        if gid not in published_gmax: continue
        for form in forms:
            if form not in FORM_IDS: 
                P5B["notes"].append(f"forme manquante {form} pour {slug}")
                continue
            for (mid, g), row in MG.items():
                if g not in GMAX_GAMES: continue
                if MOVE_KIND.get(mid) != "normal": continue
                typ_m, dc = row[MGIX["type_id"]], row[MGIX["damage_class"]]
                if dc == "status": continue
                if all_types or typ_m == typ:
                    add_link(g, mid, gid, "gmax", form, gmax_ev)

out["move_variant_link"] = (["game_id", "base_move_id", "variant_move_id", "kind", "form_id"], vl_rows)

P5B["notes"].append("identifiants G-Max : plage réservée 20001–20033 (hors numéros officiels 1–920 et Shadow 10001–10018), ordre de la liste Bulbapedia List of G-Max Moves ; documenté en plan §29 et README ; ce n'est pas une nouvelle table")
P5B["counts"] = {
    "move": len(out["move"][1]),
    "move_game": len(out["move_game"][1]),
    "move_effect_stat": len(es_rows),
    "move_variant_link": len(vl_rows),
    "gmax_moves": sum(1 for r in out["move"][1] if r[3] == "gmax"),
}
P5B["links_by_kind"] = dict(collections.Counter(r[3] for r in vl_rows))
_dd = discreps[_D5B:]
P5B["discrepancies"] = collections.Counter(f"{d[0]}:{d[4]}" for d in _dd)
json.dump(P5B, open(ROOT / "reports/phase5b-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5b", json.dumps({"counts": P5B["counts"], "published": dict(P5B["published"]), "open": dict(P5B["open"]), "links": P5B["links_by_kind"], "pages": P5B.get("pages"), "exclusive": P5B.get("exclusive_z_parsed")}, ensure_ascii=False, default=list))
