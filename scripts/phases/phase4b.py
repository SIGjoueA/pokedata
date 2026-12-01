# Phase 4, lot 4b (first sub-lot): Shadow / Purified moves, Mega-exclusive moves, friendship, trade costs, IV floors,
# lucky Pokémon, raid tiers and the GO type chart. Runs after phase4 (same namespace: GMT, GM_DATE, d_gm, p4_record, …).
# Rule: the GAME_MASTER is game data. Anything it does not hold is voted 2 of 3 between tier-2 wikis (Bulbapedia, Serebii,
# Pokémon GO Wiki; Poképédia has no page for these mechanics). Fewer than 2 concordant sources: no value, discrepancy 'open'.
P4B = collections.defaultdict(collections.Counter)
_D4B = len(discreps)

_p4_record_4a = p4_record
def p4_record(table, rk, chosen, status, obs, note=None, rule=None):
    """Same as phase4's, but observations citing the same document are merged (one citation per document)."""
    by_doc = {}
    for s_, d_, o_, a_ in obs:
        if d_ in by_doc:
            s0, o0, a0 = by_doc[d_]
            o0 = o0 if isinstance(o0, dict) and "observations" in o0 else {"observations": [o0]}
            if o_ not in o0["observations"]: o0["observations"].append(o_)
            by_doc[d_] = (s0, o0, a0 and a_)
        else:
            by_doc[d_] = (s_, o_, a_)
    _p4_record_4a(table, rk, chosen, status, [(s_, d_, o_, a_) for d_, (s_, o_, a_) in by_doc.items()], note=note, rule=rule)

def _page(key):
    t_, d_ = _wdoc(key)
    return (t_ or ""), d_
B_TRADE, d_btrade = _page("bulbapedia-go:page:Trade (GO)")
B_IV, d_biv = _page("bulbapedia-go:page:Individual values")
B_RAID, d_braid = _page("bulbapedia-go:page:Raid Battle (GO)")
B_SRAID, d_bsraid = _page("bulbapedia-go:page:Shadow Raid")
B_MRAID, d_bmraid = _page("bulbapedia-go:page:Mega Raid")
B_SHADOW, d_bshadow = _page("bulbapedia-go:page:Shadow Pokémon (GO)")
F_TRADE, d_ftrade = _page("pogowiki:page:Trading")
F_LUCKY, d_flucky = _page("pogowiki:page:Lucky Pokémon")
F_CP, d_fcp = _page("pogowiki:page:Combat Power")
F_RAID, d_fraid = _page("pogowiki:page:Raid Battle")
F_WEATHER, d_fweather = _page("pogowiki:page:Weather")
F_SHADOW, d_fshadow = _page("pogowiki:page:Shadow Pokémon")
S_TRADE, d_strade = _page("serebii-go:trades")
S_LUCKY, d_slucky = _page("serebii-go:luckypokemon")
S_RAID, d_sraid = _page("serebii-go:raidbattles")
S_RESEARCH, d_sresearch = _page("serebii-go:research")
S_SHADOW, d_sshadow = _page("serebii-go:shadowpokemon")
_num = lambda x: int(x.replace(",", ""))
_noref = lambda x: re.sub(r"(?s)<ref[^>]*?/>|<ref.*?</ref>|<!--.*?-->", "", x)

def vote(table, rk, fields, gm=None, wiki=None, note=None, publish_partial=True):
    """fields: list of column names voted. gm: {col: value} from the GAME_MASTER (game data). wiki: list of (source, doc, {col: value}).
    Returns (values, status) or (None, None) when a field has no value (row not published, discrepancy 'open')."""
    gm = gm or {}; wiki = [w for w in (wiki or []) if w[1] is not None]
    vals, rank, obs, missing = {}, [], [], []
    for c in fields:
        if c in gm:
            vals[c] = gm[c]; rank.append(3); continue
        # one vote per source (a wiki cited through two of its pages still counts once; the GAME_MASTER counts as a source
        # only for derived values passed in `wiki` under "go-gm")
        by_src = collections.defaultdict(set)
        for w in wiki:
            if c in w[2]: by_src[w[0]].add(canon(w[2][c]))
        seen = collections.Counter(v for vs in by_src.values() for v in vs)
        best = seen.most_common()
        if best and best[0][1] >= 2 and (len(best) == 1 or best[1][1] < best[0][1]):
            vals[c] = json.loads(best[0][0])
            rank.append(2 if (best[0][1] >= 3 and len(best) == 1) else 1)
        else:
            missing.append(c)
    for s_, d_, o_ in wiki:
        o2 = {c: o_[c] for c in fields if c in o_}
        if o2: obs.append((s_, d_, o2, all(c in vals and canon(vals[c]) == canon(v) for c, v in o2.items())))
    if gm: obs.append(("go-gm", d_gm, gm, True))
    if missing:
        alts = [{"source": s_, "document_id": d_, "value": o_} for s_, d_, o_, a_ in obs]
        if alts:
            discreps.append((table, rk, ",".join(missing), canon(None), "open", canon(alts), note or "moins de 2 sources concordantes"))
        P4B["open"][table] += 1
        if not publish_partial or not vals or set(missing) & set(fields[:1]):
            return None, None
    status = {3: "game-data", 2: "unanimous", 1: "majority"}[min(rank)] if rank else "majority"
    return vals, status

def record(table, rk, row, status, obs_cols, wiki, gm, note=None):
    obs = []
    for s_, d_, o_ in (wiki or []):
        if d_ is None: continue
        o2 = {c: o_[c] for c in obs_cols if c in o_}
        if o2: obs.append((s_, d_, o2, all(canon(row.get(c)) == canon(v) for c, v in o2.items())))
    if gm: obs.append(("go-gm", d_gm, gm, True))
    dissent = any(not a_ for *_, a_ in obs)
    p4_record(table, rk, row if isinstance(row, list) else list(row.values()), status, obs, note=note,
              rule=("majority" if dissent and status != "game-data" else None))

# ----------------------------------------------------------------------------- Frustration / Return (shadow-only / purified-only)
_ls_keys = {(r[0], r[1]) for r in gl_rows}
for fid, t in sorted(FORM_TPL.items()):
    sh_ = gm_tpl[t][2].get("shadow")
    if not sh_ or fid not in GO_FORMS: continue
    for mv_, st_ in ((sh_.get("shadowChargeMove"), "shadow-only"), (sh_.get("purifiedChargeMove"), "purified-only")):
        if not mv_ or mv_ not in GO_MOVES: P4B["shadow"]["move-unknown"] += 1; continue
        if (fid, mv_) in _ls_keys: P4B["shadow"]["already"] += 1; continue
        gl_rows.append([fid, mv_, st_, GM_DATE, None]); _ls_keys.add((fid, mv_)); P4B["shadow"][st_] += 1
        p4_record("go_learnset", row_key(fid, mv_, GM_DATE), [fid, mv_, st_, GM_DATE, None], "game-data",
                  [("go-gm", d_gm, {"template": t, "shadow": sh_}, True)])
# Apex Shadow templates (…_S: Lugia, Ho-Oh) carry AEROBLAST_PLUS / SACRED_FIRE_PLUS: no matching form in `form` (lot 4c)
P4B["apex"] = collections.Counter(t for t in GMT if re.match(r"V\d{4}_POKEMON_\w+_S$", t) and "shadow" in GMT[t].get("pokemonSettings", {}))

# ----------------------------------------------------------------------------- Mega-exclusive moves (VM_MOVE_TEMP_EVOLUTION_*)
# base move: the regular V####_MOVE_* template with the same vfxName (e.g. myst_fire → MYSTICAL_FIRE), else the slug
_gm_move_id = {r[0]: r[1] for r in gm_rows}
VFX = {}
for t_, d_ in GMT.items():
    if re.match(r"V\d{4}_MOVE_", t_) and "moveSettings" in d_ and d_["moveSettings"].get("vfxName"):
        mid0 = d_["moveSettings"]["movementId"]
        if _gm_move_id.get(mid0): VFX.setdefault(d_["moveSettings"]["vfxName"], _gm_move_id[mid0])
for (dex_, te_), (t_, mid_) in sorted(VM_MEGA.items()):
    ms_ = GMT[t_]["moveSettings"]
    if mid_ in GO_MOVES: continue
    base_ = VFX.get(ms_.get("vfxName")) or MOVE_SLUG.get((ms_.get("vfxName") or "").replace("_", "-"))
    gm_rows.append([mid_, base_, "charged"]); GO_MOVES.add(mid_)
    p4_record("go_move", row_key(mid_), [mid_, base_, "charged"], "game-data", [("go-gm", d_gm, {"template": t_, "vfx": ms_.get("vfxName"), "kind": "charged"}, True)])
    row = {"go_move_id": mid_, "valid_from": GM_DATE, "valid_to": None, "type_id": GO_TYPE.get(ms_.get("pokemonType")), "pve_power": int(ms_.get("power", 0)),
           "pve_energy": ms_.get("energyDelta"), "pve_duration_ms": ms_.get("durationMs"), "pve_damage_window_start_ms": ms_.get("damageWindowStartMs"),
           "pve_damage_window_end_ms": ms_.get("damageWindowEndMs"), "pvp_power": None, "pvp_energy": None, "pvp_turns": None, "pvp_buffs": None}
    gms_rows.append([row[c] for c in GMS_COLS]); P4B["mega_moves"]["added"] += 1
    p4_record("go_move_stats", row_key(mid_, GM_DATE), [row[c] for c in GMS_COLS], "game-data", [("go-gm", d_gm, {"template": t_, **ms_}, True)])

# ----------------------------------------------------------------------------- friendship levels (GAME_MASTER)
fr_rows = []
for lv_ in range(6):
    f_ = GMT.get(f"FRIENDSHIP_LEVEL_{lv_}", {}).get("friendshipMilestoneSettings")
    if not f_: continue
    row = [lv_, GM_DATE, None, f_.get("minPointsToReach", 0), f_.get("attackBonusPercentage"), f_.get("raidBallBonus", 0),
           f_.get("tradingDiscount", 0.0), 1 if f_.get("unlockedLuckyFriendApplicator") else 0, canon(f_.get("unlockedTrading", []))]
    fr_rows.append(row)
    p4_record("go_friendship_level", row_key(lv_, GM_DATE), row, "game-data", [("go-gm", d_gm, {"template": f"FRIENDSHIP_LEVEL_{lv_}", **f_}, True)])
out["go_friendship_level"] = (["level", "valid_from", "valid_to", "min_points", "attack_bonus", "raid_ball_bonus", "trading_discount",
                               "lucky_friend_applicator", "unlocked_trading"], fr_rows)
FR = {r[0]: r for r in fr_rows}

# ----------------------------------------------------------------------------- trade costs (wikis 2 of 3, GAME_MASTER for what is possible)
CATS = ["regular-in-dex", "special-in-dex", "regular-new", "special-new"]
tc_obs = collections.defaultdict(list)    # (cat, level) -> [(source, doc, value)]
_m = re.search(r"(?s)==Stardust costs==(.*?)\n\|\}", B_TRADE)
if _m and "Forever Friend" in _m.group(1):
    v_ = [_num(x) for x in re.findall(r"\{\{Stardust\}\}([\d,]+)", _m.group(1))]
    if len(v_) == 21 and "Cannot trade" in _m.group(1):
        for i_, lv_ in enumerate(range(6)): tc_obs[("regular-in-dex", lv_)].append(("bulbapedia", d_btrade, v_[i_]))
        for k_, cat in enumerate(CATS[1:]):
            tc_obs[(cat, 0)].append(("bulbapedia", d_btrade, None))
            for i_, lv_ in enumerate(range(1, 6)): tc_obs[(cat, lv_)].append(("bulbapedia", d_btrade, v_[6 + 5 * k_ + i_]))
_m = re.search(r"(?s)The Stardust Requirements are as follows(.*?)Special Trades", S_TRADE)
if _m and "Good" in _m.group(1) and "Best" in _m.group(1):
    v_ = [_num(x) for x in re.findall(r"(?m)^([\d,]+) \|", _m.group(1))]
    if len(v_) == 16:
        for k_, cat in enumerate(CATS):
            for i_, lv_ in enumerate(range(1, 5)): tc_obs[(cat, lv_)].append(("serebii", d_strade, v_[4 * k_ + i_]))
_m = re.search(r"(?s)Below there is a table with all possible costs.*?\{\|(.*?)\n\|\}", F_TRADE)
if _m:
    for lbl, lv_ in (("Good Friend", 1), ("Great Friend", 2), ("Ultra Friend", 3), ("Best Friend", 4)):
        r_ = re.search(r"\|\s*" + lbl + r"\s*\n\|\s*([\d,]+)\s*\n\|\s*([\d,]+)\s*\n\|\s*([\d,]+)\s*\n\|\s*([\d,]+)", _m.group(1))
        if r_:
            a, b, c, d = (_num(x) for x in r_.groups())   # columns: regular registered, regular new, special registered, special new
            for cat, v in (("regular-in-dex", a), ("regular-new", b), ("special-in-dex", c), ("special-new", d)):
                tc_obs[(cat, lv_)].append(("pogowiki", d_ftrade, v))
if "regular trade is always 100 Stardust regardless the friendship level" in F_TRADE:
    for lv_ in (0, 5): tc_obs[("regular-in-dex", lv_)].append(("pogowiki", d_ftrade, 100))
tc_rows = []
_ut = {0: "REGULAR_IN_POKEDEX", 1: "SPECIAL_IN_POKEDEX", 2: "REGULAR_NON_POKEDEX", 3: "LEGENDARY_NON_POKEDEX"}
for cat in CATS:
    for lv_ in range(6):
        rk = row_key(cat, lv_, GM_DATE)
        wiki = [(s_, d_, {"stardust": v}) for s_, d_, v in tc_obs.get((cat, lv_), [])]
        gm = None
        if lv_ in FR and _ut[CATS.index(cat)] not in json.loads(FR[lv_][8]):
            gm = {"stardust": None}                     # trade type not unlocked at this friendship level: impossible
        if lv_ == 5 and 4 in FR and FR[5][6] == FR[4][6] and gm is None:
            # Forever Friend: same tradingDiscount as Best Friend in the GAME_MASTER → same cost as level 4 (derived)
            l4 = [w for w in tc_obs.get((cat, 4), [])]
            c4 = collections.Counter(v for _, _, v in l4).most_common(1)
            if c4 and c4[0][1] >= 2:
                wiki.append(("go-gm", d_gm, {"stardust": c4[0][0]}))
        vals, st = vote("go_trade_cost", rk, ["stardust"], gm=gm, wiki=wiki)
        if vals is None: continue
        row = [cat, lv_, GM_DATE, None, vals["stardust"]]
        tc_rows.append(row); P4B["trade_cost"][st] += 1
        p4_record("go_trade_cost", rk, row, st, [(s_, d_, o_, canon(o_["stardust"]) == canon(vals["stardust"])) for s_, d_, o_ in wiki] +
                      ([("go-gm", d_gm, {"friendship_level": lv_, "unlocked_trading": json.loads(FR[lv_][8]) if lv_ in FR else None,
                                         "trading_discount": FR[lv_][6] if lv_ in FR else None}, True)] if lv_ in FR else []),
                  note=("niveau 5 : coût du niveau 4, même remise tradingDiscount dans le GAME_MASTER" if lv_ == 5 and cat != "regular-in-dex" else None),
                  rule=("majority" if any(canon(o_["stardust"]) != canon(vals["stardust"]) for _, _, o_ in wiki) else None))
out["go_trade_cost"] = (["category", "friendship_level", "valid_from", "valid_to", "stardust"], tc_rows)

# ----------------------------------------------------------------------------- IV floors
ivw = collections.defaultdict(lambda: collections.defaultdict(dict))   # source_key -> wiki source -> {col: value}
def _put(src, wsrc, doc_, **kv):
    if doc_ is not None:
        ivw[src][(wsrc, doc_)].update(kv)
# Bulbapedia « Individual values » (GO table): listed floors; unlisted encounter types have no floor (0)
_m = re.search(r"(?s)minimum IV guarantees.*?\{\|(.*?)\n\|\}", B_IV)
if _m:
    for lbl, iv in re.findall(r"\|\s*(?:style=\"[^\"]*\"\s*\|\s*)?([^\n]+)\n!\s*\{\{GO IV\|(\d+)\}\}", _m.group(1)):
        iv = int(iv)
        for part in lbl.split("<br>"):
            k = None
            if "Good Friend" in part: k = "trade-1"
            elif "Great Friend" in part: k = "trade-2"
            elif "Ultra Friend" in part: k = "trade-3"
            elif "Best Friend" in part: k = "trade-4"
            elif "Lucky Trade" in part: k = "trade-lucky"
            elif "Weather-boosted" in part and "wild" in part: k = "wild-weather-boosted"
            elif "Weather-boosted" in part and "Shadow" in part: k = "rocket-weather-boosted"
            elif "Giovanni" in part: k = "rocket-giovanni"
            elif "Shadow Raids" in part: k = "shadow-raid"
            elif "Egg" in part: k = "egg"
            elif "Research" in part: k = "research"
            elif "{{GO|Raid Battle}}" in part: k = "raid"
            if k: _put(k, "bulbapedia", d_biv, min_iv=iv)
    if "Unlisted encounter types have no guaranteed IV floor" in B_IV:
        for k in ("wild", "rocket", "max-battle", "super-mega-raid", "gbl-reward"):
            _put(k, "bulbapedia", d_biv, min_iv=0)
_m = re.search(r"(?s)===IV reroll===.*?\{\|(.*?)\n\|\}", B_TRADE)
if _m:
    for lbl, k in (("Friends", "trade-0"), ("Good Friends", "trade-1"), ("Great Friends", "trade-2"), ("Ultra Friends", "trade-3"),
                   ("Best Friends", "trade-4"), ("Lucky Friends", "trade-lucky")):
        r_ = re.search(r"\|\s*" + lbl + r"\s*\n\|\s*(\d+)", _m.group(1))
        if r_: _put(k, "bulbapedia", d_btrade, min_iv=int(r_.group(1)))
if re.search(r"caught at an initial \[\[power up\]\] level of 8, or 13 with a \[\[Weather\]\] Boost", B_SHADOW):
    for k in ("rocket", "rocket-giovanni"): _put(k, "bulbapedia", d_bshadow, level_min=8.0, level_max=8.0)
    _put("rocket-weather-boosted", "bulbapedia", d_bshadow, level_min=13.0, level_max=13.0)
if "up to level 25" in B_SHADOW and "increased by 2" in B_SHADOW:
    _put("purified-bonus", "bulbapedia", d_bshadow, iv_bonus=2, level_min=25.0)
# Pokémon GO Wiki « Combat Power » (Relationship with obtain methods) and « Trading », « Weather », « Shadow Pokémon »
_m = re.search(r"(?s)==Relationship with obtain methods==.*?\{\|(.*?)\n\|\}", F_CP)
if _m:
    rows_ = [[c.strip() for c in re.findall(r"(?m)^\|(?!-)(.*)$", r)] for r in _m.group(1).split("\n|-")]
    for r in rows_:
        if len(r) < 3: continue
        meth, ivs, lvl = r[0], r[1], r[2]
        def first_int(x): m_ = re.match(r"\s*(\d+)", x); return int(m_.group(1)) if m_ else None
        parts_iv = ivs.split("<br>"); parts_lv = lvl.split("<br>")
        if meth == "Wild":
            _put("wild", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]), level_max=30.0 if "until 30" in parts_lv[0] else None)
            if len(parts_iv) > 1 and "weather" in parts_iv[1]: _put("wild-weather-boosted", "pogowiki", d_fcp, min_iv=first_int(parts_iv[1]),
                                                                    level_max=35.0 if "until 30" in parts_lv[0] and "+5" in lvl else None)
        elif "Pokémon Eggs" in meth:
            _put("egg", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]), level_max=20.0 if "until 20" in lvl else None)
        elif meth == "[[Raid Battle]]":
            _put("raid", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]), level_min=float(first_int(parts_lv[0])), level_max=float(first_int(parts_lv[0])))
            for p_ in parts_iv[1:]:
                if "shadow" in p_: _put("shadow-raid", "pogowiki", d_fcp, min_iv=first_int(p_))
                if "Super Mega" in p_: _put("super-mega-raid", "pogowiki", d_fcp, min_iv=first_int(p_))
            if len(parts_lv) > 1 and "weather" in parts_lv[1]:
                _put("raid-weather-boosted", "pogowiki", d_fcp, level_min=float(first_int(parts_lv[1])), level_max=float(first_int(parts_lv[1])))
        elif "Max Battle" in meth: _put("max-battle", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]))
        elif "Research" in meth: _put("research", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]), level_max=float(first_int(parts_lv[0])))
        elif "Grunts" in meth:
            _put("rocket", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]), level_min=float(first_int(parts_lv[0])), level_max=float(first_int(parts_lv[0])))
            if len(parts_iv) > 1: _put("rocket-weather-boosted", "pogowiki", d_fcp, min_iv=first_int(parts_iv[1]))
            if len(parts_lv) > 1: _put("rocket-weather-boosted", "pogowiki", d_fcp, level_min=float(first_int(parts_lv[1])), level_max=float(first_int(parts_lv[1])))
        elif "Giovanni" in meth:
            _put("rocket-giovanni", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]), level_min=float(first_int(parts_lv[0])), level_max=float(first_int(parts_lv[0])))
        elif "GO Battle League" in meth: _put("gbl-reward", "pogowiki", d_fcp, min_iv=first_int(parts_iv[0]))
_m = re.search(r"(?s)====Possible IV Ranges after trading====.*?\{\|(.*?)\n\|\}", F_TRADE)
if _m:
    for lbl, k in (("Good Friend", "trade-1"), ("Great Friend", "trade-2"), ("Ultra Friend", "trade-3"), ("Best Friend", "trade-4"), ("Lucky Friend", "trade-lucky")):
        r_ = re.search(re.escape(lbl) + r"[^\n]*\n\|[^|\n]*\|\s*(\d+) ~ 15", _m.group(1))
        if r_: _put(k, "pogowiki", d_ftrade, min_iv=int(r_.group(1)))
if re.search(r"at least level '''6''' and \[\[IV\]\] floor of '''4/4/4'''", F_WEATHER):
    _put("wild-weather-boosted", "pogowiki", d_fweather, level_min=6.0, min_iv=4)
if "Each [[Individual Values|Individual Value]] of the Pokémon will increase by 2" in F_SHADOW and "CP is boosted to level 25" in F_SHADOW:
    _put("purified-bonus", "pogowiki", d_fshadow, iv_bonus=2, level_min=25.0)
if "minimum [[IV]]s of 12/12/12" in F_LUCKY: _put("trade-lucky", "pogowiki", d_flucky, min_iv=12)
# Serebii
if re.search(r"guaranteed to have high IVs of at least (\d+) in each stat", S_LUCKY):
    _put("trade-lucky", "serebii", d_slucky, min_iv=int(re.search(r"at least (\d+) in each stat", S_LUCKY).group(1)))
if "at Level 20 in Normal Weather or 25 when weather boosted" in S_RAID:
    _put("raid", "serebii", d_sraid, level_min=20.0, level_max=20.0); _put("raid-weather-boosted", "serebii", d_sraid, level_min=25.0, level_max=25.0)
if "over Level 15 with IVs of 10 or higher in each stat" in S_RESEARCH: _put("research", "serebii", d_sresearch, min_iv=10)
if "gains multiple levels up to Level 25, gain slight gains in its IVs of +2 per stat" in S_SHADOW:
    _put("purified-bonus", "serebii", d_sshadow, iv_bonus=2, level_min=25.0)
# GAME_MASTER
_wb = GMT["WEATHER_BONUS_SETTINGS"]["weatherBonusSettings"]; _pl = GMT["PLAYER_LEVEL_SETTINGS"]["playerLevel"]
IV_GM = {"wild": {"level_max": float(_pl["maxEncounterPlayerLevel"])},
         "wild-weather-boosted": {"min_iv": _wb["guaranteedIndividualValues"], "level_min": 1.0 + _wb["cpBaseLevelBonus"],
                                  "level_max": float(_pl["maxEncounterPlayerLevel"] + _wb["cpBaseLevelBonus"])},
         "egg": {"level_max": float(_pl["maxEggPlayerLevel"])},
         "raid-weather-boosted": {"min_iv": _wb["raidEncounterGuaranteedIndividualValues"]},
         "research": {"level_max": float(_pl["maxQuestEncounterPlayerLevel"])}}
iv_rows = []
IV_COLS = ["min_iv", "iv_bonus", "level_min", "level_max"]
for src in sorted(set(ivw) | set(IV_GM)):
    rk = row_key(src, GM_DATE)
    wiki = [(s_, d_, o_) for (s_, d_), o_ in ivw[src].items()]
    gm = IV_GM.get(src, {})
    cols = [c for c in IV_COLS if c in gm or any(c in o_ for *_, o_ in wiki)]
    key_col = "iv_bonus" if src == "purified-bonus" else "min_iv"
    cols = [key_col] + [c for c in cols if c != key_col]
    vals, st = vote("go_iv_floor", rk, cols, gm=gm, wiki=wiki)
    if vals is None: continue
    row = {"source": src, "valid_from": GM_DATE, "valid_to": None, **{c: vals.get(c) for c in IV_COLS}}
    iv_rows.append([row[c] for c in ["source", "valid_from", "valid_to"] + IV_COLS]); P4B["iv_floor"][st] += 1
    obs = [(s_, d_, o_, all(canon(vals.get(c)) == canon(v) for c, v in o_.items() if c in vals)) for s_, d_, o_ in wiki]
    if gm: obs.append(("go-gm", d_gm, gm, True))
    p4_record("go_iv_floor", rk, iv_rows[-1], st, obs, rule=("majority" if any(not a_ for *_, a_ in obs) else None))
out["go_iv_floor"] = (["source", "valid_from", "valid_to"] + IV_COLS, iv_rows)

# ----------------------------------------------------------------------------- lucky Pokémon and other settings
extra_set = []
def add_setting(key, value, unit, status, obs, note=None):
    extra_set.append([key, GM_DATE, None, canon(value), unit])
    p4_record("go_setting", row_key(key, GM_DATE), extra_set[-1], status, obs, note=note,
              rule=("majority" if any(not a_ for *_, a_ in obs) and status != "game-data" else None))
_lk = GMT["LUCKY_POKEMON_SETTINGS"]["luckyPokemonSettings"]["powerUpStardustDiscountPercent"]
add_setting("lucky.powerup_stardust_discount", _lk, None, "game-data", [("go-gm", d_gm, {"powerUpStardustDiscountPercent": _lk}, True)])
lw = []
if "* 5% for Pokémon obtained less than 1 year ago" in B_TRADE: lw.append(("bulbapedia", d_btrade, 0.05))
if "there is about a 5% chance that Pokémon can become a Lucky Pokémon" in F_LUCKY: lw.append(("pogowiki", d_flucky, 0.05))
if len([w for w in lw if w[2] == 0.05]) >= 2:
    add_setting("lucky.trade_chance_base", 0.05, None, "majority", [(s_, d_, {"chance": v}, v == 0.05) for s_, d_, v in lw],
                note="Pokémon obtenu il y a moins d'un an")
# chance by age: the two wikis disagree beyond the first year → not published
ages_b = [int(x) for x in re.findall(r"\* (\d+)% for Pokémon obtained", B_TRADE)]
ages_f = [int(x) for x in re.findall(r"(?m)^\* (?:Less than 1 year old|\d\+? years? old): (\d+)%", F_LUCKY)]
if ages_b and ages_f and ages_b != ages_f:
    discreps.append(("go_setting", row_key("lucky.trade_chance_by_age", GM_DATE), "*", canon(None), "open",
                     canon([{"source": "bulbapedia", "document_id": d_btrade, "value": ages_b}, {"source": "pogowiki", "document_id": d_flucky, "value": ages_f}]),
                     "chances de chanceux selon l'âge du Pokémon : les wikis ne concordent pas au-delà de la première année"))
    P4B["open"]["go_setting"] += 1
_rt = GMT["REMOTE_TRADE_SETTINGS"]["remoteTradeSettings"]
add_setting("trade.remote", {k: _rt[k] for k in ("enabled", "requestedPokemonCount", "pokemonUntradableDays", "maxRemoteTradesPerDay", "timeLimitMinutes") if k in _rt},
            None, "game-data", [("go-gm", d_gm, _rt, True)])
out["go_setting"] = (out["go_setting"][0], out["go_setting"][1] + extra_set)

# ----------------------------------------------------------------------------- raid tiers
GM_RAID_LEVELS = set(re.findall(r"RAID_LEVEL_[A-Z0-9_]+", open(ROOT / _gmm["alexelgt"]["path"], encoding="utf-8").read()))
RT = {("1", "go-raid"): "RAID_LEVEL_1", ("3", "go-raid"): "RAID_LEVEL_3", ("5", "go-raid"): "RAID_LEVEL_5", ("mega", "go-raid"): "RAID_LEVEL_MEGA",
      ("mega-legendary", "go-raid"): "RAID_LEVEL_MEGA_5", ("ultra-beast", "go-raid"): "RAID_LEVEL_ULTRA_BEAST", ("elite", "go-raid"): "RAID_LEVEL_ELITE",
      ("primal", "go-raid"): "RAID_LEVEL_PRIMAL", ("super-mega", "go-raid"): "RAID_LEVEL_SUPER_MEGA", ("super-mega-legendary", "go-raid"): "RAID_LEVEL_SUPER_MEGA_5",
      ("community-day", "go-raid"): None, ("1", "go-shadow-raid"): "RAID_LEVEL_1_SHADOW", ("3", "go-shadow-raid"): "RAID_LEVEL_3_SHADOW",
      ("5", "go-shadow-raid"): "RAID_LEVEL_5_SHADOW"}
B_NAME = {"One-star Raid": ("1", "go-raid"), "Three-star Raid": ("3", "go-raid"), "Community Day": ("community-day", "go-raid"),
          "Mega Raid": ("mega", "go-raid"), "Legendary Raid": ("5", "go-raid"), "Ultra Wormhole": ("ultra-beast", "go-raid"),
          "Elite Raid": ("elite", "go-raid"), "Primal Raid": ("primal", "go-raid"), "Legendary Mega Raid": ("mega-legendary", "go-raid"),
          "Super Mega Raid": ("super-mega", "go-raid"), "Super Legendary Mega Raid": ("super-mega-legendary", "go-raid"),
          "1-star Shadow Raid": ("1", "go-shadow-raid"), "3-star Shadow Raid": ("3", "go-shadow-raid"), "Legendary Shadow Raid": ("5", "go-shadow-raid")}
rw = collections.defaultdict(list)     # (tier, kind) -> [(source, doc, {col: v})]
def _btable(text, doc_):
    for tbl in re.findall(r"(?s)\{\|.*?\n\|\}", text):
        if "Boss HP" not in tbl or "Time limit" not in tbl: continue
        last_time = None
        for r in tbl.split("\n|-")[1:]:
            cells = [_noref(c).strip() for c in re.findall(r"(?m)^\|(?!-)(.*)$", r)]
            cells = [re.sub(r"^(rowspan|style)=[^|]*\|\s*", "", c) for c in cells]
            name = next((c for c in cells if re.search(r"Raid|Wormhole", c) and "File:" not in c), None)
            if not name: continue
            name_ = re.sub(r"<br>.*|\[\[|\]\]", "", name).strip()
            key = B_NAME.get(name_) or next((v for k, v in B_NAME.items() if name_.startswith(k)), None)
            if "until" in name or not key: continue
            nums = [c for c in cells[cells.index(name) + 1:]]
            hp = _num(re.match(r"[\d,]+", nums[0]).group(0)) if nums and re.match(r"[\d,]+", nums[0]) else None
            mult = float(nums[1]) if len(nums) > 1 and re.match(r"^[\d.]+$", nums[1]) else None
            tl = int(nums[2]) if len(nums) > 2 and re.match(r"^\d+$", nums[2]) else last_time
            if len(nums) > 2 and re.match(r"^\d+$", nums[2]): last_time = int(nums[2])
            rw[key].append(("bulbapedia", doc_, {"boss_hp": hp, "boss_cpm": mult, "time_limit_s": tl}))
for txt_, doc_ in ((B_RAID, d_braid), (B_SRAID, d_bsraid), (B_MRAID, d_bmraid)):
    if doc_ is not None: _btable(txt_, doc_)
_m = re.search(r"(?s)TierScalar</code>''''' is:.*?\{\|(.*?)\n\|\}", F_RAID)
if _m and d_fraid is not None:
    F_ROWS = {"Tier 1": [("1", "go-raid")], "Tier 3": [("3", "go-raid")], "Tier 4 and Mega Raids": [("mega", "go-raid")],
              "Tier 5": [("5", "go-raid"), ("ultra-beast", "go-raid")], "Elite Raids": [("elite", "go-raid")],
              "Mega Legendary and Primal Raids": [("mega-legendary", "go-raid"), ("primal", "go-raid")],
              "Super Mega Raids": [("super-mega", "go-raid"), ("super-mega-legendary", "go-raid")]}
    SH = {"Tier 1": ("1", "go-shadow-raid"), "Tier 3": ("3", "go-shadow-raid"), "Tier 5": ("5", "go-shadow-raid")}
    t35 = re.search(r"3 minutes for Tier 1-4 raids and 5 minutes for Tier 5-6 and Mega raids", F_RAID)
    for r in _m.group(1).split("\n|-")[1:]:
        cells = [c.strip() for c in re.findall(r"(?m)^\|(?!-)(.*)$", r)]
        if len(cells) < 3: continue
        lbl = re.sub(r"align=\"center\"\s*\|\s*", "", cells[0]).strip()
        vals_ = [re.search(r"<code>([\d,]+)</code>", c) for c in cells[1:3]]
        for key in F_ROWS.get(lbl, []):
            if vals_[0]:
                tl = (180 if key[0] in ("1", "3") else 300) if t35 else None
                rw[key].append(("pogowiki", d_fraid, {"boss_hp": _num(vals_[0].group(1)), "time_limit_s": tl}))
        if lbl in SH and vals_[1]:
            rw[SH[lbl]].append(("pogowiki", d_fraid, {"boss_hp": _num(vals_[1].group(1)), "time_limit_s": (180 if SH[lbl][0] in ("1", "3") else 300) if t35 else None}))
rt_rows = []
for (tier, kind), gml in sorted(RT.items()):
    rk = row_key("go", tier, kind)
    wiki = rw.get((tier, kind), [])
    gm = {}
    vals, st = vote("raid_tier", rk, ["boss_hp", "time_limit_s", "boss_cpm"], gm=None, wiki=wiki)
    if vals is None: continue
    rules = {"gm_raid_level": gml} if gml and gml in GM_RAID_LEVELS else None
    row = ["go", tier, kind, None, vals.get("boss_hp"), vals.get("boss_cpm"), vals.get("time_limit_s"), canon(rules) if rules else None]
    rt_rows.append(row); P4B["raid_tier"][st] += 1
    obs = [(s_, d_, o_, all(canon(vals.get(c)) == canon(v) for c, v in o_.items() if c in vals)) for s_, d_, o_ in wiki]
    if rules: obs.append(("go-gm", d_gm, rules, True))
    p4_record("raid_tier", rk, row, st, obs, rule=("majority" if any(not a_ for *_, a_ in obs) else None))
out["raid_tier"] = (["game_id", "tier", "kind", "boss_level", "boss_hp", "boss_cpm", "time_limit_s", "rules"], rt_rows)

# ----------------------------------------------------------------------------- GO type chart (GAME_MASTER POKEMON_TYPE_*.typeEffective)
GO_TYPE_ORDER = ["NORMAL", "FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "STEEL", "FIRE", "WATER", "GRASS", "ELECTRIC",
                 "PSYCHIC", "ICE", "DRAGON", "DARK", "FAIRY"]
te_rows = []
for at in GO_TYPE_ORDER:
    te = GMT[f"POKEMON_TYPE_{at}"]["typeEffective"]
    for i_, f_ in enumerate(te["attackScalar"]):
        if f_ == 1.0: continue
        a_, d_ = GO_TYPE["POKEMON_TYPE_" + at], GO_TYPE["POKEMON_TYPE_" + GO_TYPE_ORDER[i_]]
        te_rows.append(["go", a_, d_, f_])
        p4_record("type_efficacy", row_key("go", a_, d_), te_rows[-1], "game-data",
                  [("go-gm", d_gm, {"template": f"POKEMON_TYPE_{at}", "index": i_, "attackScalar": f_}, True)])
out["type_chart"] = (["id", "note"], [["go", "Pokémon GO : multiplicateurs 1,6 / 0,625 / 0,390625 (GAME_MASTER)"]])
p4_record("type_chart", row_key("go"), ["go", out["type_chart"][1][0][1]], "game-data", [("go-gm", d_gm, {"templates": "POKEMON_TYPE_*"}, True)])
out["type_chart_game"] = (["game_id", "type_chart_id"], [["go", "go"]])
p4_record("type_chart_game", row_key("go"), ["go", "go"], "game-data", [("go-gm", d_gm, {"templates": "POKEMON_TYPE_*"}, True)])
out["type_efficacy"] = (["type_chart_id", "attacking_type", "defending_type", "factor"], te_rows)

_dd = discreps[_D4B:]
P4B["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in _dd)
P4B_ITEMS = [{"table": d_[0], "row": d_[1], "column": d_[2], "chosen": d_[3], "rule": d_[4], "dissent": json.loads(d_[5]), "note": d_[6]} for d_ in _dd]
P4["lot4b"] = {k: dict(v) for k, v in P4B.items()}
P4["lot4b_discrepancies"] = P4B_ITEMS
P4["counts"].update({t: len(out[t][1]) for t in ("go_learnset", "go_move", "go_move_stats", "go_friendship_level", "go_trade_cost", "go_iv_floor",
                                                    "go_setting", "raid_tier", "type_efficacy")})
json.dump(P4, open(ROOT / "reports/phase4-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase4b", json.dumps(P4["lot4b"], ensure_ascii=False, default=list))
if os.environ.get("P4B_DRY"):
    for t_ in ("go_friendship_level", "go_trade_cost", "go_iv_floor", "raid_tier"): print(t_, out[t_][1])
    print("extra_set", extra_set); sys.exit(0)
