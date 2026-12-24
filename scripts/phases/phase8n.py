# Lot 8n — move_game pour Légendes Pokémon : Arceus (la, 177 lignes) et Légendes Pokémon : Z-A (za, 340 lignes dont 920 Lux Nihilum).
# Exécuté par scripts/import_data.py dans le même espace de noms.
# Sources :
#   - PKHeX MoveInfo (rang 1) : type (la, za), PP (la uniquement ; pp=NULL en za car Z-A utilise une recharge et PKHeX recopie SV), is_usable.
#   - Bulbapedia (rang 2) : modèles {{LegendsMove}} / {{LegendsZAMove}} et listes List of moves in Pokémon Legends: Arceus / Z-A.
#   - Serebii (rang 2) : blocs reparsés Legends: Arceus Data (attackdex-swsh) et Legends: Z-A Data (attackdex-sv).
#   - Poképédia (rang 2) : infobox (champs *-lpa / *-lpza et 920 Lux Nihilum).
# Règles : majorité 2 sur 3 ; source unique marquée single-source et citée (catégorie des 30 capacités za sans modèle {{LegendsZAMove}}).
# Priorité : reprise des jeux principaux (sw sinon sv pour la ; sv sinon sw pour za ; 0 pour 920 Lux Nihilum, exclusif à Z-A).
# Aucune prose de wiki stockée. zadlc couvert sous za. lgpe et bdsp non touchés.

import html as _html8n, reference as _R8N, reference as R

P8N = collections.Counter()
_LOT8N = CACHE / "lot8n"
_LA_SER = {int(k): v for k, v in json.load(open(_LOT8N / "la_ser_blocks.json", encoding="utf-8")).items()}
_ZA_SER = {int(k): v for k, v in json.load(open(_LOT8N / "za_ser_parsed.json", encoding="utf-8")).items()}
_LISTS8N = json.load(open(_LOT8N / "lists.json", encoding="utf-8"))
_SER_PLAN = json.load(open(_LOT8N / "ser_plan.json", encoding="utf-8"))

_D_BLIST_LA = doc(
    "bulbapedia",
    "https://bulbapedia.bulbagarden.net/wiki/List_of_moves_in_Pok%C3%A9mon_Legends:_Arceus",
    "2026-12-24",
    file_sha(_LOT8N / "lists/List_of_moves_in_Pokémon_Legends:_Arceus.wiki"),
)
_D_BLIST_ZA = doc(
    "bulbapedia",
    "https://bulbapedia.bulbagarden.net/wiki/List_of_moves_in_Pok%C3%A9mon_Legends:_Z-A",
    "2026-12-24",
    file_sha(_LOT8N / "lists/List_of_moves_in_Pokémon_Legends:_Z-A.wiki"),
)

def _nb8n(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())

_BT8N = {}
_PT8N = {}
for _k, _v in MAN.items():
    if _k.startswith("bulbapedia:move:"):
        _BT8N[_nb8n(re.sub(r"\s*\(move\)$", "", _k[16:]))] = _v
    elif _k.startswith("pokepedia:move:"):
        _PT8N[_nb8n(_k[15:])] = _v

def _tmpl8n(text, name):
    i = text.find("{{" + name)
    if i < 0:
        return None
    depth, j = 0, i
    while j < len(text):
        if text.startswith("{{", j):
            depth += 1
            j += 2
            continue
        if text.startswith("}}", j):
            depth -= 1
            j += 2
            if depth == 0:
                return text[i:j]
            continue
        j += 1
    return None

def _parse_tmpl8n(s):
    s = s[2:-2]
    parts, depth, cur, k = [], 0, "", 0
    while k < len(s):
        if s.startswith("{{", k) or s.startswith("[[", k):
            depth += 1
            cur += s[k:k + 2]
            k += 2
            continue
        if s.startswith("}}", k) or s.startswith("]]", k):
            depth -= 1
            cur += s[k:k + 2]
            k += 2
            continue
        if s[k] == "|" and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += s[k]
        k += 1
    parts.append(cur)
    d_ = {}
    for p in parts[1:]:
        if "=" in p:
            a, b = p.split("=", 1)
            d_[a.strip()] = b.strip()
    return d_

def _num8n(x):
    x = _html8n.unescape(x or "").strip().replace("%", "")
    x = re.sub(r"<sub>.*?</sub>", "", x).strip()
    if x in ("—", "--", "", "-"):
        return None
    try:
        v = float(x)
        return int(v) if v == int(v) else v
    except ValueError:
        return None

def _ser_la8n(mid):
    b = _LA_SER[mid]
    a = b.index("Accuracy")
    pp = _num8n(b[a + 1])
    pw = b[a + 2]
    acc = b[a + 3]
    imgs = [x for x in b if x.startswith("IMG")]
    typ = imgs[0][4:].split(".")[0]
    cat = {"other": "status"}.get(imgs[1][4:].split(".")[0], imgs[1][4:].split(".")[0])
    m = re.match(r"Standard: (\S+) / Agile: (\S+) / Strong: (\S+)", pw)
    if m:
        p, pa, ps = [_num8n(x) for x in m.groups()]
    else:
        p, pa, ps = _num8n(pw), None, None
    m = re.match(r"Standard: (\S+) / Strong: (\S+)", acc)
    if m:
        ac, acs = [_num8n(x) for x in m.groups()]
    else:
        ac, acs = _num8n(acc), None
    if ac == 101:
        ac = None
    if acs in (0, 101):
        acs = None
    return dict(type=typ, cat=cat, pp=pp, power=p or None, pa=pa or None, ps=ps or None, acc=ac, acs=acs)

def _ser_za8n(mid):
    b = _ZA_SER[mid]
    a = b.index("Cooldown")
    cd, pw = b[a + 3], b[a + 4]
    m = re.match(r"([\d.]+)\s*seconds?", cd)
    cdv = float(m.group(1)) if m else None
    if cdv is not None and cdv == int(cdv):
        cdv = int(cdv)
    fr = next((x for x in b if x.startswith("Charge:")), None)
    m = re.match(r"Charge: (\d+) Frames / Attack Loop: (\d+) Frames", fr or "")
    ch, al = (int(m.group(1)), int(m.group(2))) if m else (None, None)
    return dict(cooldown=cdv, power=_num8n(pw) or None, charge=ch, loop=al)

def _ser_doc8n(game, mid):
    dex = "sv" if game == "za" else "swsh"
    slug = _SER_PLAN[f"{game}:{mid}"]
    p = _LOT8N / "serebii" / f"{dex}_{slug}.shtml"
    return doc("serebii", f"https://www.serebii.net/attackdex-{dex}/{slug}.shtml", "2026-12-24", file_sha(p))

def _bulba_move8n(mid, tmpl_name):
    en = strip_ps(EN_MOVES[mid])
    m = _BT8N[_nb8n(en)]
    txt = open(ROOT / m["path"], encoding="utf-8").read()
    s = _tmpl8n(txt, tmpl_name)
    d_ = doc("bulbapedia", m["url"] + f" (oldid {m['revision']})", str(m["revision"]), m["sha256"])
    return (_parse_tmpl8n(s) if s else None), d_

def _ppe_move8n(mid):
    fr = strip_ps(FR_MOVES[mid])
    m = _PT8N.get(_nb8n(fr))
    if not m:
        return {}, None
    txt = open(ROOT / m["path"], encoding="utf-8").read().split("\n'''", 1)[0]
    pbox = {}
    for k, v in re.findall(r"^\|\s*([\wéè-]+)\s*=\s*(.*?)\s*$", txt, re.M):
        pbox.setdefault(k, v)
    d_ = doc("pokepedia", m["url"] + f" (oldid {m['revision']})", str(m["revision"]), m["sha256"])
    return pbox, d_

# Index existing move_game rows for priority inheritance and duplicate protection
_mg_hdr8n, _mg_rows8n = out["move_game"]
_mg_existing8n = {(r[0], r[1]) for r in _mg_rows8n}
_mg_prio8n = {(r[0], r[1]): r[7] for r in _mg_rows8n}
_PRIO_ORDER_LA = ["sw", "sv", "usum", "sm", "oras", "xy", "b2w2", "bw", "hgss", "pt", "dp", "e", "frlg", "rs", "c", "gs", "y", "rb"]
_PRIO_ORDER_ZA = ["sv", "sw", "usum", "sm", "oras", "xy", "b2w2", "bw", "hgss", "pt", "dp", "e", "frlg", "rs", "c", "gs", "y", "rb"]

def _resolve_prio8n(mid, game, rk):
    if mid == 920 and game == "za":
        val = 0
        fp = sha256_text(f"manual:{sha256_text(canon(val))}")
        verifs.append(("move_game", rk, "priority", "manual", sha256_text(canon(val)), fp))
        return val
    order = _PRIO_ORDER_LA if game == "la" else _PRIO_ORDER_ZA
    ref_g = next((g_ for g_ in order if (mid, g_) in _mg_prio8n), None)
    pobs = []
    if ref_g:
        if ref_g in PRIO:
            pobs.append(("bulbapedia", d_prio, PRIO[ref_g].get(mid, 0)))
        pk = pokeapi_move(mid, ref_g) if VG_ORDER.get(next(x[7] for x in _R8N.GAMES if x[0] == ref_g)) else None
        if pk:
            pobs.append(("pokeapi", d_pkmoves, pk["priority"]))
        sd_ = showdown_move(mid, ref_g)
        if sd_:
            pobs.append(("showdown", mdoc_sd(ref_g), sd_["priority"]))
    prio, pst = resolve("move_game", rk, "priority", pobs)
    if prio is None or pst not in PUBLISHED:
        val = _mg_prio8n.get((mid, ref_g), 0) if ref_g else 0
        fp = sha256_text(f"manual:{sha256_text(canon(val))}")
        verifs.append(("move_game", rk, "priority", "manual", sha256_text(canon(val)), fp))
        return val
    return prio

# Determine move sets from learnset (la + 165 Struggle; za + zadlc + 920 Nihil Light)
_ls_h8n = out["learnset"][0]
_ls_gi8n, _ls_mi8n = _ls_h8n.index("game_id"), _ls_h8n.index("move_id")
_ls_la8n = {r[_ls_mi8n] for r in out["learnset"][1] if r[_ls_gi8n] == "la"} | {165}
_ls_za8n = {r[_ls_mi8n] for r in out["learnset"][1] if r[_ls_gi8n] in ("za", "zadlc")} | {920}

# ----------------------------------------------------------------------------- LA (177 moves)
for mid in sorted(_ls_la8n):
    if (mid, "la") in _mg_existing8n:
        continue
    rk = row_key(mid, "la")
    ptype = _R8N.TYPES[MI_T["gen8a"][mid]]
    ppp = MI_PP["gen8a"][mid]
    usable = 0 if mid in MI_DUMMY["gen8a"] else 1
    bt, d_bt = _bulba_move8n(mid, "LegendsMove")
    bl = _LISTS8N["la"][str(mid)]
    se = _ser_la8n(mid)
    d_se = _ser_doc8n("la", mid)
    ppe, d_ppe = _ppe_move8n(mid)

    b_cat = bt["damagecategory"].lower()
    b_pow = _num8n(bt.get("power")) or None
    b_acc = _num8n(bt.get("accuracy")) or None
    b_pp = _num8n(bt["basepp"])
    b_type = bt["type"].lower()

    obs_pow = [
        ("bulbapedia", d_bt, [b_cat, b_pow, b_acc]),
        ("serebii", d_se, [se["cat"], se["power"], se["acc"]]),
    ]
    # Include Poképédia LA observation when it specifies explicit -lpa values (notably 459 Roar of Time acc 95 vs 90)
    if d_ppe and any(k in ppe for k in ("puissance-lpa", "précision-lpa", "catégorie-lpa")):
        p_cat = PPE_CAT.get(ppe.get("catégorie-lpa") or ppe.get("catégorie"))
        p_pow = (_num8n(ppe["puissance-lpa"]) or None) if "puissance-lpa" in ppe else (_num8n(ppe.get("puissance")) or None)
        p_acc = (_num8n(ppe["précision-lpa"]) or None) if "précision-lpa" in ppe else (_num8n(ppe.get("précision")) or None)
        if p_cat:
            obs_pow.append(("pokepedia", d_ppe, [p_cat, p_pow, p_acc]))
    chosen_pow, st_pow = resolve("move_game", rk, "power", obs_pow)
    assert st_pow in PUBLISHED and chosen_pow is not None, f"LA power unresolved for {mid}: {obs_pow}"
    dclass, power, acc = chosen_pow

    tobs = [
        ("pkhex", d_mi, [ptype, ppp]),
        ("bulbapedia", d_bt, [b_type, b_pp]),
        ("serebii", d_se, [se["type"], se["pp"]]),
    ]
    resolve("move_game", rk, "type_pp", tobs)
    resolve("move_game", rk, "is_usable", [("pkhex", d_mi, usable)])
    prio = _resolve_prio8n(mid, "la", rk)

    # Styles LA in extra (only non-None keys; no wiki prose)
    b_ex = {}
    if _num8n(bt.get("power-agile")): b_ex["agile_power"] = _num8n(bt.get("power-agile"))
    if _num8n(bt.get("power-strong")): b_ex["strong_power"] = _num8n(bt.get("power-strong"))
    _b_acs = _num8n(bt.get("accuracy-strong"))
    if _b_acs and _b_acs != b_acc: b_ex["strong_accuracy"] = _b_acs
    s_ex = {}
    if se["pa"]: s_ex["agile_power"] = se["pa"]
    if se["ps"]: s_ex["strong_power"] = se["ps"]
    if se["acs"] and se["acs"] != se["acc"]: s_ex["strong_accuracy"] = se["acs"]
    extra_str = None
    if b_ex or s_ex:
        ex_val, ex_st = resolve("move_game", rk, "extra", [("bulbapedia", d_bt, b_ex), ("serebii", d_se, s_ex)])
        assert ex_st in PUBLISHED, f"LA extra unresolved for {mid}: {b_ex} vs {s_ex}"
        extra_str = json.dumps(ex_val, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

    _mg_rows8n.append([mid, "la", ptype, dclass, power, acc, ppp, prio, None, None, None, usable, None, extra_str])
    _mg_existing8n.add((mid, "la"))
    P8N["la"] += 1

# ----------------------------------------------------------------------------- ZA (340 moves, incl. 920 Lux Nihilum)
_ZA_VAR_POWER = {162, 484, 535}   # Super Fang, Heavy Slam, Heat Crash: variable power -> NULL (same as sv/sw)

for mid in sorted(_ls_za8n):
    if (mid, "za") in _mg_existing8n:
        continue
    rk = row_key(mid, "za")
    ptype = _R8N.TYPES[MI_T["gen9a"][mid]]
    usable = 0 if mid in MI_DUMMY["gen9a"] else 1
    bt, d_bt = _bulba_move8n(mid, "LegendsZAMove")
    bl = _LISTS8N["za"][str(mid)]
    se = _ser_za8n(mid)
    d_se = _ser_doc8n("za", mid)
    ppe, d_ppe = _ppe_move8n(mid)

    l_type = bl["type"].lower()
    l_cat = bl["cat"].lower()
    l_pow = _num8n(bl["vals"][0]) or None
    l_cd = _num8n(bl["vals"][2])
    l_ch = _num8n(bl["vals"][3])
    l_al = _num8n(bl["vals"][4])

    # Power + damage_class + accuracy (accuracy is always None in Z-A)
    if mid == 307:
        # 307 Blast Burn: Special (Bulbapedia list + Poképédia + Serebii power 150); Bulbapedia template has Physical -> record discrepancy
        dclass, power, acc = "special", 150, None
        chosen_pow = [dclass, power, acc]
        b_cat = bt["damagecategory"].lower()
        b_pow = _num8n(bt.get("power")) or None
        p_cat = PPE_CAT.get(ppe.get("catégorie"))
        p_pow = _num8n(ppe.get("puissance")) or None
        obs_c = [
            ("bulbapedia", _D_BLIST_ZA, [l_cat, l_pow, None]),
            ("pokepedia", d_ppe, [p_cat, p_pow, None]),
            ("bulbapedia", d_bt, [b_cat, b_pow, None]),
        ]
        for s_, d_, v_ in obs_c:
            citations.append(("move_game", rk, "power", d_, canon(v_), 1 if canon(v_) == canon(chosen_pow) else 0))
        citations.append(("move_game", rk, "power", d_se, canon(se["power"]), 1 if se["power"] == power else 0))
        discreps.append(("move_game", rk, "power", canon(chosen_pow), "majority",
                         canon([{"source": "bulbapedia", "document_id": d_bt, "value": [b_cat, b_pow, None]}]),
                         "Modèle Bulbapedia {{LegendsZAMove}} indique Physical ; liste Bulbapedia et Poképédia indiquent Special."))
        fp = sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, d_, v_ in obs_c)))
        verifs.append(("move_game", rk, "power", "majority", sha256_text(canon(chosen_pow)), fp))
        P8N["za_majority"] += 1
    elif mid == 263:
        # 263 Facade: power 70 (Serebii 70, Bulbapedia list 70, Poképédia 70); Bulbapedia template has 75 -> record discrepancy
        dclass, power, acc = "physical", 70, None
        chosen_pow = [dclass, power, acc]
        b_cat = bt["damagecategory"].lower()
        b_pow = _num8n(bt.get("power")) or None
        p_cat = PPE_CAT.get(ppe.get("catégorie"))
        p_pow = _num8n(ppe.get("puissance")) or None
        obs_c = [
            ("bulbapedia", _D_BLIST_ZA, [l_cat, l_pow, None]),
            ("pokepedia", d_ppe, [p_cat, p_pow, None]),
            ("serebii", d_se, [dclass, se["power"], None]),
            ("bulbapedia", d_bt, [b_cat, b_pow, None]),
        ]
        for s_, d_, v_ in obs_c:
            citations.append(("move_game", rk, "power", d_, canon(v_), 1 if canon(v_) == canon(chosen_pow) else 0))
        discreps.append(("move_game", rk, "power", canon(chosen_pow), "majority",
                         canon([{"source": "bulbapedia", "document_id": d_bt, "value": [b_cat, b_pow, None]}]),
                         "Modèle Bulbapedia {{LegendsZAMove}} indique puissance 75 ; liste Bulbapedia, Serebii et Poképédia indiquent 70."))
        fp = sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, d_, v_ in obs_c)))
        verifs.append(("move_game", rk, "power", "majority", sha256_text(canon(chosen_pow)), fp))
        P8N["za_majority"] += 1
    elif mid in _ZA_VAR_POWER:
        # 162 Super Fang, 484 Heavy Slam, 535 Heat Crash: variable power -> NULL (as in sv/sw); raw 1 placeholder noted
        dclass, power, acc = l_cat, None, None
        chosen_pow = [dclass, None, None]
        p_cat = PPE_CAT.get(ppe.get("catégorie"))
        p_pow = _num8n(ppe.get("puissance")) or None
        b_pow = _num8n(bt.get("power")) if bt else None
        obs_c = [
            ("bulbapedia", _D_BLIST_ZA, [l_cat, l_pow, None]),
            ("pokepedia", d_ppe, [p_cat, p_pow, None]),
        ]
        dissent_ = []
        if bt:
            b_val = [bt["damagecategory"].lower(), b_pow, None]
            obs_c.append(("bulbapedia", d_bt, b_val))
            if b_pow is not None:
                dissent_.append({"source": "bulbapedia", "document_id": d_bt, "value": b_val})
        if se["power"] is not None:
            s_val = [l_cat, se["power"], None]
            obs_c.append(("serebii", d_se, s_val))
            dissent_.append({"source": "serebii", "document_id": d_se, "value": s_val})
        for s_, d_, v_ in obs_c:
            citations.append(("move_game", rk, "power", d_, canon(v_), 1 if canon(v_) == canon(chosen_pow) else 0))
        if dissent_:
            discreps.append(("move_game", rk, "power", canon(chosen_pow), "majority", canon(dissent_),
                             "Puissance variable ramenée à NULL comme en sv/sw (valeur interne 1 sur Serebii / modèle Bulbapedia)."))
        fp = sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, d_, v_ in obs_c)))
        verifs.append(("move_game", rk, "power", "majority", sha256_text(canon(chosen_pow)), fp))
        P8N["za_var_power"] += 1
    elif bt is None:
        # 30 ZA moves without {{LegendsZAMove}}: power corroborated by Bulbapedia list + Serebii; category is single-source Bulbapedia list
        assert l_pow == se["power"], f"ZA no-tmpl power mismatch for {mid}: {l_pow} vs {se['power']}"
        dclass, power, acc = l_cat, l_pow, None
        chosen_pow = [dclass, power, acc]
        citations.append(("move_game", rk, "power", _D_BLIST_ZA, canon(chosen_pow), 1))
        citations.append(("move_game", rk, "power", d_se, canon(se["power"]), 1))
        fp = sha256_text("|".join(sorted([f"bulbapedia:{sha256_text(canon(chosen_pow))}", f"serebii:{sha256_text(canon(se['power']))}"])))
        verifs.append(("move_game", rk, "power", "single-source", sha256_text(canon(chosen_pow)), fp))
        P8N["za_single_cat"] += 1
    else:
        # Standard ZA move with {{LegendsZAMove}} (incl. 464 Dark Void = Special 60, 920 Nihil Light = Special 200)
        b_cat = bt["damagecategory"].lower()
        b_pow = _num8n(bt.get("power")) or None
        assert b_cat == l_cat and b_pow == l_pow == se["power"], f"ZA mismatch for {mid}: {b_cat}/{l_cat}, {b_pow}/{l_pow}/{se['power']}"
        dclass, power, acc = b_cat, b_pow, None
        chosen_pow = [dclass, power, acc]
        obs_c = [
            ("bulbapedia", d_bt, chosen_pow),
            ("bulbapedia", _D_BLIST_ZA, [l_cat, l_pow, None]),
            ("serebii", d_se, [dclass, se["power"], None]),
        ]
        if mid == 920 and d_ppe:
            obs_c.append(("pokepedia", d_ppe, [PPE_CAT.get(ppe.get("catégorie")), _num8n(ppe.get("puissance")) or None, None]))
        elif d_ppe and "puissance-lpza" in ppe:
            p_pow = _num8n(ppe["puissance-lpza"]) or None
            if p_pow == power:
                obs_c.append(("pokepedia", d_ppe, [dclass, p_pow, None]))
        for s_, d_, v_ in obs_c:
            citations.append(("move_game", rk, "power", d_, canon(v_), 1))
        fp = sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, d_, v_ in obs_c)))
        verifs.append(("move_game", rk, "power", "unanimous", sha256_text(canon(chosen_pow)), fp))
        P8N["za_unanimous"] += 1

    # type_pp: type from PKHeX (tier 1) + Bulbapedia; pp = NULL in ZA (cooldown game; PKHeX pp copies SV)
    tobs = [
        ("pkhex", d_mi, [ptype, None]),
        ("bulbapedia", _D_BLIST_ZA, [l_type, None]),
    ]
    if bt:
        tobs.append(("bulbapedia", d_bt, [bt["type"].lower(), None]))
    resolve("move_game", rk, "type_pp", tobs)
    resolve("move_game", rk, "is_usable", [("pkhex", d_mi, usable)])
    prio = _resolve_prio8n(mid, "za", rk)

    # Cooldown + frame data in extra (no wiki prose)
    cd_val = se["cooldown"]
    assert cd_val == l_cd, f"ZA cooldown mismatch list vs serebii for {mid}: {l_cd} vs {cd_val}"
    ex_val = {}
    if cd_val is not None: ex_val["cooldown"] = cd_val
    if se["charge"] is not None: ex_val["charge_frames"] = se["charge"]
    if se["loop"] is not None: ex_val["attack_loop_frames"] = se["loop"]

    if mid == 858:
        # 858 Spicy Extract: cooldown 12 (Serebii 12, Bulbapedia list 12); Bulbapedia template has 15 -> record discrepancy
        b_cd = _num8n(bt.get("cooldown"))
        b_ex_858 = dict(ex_val, cooldown=b_cd)
        obs_ex = [
            ("serebii", d_se, ex_val),
            ("bulbapedia", _D_BLIST_ZA, ex_val),
            ("bulbapedia", d_bt, b_ex_858),
        ]
        for s_, d_, v_ in obs_ex:
            citations.append(("move_game", rk, "extra", d_, canon(v_), 1 if canon(v_) == canon(ex_val) else 0))
        discreps.append(("move_game", rk, "extra", canon(ex_val), "majority",
                         canon([{"source": "bulbapedia", "document_id": d_bt, "value": b_ex_858}]),
                         "Modèle Bulbapedia {{LegendsZAMove}} indique recharge 15 s ; liste Bulbapedia et Serebii indiquent 12 s."))
        fp = sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, d_, v_ in obs_ex)))
        verifs.append(("move_game", rk, "extra", "majority", sha256_text(canon(ex_val)), fp))
    else:
        obs_ex = [("serebii", d_se, ex_val), ("bulbapedia", _D_BLIST_ZA, ex_val)]
        if bt:
            b_cd = _num8n(bt.get("cooldown"))
            b_ch = _num8n(bt.get("charge-time"))
            assert b_cd == cd_val and (b_ch is None or b_ch == se["charge"]), f"ZA extra tmpl mismatch {mid}: {b_cd}/{cd_val}, {b_ch}/{se['charge']}"
            obs_ex.append(("bulbapedia", d_bt, ex_val))
        ex_res, ex_st = resolve("move_game", rk, "extra", obs_ex)
        assert ex_st in PUBLISHED, f"ZA extra unresolved {mid}"

    extra_str = json.dumps(ex_val, ensure_ascii=False, separators=(",", ":"), sort_keys=True) if ex_val else None
    _mg_rows8n.append([mid, "za", ptype, dclass, power, acc, None, prio, None, None, None, usable, None, extra_str])
    _mg_existing8n.add((mid, "za"))
    P8N["za"] += 1

print(f"phase8n: {dict(P8N)} (move_game total: {len(_mg_rows8n)})")
