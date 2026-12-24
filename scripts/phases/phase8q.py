# Lot 8q — move_game (522 capacités) et item / item_game (173 objets de combat, hors tickets) pour Pokémon Champions.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 8p.
# Sources (aucune extraction de jeu possible pour Champions) :
#   - Serebii (rang 2) : attackdex-champions (522 capacités disponibles), updatedattacks.shtml (30 capacités modifiées),
#     pokemonchampions/items.shtml (sections 0–2 : 64 tenus, 81 Méga-Gemmes, 28 Baies ; section 3 divers/tickets exclue).
#   - Bulbapedia (rang 2) : Pokémon_Champions (règle générale des PP et 10 exceptions, capacités modifiées),
#     fiches individuelles des 30 capacités modifiées + 11 capacités vérifiées, Shop_(Champions) (159 objets + prix VP).
#   - PKHeX (rang 1) & PokeAPI (rang 3) : identifiants, catégories et noms officiels en 10 langues pour les 89 objets ajoutés à item.
# Aucun changement de schéma (1.12.0).

P8Q = collections.Counter()
_LOT8Q = CACHE / "lot8q"

_SER_AVAIL8Q = json.load(open(_LOT8Q / "ser_avail_matched.json", encoding="utf-8"))
_SER_META8Q = json.load(open(_LOT8Q / "ser_move_types.json", encoding="utf-8"))
_SER_UPD8Q = json.load(open(_LOT8Q / "ser_updated.json", encoding="utf-8"))
_SER_ITEMS_SEC8Q = json.load(open(_LOT8Q / "ser_items_sections.json", encoding="utf-8"))
_ITEMS_PK_MATCH8Q = json.load(open(_LOT8Q / "items_pokeapi_match.json", encoding="utf-8"))
_BP_UPD_MOVES8Q = json.load(open(_LOT8Q / "bp_updated_moves.json", encoding="utf-8"))
_BP_SHOP_WIKI8Q = (_LOT8Q / "bp_Shop_(Champions).wiki").read_text(encoding="utf-8")

assert len(_SER_AVAIL8Q) == 522, f"lot 8q: expected 522 moves, got {len(_SER_AVAIL8Q)}"

# Documents de provenance
_D_SER_AVAIL_8Q = doc("serebii", "https://www.serebii.net/attackdex-champions/", "2026-12-24",
                      file_sha(_LOT8Q / "ser_avail_matched.json"))
_D_SER_UPD_8Q = doc("serebii", "https://www.serebii.net/pokemonchampions/updatedattacks.shtml", "2026-12-24",
                    file_sha(_LOT8Q / "ser_ad_updatedattacks.html"))
_D_SER_ITEMS_8Q = doc("serebii", "https://www.serebii.net/pokemonchampions/items.shtml", "2026-12-24",
                      file_sha(_LOT8Q / "ser_items.html"))
_D_BP_CHAMP_8Q = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Pok%C3%A9mon_Champions", "2026-12-24",
                     file_sha(_LOT8Q / "bp_champions_page.wiki"))
_D_BP_UPD_8Q = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Pok%C3%A9mon_Champions (fiches capacités vérifiées)",
                   "2026-12-24", file_sha(_LOT8Q / "bp_updated_moves.json"))
_D_BP_SHOP_8Q = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Shop_(Champions)", "2026-12-24",
                    file_sha(_LOT8Q / "bp_Shop_(Champions).wiki"))

# ----------------------------------------------------------------------------- 1. move_game (champions, 522 lignes)
_MG_ROWS8Q = list(out["move_game"][1])
_MG_EXIST8Q = {(r[0], r[1]) for r in _MG_ROWS8Q}
_RANK8Q = ["sv", "sw", "usum", "sm", "oras", "xy", "za", "la", "bdsp", "lgpe", "b2w2", "bw"]
_REF8Q = {}
for _r in _MG_ROWS8Q:
    _mid, _g = _r[0], _r[1]
    if _g not in _RANK8Q:
        continue
    if _mid not in _REF8Q or _RANK8Q.index(_g) < _RANK8Q.index(_REF8Q[_mid][1]):
        _REF8Q[_mid] = _r

# Capacités dont la fiche individuelle Bulbapedia a été vérifiée (30 modifiées + 10 exceptions PP + Clangorous Soul)
_BP_CONFIRMED_NAMES8Q = {re.sub(r" \(move\)$", "", k).lower() for k in _BP_UPD_MOVES8Q}
# Capacités à puissance variable : Bulbapedia (power=—) et série principale (NULL), Serebii affiche la borne max en tableau
_VAR_POWER_8Q = {462: 120, 912: 100}  # Crush Grip, Hard Press
# Chances d'effet secondaire modifiées en Champions (confirmées Serebii + Bulbapedia)
_EFF_CHANCE_8Q = {157: 20, 442: 20, 585: 10, 827: 30}  # Rock Slide, Iron Head, Moonblast, Dire Claw

for _slug, _info in sorted(_SER_AVAIL8Q.items(), key=lambda kv: kv[1]["ids"][0]):
    _mid = _info["ids"][0]
    assert (_mid, "champions") not in _MG_EXIST8Q, f"lot 8q: duplicate ({_mid}, champions)"
    _ref = _REF8Q[_mid]
    _rk = row_key(_mid, "champions")
    _meta = _SER_META8Q[_slug]
    _ptype = _meta["type"]
    _dclass = _meta["damage_class"]
    _cells = _info["cells"]
    _pp = int(_cells[3].strip())
    _pow_s = _cells[4].strip()
    _acc_s = _cells[5].strip()
    _ser_pow = None if _pow_s in ("", "--") else int(_pow_s)
    _acc = None if _acc_s in ("", "--", "101") else int(_acc_s)
    _prio = _ref[7] if _ref[7] is not None else 0
    _eff = _EFF_CHANCE_8Q.get(_mid)
    _bp_checked = _info["name"].lower() in _BP_CONFIRMED_NAMES8Q

    # type_pp : Serebii + règle PP officielle documentée sur Bulbapedia (Pokémon Champions) -> unanimous
    _bp_tpp_doc = _D_BP_UPD_8Q if _bp_checked else _D_BP_CHAMP_8Q
    _v_tpp, _st_tpp = resolve("move_game", _rk, "type_pp", [
        ("serebii", _D_SER_AVAIL_8Q, [_ptype, _pp]),
        ("bulbapedia", _bp_tpp_doc, [_ptype, _pp]),
    ])
    P8Q[f"mg_type_pp_{_st_tpp}"] += 1

    # power (triplet [damage_class, power, accuracy])
    if _mid in _VAR_POWER_8Q:
        _power = None
        _chosen_pw = [_dclass, None, _acc]
        _ser_pw = [_dclass, _ser_pow, _acc]
        citations.append(("move_game", _rk, "power", _D_BP_UPD_8Q, canon(_chosen_pw), 1))
        citations.append(("move_game", _rk, "power", _D_SER_UPD_8Q, canon(_ser_pw), 0))
        discreps.append((
            "move_game", _rk, "power", canon(_chosen_pw), "manual",
            canon([{"source": "serebii", "document_id": _D_SER_UPD_8Q, "value": _ser_pw}]),
            f"Puissance variable (1–{_VAR_POWER_8Q[_mid]}) : NULL comme sur Bulbapedia et la série principale ; le tableau Serebii affiche la borne max {_VAR_POWER_8Q[_mid]} mais sa propre description confirme une puissance variable."
        ))
        _fp = sha256_text("|".join(sorted([
            f"bulbapedia:{sha256_text(canon(_chosen_pw))}",
            f"serebii:{sha256_text(canon(_ser_pw))}",
        ])))
        verifs.append(("move_game", _rk, "power", "manual", sha256_text(canon(_chosen_pw)), _fp))
        P8Q["mg_power_manual_var"] += 1
        P8Q["mg_discrep"] += 1
    elif _bp_checked:
        _power = _ser_pow
        _v_pw, _st_pw = resolve("move_game", _rk, "power", [
            ("serebii", _D_SER_UPD_8Q, [_dclass, _power, _acc]),
            ("bulbapedia", _D_BP_UPD_8Q, [_dclass, _power, _acc]),
        ])
        P8Q[f"mg_power_{_st_pw}"] += 1
    else:
        _power = _ser_pow
        _v_pw, _st_pw = resolve("move_game", _rk, "power", [
            ("serebii", _D_SER_AVAIL_8Q, [_dclass, _power, _acc]),
        ])
        P8Q[f"mg_power_{_st_pw}"] += 1

    # effect_chance (pour les 4 capacités dont la chance d'effet secondaire a été modifiée en Champions)
    if _eff is not None:
        _v_ec, _st_ec = resolve("move_game", _rk, "effect_chance", [
            ("serebii", _D_SER_UPD_8Q, _eff),
            ("bulbapedia", _D_BP_UPD_8Q, _eff),
        ])
        P8Q[f"mg_effect_chance_{_st_ec}"] += 1

    # priority : héritée de la série principale (inchangée en Champions)
    _fp_pr = sha256_text(f"manual:{sha256_text(canon(_prio))}")
    verifs.append(("move_game", _rk, "priority", "manual", sha256_text(canon(_prio)), _fp_pr))
    P8Q["mg_priority_manual"] += 1

    # is_usable : 1 pour les 522 capacités disponibles
    _u_obs = [("serebii", _D_SER_AVAIL_8Q, 1)]
    if _bp_checked:
        _u_obs.append(("bulbapedia", _D_BP_UPD_8Q, 1))
    _v_u, _st_u = resolve("move_game", _rk, "is_usable", _u_obs)
    P8Q[f"mg_usable_{_st_u}"] += 1

    _MG_ROWS8Q.append([_mid, "champions", _ptype, _dclass, _power, _acc, _pp, _prio, _eff, None, None, 1, None, None])
    _MG_EXIST8Q.add((_mid, "champions"))
    P8Q["move_game_added"] += 1

_MG_ROWS8Q.sort(key=lambda r: (r[0], r[1]))
out["move_game"] = (out["move_game"][0], _MG_ROWS8Q)

# ----------------------------------------------------------------------------- 2. item (+89 objets manquants : 8 tenus + 81 Méga-Gemmes)
_existing_item_ids_8q = {r[0] for r in out["item"][1]}
_item_rows_8q = list(out["item"][1])
_d_pkitems_8q = pkdoc("items")
_d_pkinames_8q = pkdoc("item_names")

_nmi_en_idx_8q = {}
for _idx, _nm in enumerate(NMI["en"]["items"]):
    if _nm:
        _nmi_en_idx_8q.setdefault(nname(_nm), _idx)
_g9_en_idx_8q = {}
for _idx, _nm in enumerate(ITEMS_EN["gen9"]):
    if _nm:
        _g9_en_idx_8q.setdefault(nname(_nm), _idx)

_missing_ids_8q = []
for _sec in ("0", "1", "2"):
    for _name, _cands in _ITEMS_PK_MATCH8Q[_sec]:
        assert len(_cands) == 1, f"lot 8q: ambiguous item {_name}: {_cands}"
        _iid = int(_cands[0][0])
        if _iid not in _existing_item_ids_8q:
            _missing_ids_8q.append((_iid, _name))

for _iid, _ser_name in sorted(_missing_ids_8q):
    _r = pk_items[_iid]
    _slug = _r["identifier"]
    _en = pk_item_names[_iid].get("en", _ser_name)
    _nmi_i = _nmi_en_idx_8q.get(nname(_en)) or _nmi_en_idx_8q.get(nname(_ser_name))
    _g9_i = _g9_en_idx_8q.get(nname(_en)) or _g9_en_idx_8q.get(nname(_ser_name))
    assert _nmi_i is not None, f"lot 8q: item {_iid} ({_en}) not found in NMI"
    _item_rows_8q.append([_iid, _slug, pk_icat.get(_r["category_id"]), None])
    _existing_item_ids_8q.add(_iid)
    P8Q["items_added"] += 1

    _obs = [("pkhex", d_nmi, nname(NMI["en"]["items"][_nmi_i]))]
    if _en:
        _obs.append(("pokeapi", _d_pkitems_8q, nname(_en)))
    _obs.append(("serebii", _D_SER_ITEMS_8Q, nname(_ser_name)))
    resolve("item", row_key(_iid), "*", _obs)

    ext.append(["item", str(_iid), "slug", _slug])
    if _g9_i is not None:
        ext.append(["item", str(_iid), "game-index", str(_g9_i)])
    for _lang in LANGS:
        _o = []
        if _lang in NMI and _nmi_i < len(NMI[_lang]["items"]) and NMI[_lang]["items"][_nmi_i]:
            _o.append(("pkhex", d_nmi, NMI[_lang]["items"][_nmi_i]))
        if _lang in pk_item_names[_iid]:
            _o.append(("pokeapi", _d_pkinames_8q, pk_item_names[_iid][_lang]))
        add_tr("item", _iid, "name", _lang, _o)
        P8Q["item_names_added"] += 1

out["item"] = (out["item"][0], sorted(_item_rows_8q, key=lambda r: r[0]))

# ----------------------------------------------------------------------------- 3. item_game (champions, 173 objets de combat)
# Construire la table nom EN -> item_id pour les 311 objets
_en_to_iid_8q = {}
for _t in tr_rows:
    if _t[0] == "item" and _t[2] == "name" and _t[3] == "en" and _t[6]:
        _en_to_iid_8q[nname(_t[6])] = int(_t[1])
for _iid in _existing_item_ids_8q:
    _en_nm = pk_item_names.get(_iid, {}).get("en")
    if _en_nm:
        _en_to_iid_8q.setdefault(nname(_en_nm), _iid)
for _iid, _nm in _missing_ids_8q:
    _en_to_iid_8q[nname(_nm)] = _iid

# Extraire les prix VP de la boutique Bulbapedia (Frontier Shop)
_shop_idx_8q = _BP_SHOP_WIKI8Q.find("==Frontier Shop==")
_cloth_idx_8q = _BP_SHOP_WIKI8Q.find("===Clothing===", _shop_idx_8q)
_bp_items_txt_8q = _BP_SHOP_WIKI8Q[_shop_idx_8q:_cloth_idx_8q if _cloth_idx_8q > 0 else None]
_bp_shop_prices_8q = {}
for _m in re.finditer(r"\{\{shopitem\|([^|}]+)\|([^}]+)\}\}", _bp_items_txt_8q):
    _raw_nm = re.sub(r" \(item\)$", "", _m.group(1).strip())
    _pm = re.search(r"\b([\d,]+)\|VP\b", _m.group(2))
    _bp_shop_prices_8q[nname(_raw_nm)] = int(_pm.group(1).replace(",", "")) if _pm else None

_ig_rows_8q = list(out["item_game"][1]) if "item_game" in out else []
_ig_seen_8q = {(r[0], r[1]) for r in _ig_rows_8q}

for _s in range(3):  # sections 0 (64 tenus), 1 (81 Méga-Gemmes), 2 (28 Baies) ; section 3 (36 divers/tickets) exclue
    for _row in _SER_ITEMS_SEC8Q[_s][1][1:]:
        _name = _row[0][1].strip()
        _loc = _row[0][3].strip()
        _nk = nname(_name)
        _iid = _en_to_iid_8q.get(_nk)
        assert _iid is not None, f"lot 8q: item_id not found for {_name}"
        assert (_iid, "champions") not in _ig_seen_8q, f"lot 8q: duplicate item_game ({_iid}, champions)"
        _rk = row_key(_iid, "champions")

        _in_bp = _nk in _bp_shop_prices_8q
        _pres_obs = [("serebii", _D_SER_ITEMS_8Q, True)]
        if _in_bp:
            _pres_obs.append(("bulbapedia", _D_BP_SHOP_8Q, True))
        _v_pres, _st_pres = resolve("item_game", _rk, "*", _pres_obs)
        P8Q[f"ig_pres_{_st_pres}"] += 1

        _m_ser = re.search(r"Shop(\d+)\s*VP", _loc)
        _p_ser = int(_m_ser.group(1)) if _m_ser else None
        _p_bp = _bp_shop_prices_8q.get(_nk)
        _price_obs = []
        if _p_ser is not None:
            _price_obs.append(("serebii", _D_SER_ITEMS_8Q, _p_ser))
        if _p_bp is not None:
            _price_obs.append(("bulbapedia", _D_BP_SHOP_8Q, _p_bp))

        if _price_obs:
            _price, _st_pr = resolve("item_game", _rk, "price", _price_obs)
            P8Q[f"ig_price_{_st_pr}"] += 1
            _extra = json.dumps({"currency": "VP"}, separators=(",", ":"))
        else:
            _price = None
            _extra = None
            P8Q["ig_price_none"] += 1

        _ig_rows_8q.append([_iid, "champions", None, _price, _extra])
        _ig_seen_8q.add((_iid, "champions"))
        P8Q["item_game_added"] += 1

_ig_rows_8q.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig_rows_8q)

print("phase8q", json.dumps(dict(sorted(P8Q.items())), ensure_ascii=False))
