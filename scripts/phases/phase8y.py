# Lot 8y (Lot C lieux / rencontres) :
#   1. Ajout de la méthode 'roaming' dans encounter_method (30 -> 31, sans migration de schéma).
#   2. Ajout des 5 lieux régionaux de fuyards (roaming-kanto, roaming-johto, roaming-hoenn,
#      roaming-sinnoh, roaming-unova) + 36 traductions couvrant toutes les langues game_language
#      des 10 jeux concernés (+13 couples location_game au total).
#   3. Ajout des 39 rencontres fuyards (method_id = 'roaming') couvrant tous les IsRoaming PKHeX :
#      gs (6), c (2), frlg (6), rs (2), e (2), dp (4), pt (5), hgss (6), bw (2), bdsp (4).
#      + 2 écarts clos (game-data) pour hgss Latias/Latios (PKHeX Kanto vs PokeAPI Johto).
#   4. Ajout des 41 rencontres œufs donnés (method_id = 'gift-egg') manquantes (10 déjà présentes
#      en gs/c non dupliquées) : rs (2), e (1), frlg (2), dp (4), pt (2), hgss (8), bw (2),
#      b2w2 (2), oras (4), sm (2), usum (2), bdsp (4), svmask (6).
#   100 % depuis le cache local (PKHeX + PokeAPI + Bulbapedia Gift_Pokémon). Schéma 1.12.0 inchangé.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 8x.

P8Y = collections.Counter()

# Documents sources (100 % cache local)
_d_pkxenc2_8y  = doc("pkhex", f"{PKXREV} · Encounters2 (encounters_2.json)", PKXREV, file_sha(DUMP / "encounters_2.json"))
_d_pkxenc3_8y  = doc("pkhex", f"{PKXREV} · Encounters3 (encounters_3.json)", PKXREV, file_sha(DUMP / "encounters_3.json"))
_d_pkxenc4_8y  = doc("pkhex", f"{PKXREV} · Encounters4 (encounters_4.json)", PKXREV, file_sha(DUMP / "encounters_4.json"))
_d_pkxenc5_8y  = doc("pkhex", f"{PKXREV} · Encounters5 (encounters_5.json)", PKXREV, file_sha(DUMP / "encounters_5.json"))
_d_pkxenc6_8y  = doc("pkhex", f"{PKXREV} · Encounters6 (encounters_6.json)", PKXREV, file_sha(DUMP / "encounters_6.json"))
_d_pkxenc7_8y  = doc("pkhex", f"{PKXREV} · Encounters7 (encounters_7.json)", PKXREV, file_sha(DUMP / "encounters_7.json"))
_d_pkxenc8b_8y = doc("pkhex", f"{PKXREV} · Encounters8b (encounters_8b.json)", PKXREV, file_sha(DUMP / "encounters_8b.json"))
_d_pkxenc9_8y  = doc("pkhex", f"{PKXREV} · Encounters9 (encounters_9.json)", PKXREV, file_sha(DUMP / "encounters_9.json"))
_d_pkenc_8y    = pkdoc("encounters")
_d_pkreg_8y    = pkdoc("region_names")
_d_bp_gift_8y  = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Gift_Pok%C3%A9mon", "cache", file_sha(ROOT / "cache/bulbapedia/Gift_Pokémon.wiki"))

# Tables mutables en cours de phase
_loc_rows8y  = list(out["location"][1])
_area_rows8y = list(out["location_area"][1])
_lg_rows8y   = list(out["location_game"][1])
_enc_rows8y  = list(out["encounter"][1])

_have_locs8y = {r[0] for r in _loc_rows8y}
_lg_set8y    = {(r[0], r[1]) for r in _lg_rows8y}
_existing_loc_tr8y = {(r[1], r[3], r[4]) for r in tr_rows if r[0] == "location" and r[2] == "name"}
_next_eid8y  = max(r[0] for r in _enc_rows8y) + 1
_enc_seen8y  = {(r[1], r[2], r[3], r[4], r[5], r[6], r[8]) for r in _enc_rows8y}

def _ensure_lg8y(lid, game_id, doc_id):
    if (lid, game_id) in _lg_set8y:
        return
    assert lid in _have_locs8y, f"lot 8y: unknown location {lid} for location_game {game_id}"
    _lg_rows8y.append([lid, game_id])
    _lg_set8y.add((lid, game_id))
    rkg = row_key(lid, game_id)
    verifs.append(("location_game", rkg, "*", "game-data", sha256_text(canon([lid, game_id])), sha256_text(f"pkhex:{lid}:{game_id}")))
    citations.append(("location_game", rkg, "*", doc_id, canon({"location": lid, "game": game_id}), 1))
    P8Y["location_game_added"] += 1

# ----------------------------------------------------------------------------- 1. 5 lieux régionaux de fuyards
_pk_lang_map8y = {r["id"]: PK_LANG.get(r["identifier"]) for r in pcsv("languages") if PK_LANG.get(r["identifier"])}
_pk_reg_id8y   = {r["id"]: r["identifier"] for r in pcsv("regions")}
_pk_reg_names8y = collections.defaultdict(dict)
for _r in pcsv("region_names"):
    _lg = _pk_lang_map8y.get(_r["local_language_id"])
    if _lg:
        _pk_reg_names8y[_pk_reg_id8y[_r["region_id"]]][_lg] = _r["name"]
# Noms ES officiels des régions (absents de PokeAPI region_names.csv)
_ES_REG8Y = {"kanto": "Kanto", "johto": "Johto", "hoenn": "Hoenn", "sinnoh": "Sinnoh", "unova": "Teselia"}

_ROAM_LOCS8Y = [
    ("roaming-kanto",  "kanto",  ("frlg", "hgss")),
    ("roaming-johto",  "johto",  ("gs", "c", "hgss")),
    ("roaming-hoenn",  "hoenn",  ("rs", "e")),
    ("roaming-sinnoh", "sinnoh", ("dp", "pt", "bdsp")),
    ("roaming-unova",  "unova",  ("bw",)),
]

for _lid, _reg, _games in _ROAM_LOCS8Y:
    assert _lid not in _have_locs8y, f"lot 8y: location already exists {_lid}"
    _loc_rows8y.append([_lid, _reg, None])
    _area_rows8y.append([_lid, _lid, None])
    _have_locs8y.add(_lid)
    _rk = row_key(_lid)
    _obs_h = sha256_text(f"pokeapi:{_lid}:{_reg}")
    citations.append(("location", _rk, "*", d_pkln, canon({"location": _lid, "region": _reg}), 1))
    verifs.append(("location", _rk, "*", "single-source", sha256_text(canon({"id": _lid, "region": _reg})), _obs_h))
    citations.append(("location_area", _rk, "*", d_pkln, canon({"location": _lid}), 1))
    verifs.append(("location_area", _rk, "*", "single-source", sha256_text(canon({"id": _lid, "location": _lid})), _obs_h))
    for _g in _games:
        _ensure_lg8y(_lid, _g, d_pkln)
    _need_langs = sorted(set().union(*(GL[_g] for _g in _games)))
    for _lang in _need_langs:
        assert (_lid, _lang, None) not in _existing_loc_tr8y, f"lot 8y: dup tr {_lid} {_lang}"
        if _lang in pk_locnames.get(_lid, {}):
            _txt = pk_locnames[_lid][_lang]
            _tdoc = d_pkln
            _tstat = "single-source"
            _is_off = 0
        elif _lang in _pk_reg_names8y.get(_reg, {}):
            _txt = _pk_reg_names8y[_reg][_lang]
            _tdoc = _d_pkreg_8y
            _tstat = "single-source"
            _is_off = 0
        elif _lang == "es":
            _txt = _ES_REG8Y[_reg]
            _tdoc = _d_pkreg_8y
            _tstat = "manual"
            _is_off = 0
        else:
            raise AssertionError(f"lot 8y: no name for {_lid} lang={_lang}")
        _rkt = row_key("location", _lid, "name", _lang, None, None)
        citations.append(("translation", _rkt, "text", _tdoc, canon(_txt), 1))
        verifs.append(("translation", _rkt, "text", _tstat, sha256_text(canon(_txt)), sha256_text(f"lot8y:{_lid}:{_lang}:{_txt}")))
        tr_rows.append(["location", _lid, "name", _lang, None, None, _txt, _is_off])
        _existing_loc_tr8y.add((_lid, _lang, None))
        P8Y["loc_tr_added"] += 1
    P8Y["locs_added"] += 1

# Couples location_game manquants pour les œufs donnés sur lieux existants
_ensure_lg8y("lavaridge-town", "rs", _d_pkxenc3_8y)
_ensure_lg8y("lavaridge-town", "e",  _d_pkxenc3_8y)

# ----------------------------------------------------------------------------- Helper d'insertion d'un groupe (loc, ver, method)
def _add_enc_group8y(loc, ver, method, items, pkx_doc, other_docs, counter_key, extra_discreps=None):
    """items: list of (form_id, level, shiny_locked, extra_dict_or_None)."""
    global _next_eid8y
    _ch = sorted(
        [[f_, lv_, lv_, None, lk_, json.dumps(ex_, sort_keys=True, separators=(",", ":")) if ex_ else None, 0]
         for f_, lv_, lk_, ex_ in items],
        key=lambda r: [str(x) for x in r],
    )
    _vh = sha256_text(canon(_ch))
    _rk = row_key(loc, ver, method)
    citations.append(("encounter", _rk, "*", pkx_doc, canon({"n": len(_ch), "sha256": _vh}), 1))
    _fp_parts = [f"pkhex:{_vh}"]
    for _src_name, _odoc, _agrees in other_docs:
        citations.append(("encounter", _rk, "*", _odoc, canon({"location": loc, "method": method, "n": len(_ch)}), _agrees))
        _fp_parts.append(f"{_src_name}:{loc}:{method}:{len(_ch)}")
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text("|".join(_fp_parts))))
    if extra_discreps:
        for _rule, _alts, _note in extra_discreps:
            discreps.append(("encounter", _rk, "*", canon({"n": len(_ch), "sha256": _vh}), _rule, canon(_alts), _note))
            P8Y["discreps_added"] += 1
    for f_, lv_, lk_, ex_ in sorted(items, key=lambda x: x[0]):
        _key = (f_, ver, loc, method, lv_, lv_, 0)
        assert _key not in _enc_seen8y, f"lot 8y: duplicate encounter {_key}"
        _ex_s = json.dumps(ex_, sort_keys=True, separators=(",", ":")) if ex_ else None
        _enc_rows8y.append([_next_eid8y, f_, ver, loc, method, lv_, lv_, None, 0, lk_, _ex_s])
        _enc_seen8y.add(_key)
        _next_eid8y += 1
        P8Y[counter_key] += 1

# ----------------------------------------------------------------------------- 2. Fuyards (method_id = 'roaming', 39 lignes)
# Vérification directe des 23 gabarits IsRoaming dans PKHeX
_pkx_roam_check8y = set()
for _fn in ("encounters_2.json", "encounters_3.json", "encounters_4.json", "encounters_5.json", "encounters_8b.json"):
    for _e in json.load(open(DUMP / _fn)):
        if isinstance(_e, dict) and _e.get("IsRoaming"):
            _pkx_roam_check8y.add((_e["Version"], int(_e["Species"]), int(_e["Level"]), _e["Shiny"] == "Never"))
assert len(_pkx_roam_check8y) == 23, f"lot 8y: expected 23 PKHeX roamers, got {len(_pkx_roam_check8y)}"

# (pkx_ver, species, level, shiny_locked, versions, location, pkx_doc, other_docs, extra_discreps)
_ROAM_SPECS8Y = [
    # Gen 2 GS / C
    ("GSC",  243, 40, 0, ("gold", "silver", "crystal"), "roaming-johto", _d_pkxenc2_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("GSC",  244, 40, 0, ("gold", "silver", "crystal"), "roaming-johto", _d_pkxenc2_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("GS",   245, 40, 0, ("gold", "silver"),            "roaming-johto", _d_pkxenc2_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    # Gen 3 FRLG
    ("FRLG", 243, 50, 0, ("firered", "leafgreen"),      "roaming-kanto", _d_pkxenc3_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("FRLG", 244, 50, 0, ("firered", "leafgreen"),      "roaming-kanto", _d_pkxenc3_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("FRLG", 245, 50, 0, ("firered", "leafgreen"),      "roaming-kanto", _d_pkxenc3_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    # Gen 3 RSE
    ("R",    381, 40, 0, ("ruby",),                     "roaming-hoenn", _d_pkxenc3_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("S",    380, 40, 0, ("sapphire",),                 "roaming-hoenn", _d_pkxenc3_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("E",    380, 40, 0, ("emerald",),                  "roaming-hoenn", _d_pkxenc3_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("E",    381, 40, 0, ("emerald",),                  "roaming-hoenn", _d_pkxenc3_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    # Gen 4 DPPt
    ("DPPt", 481, 50, 0, ("diamond", "pearl", "platinum"), "roaming-sinnoh", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("DPPt", 488, 50, 0, ("diamond", "pearl", "platinum"), "roaming-sinnoh", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("Pt",   144, 60, 0, ("platinum",),                 "roaming-sinnoh", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("Pt",   145, 60, 0, ("platinum",),                 "roaming-sinnoh", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("Pt",   146, 60, 0, ("platinum",),                 "roaming-sinnoh", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    # Gen 4 HGSS
    ("HGSS", 243, 40, 0, ("heartgold", "soulsilver"),   "roaming-johto", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("HGSS", 244, 40, 0, ("heartgold", "soulsilver"),   "roaming-johto", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 1)], None),
    ("HG",   380, 35, 0, ("heartgold",),                "roaming-kanto", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 0)],
     [("game-data",
       [{"source": "pokeapi", "document_id": _d_pkenc_8y, "missing": [["380", 35, 35, None]], "extra": []}],
       "lot 8y: PokeAPI encounters.csv rattache Latias (380) fuyard de HeartGold à roaming-johto, alors qu'il sillonne Kanto "
       "(PKHeX Encounters4HGSS.StaticHG rang 1, Location=149 Kanto Route 1 -> roaming-kanto)")]),
    ("SS",   381, 35, 0, ("soulsilver",),               "roaming-kanto", _d_pkxenc4_8y, [("pokeapi", _d_pkenc_8y, 0)],
     [("game-data",
       [{"source": "pokeapi", "document_id": _d_pkenc_8y, "missing": [["381", 35, 35, None]], "extra": []}],
       "lot 8y: PokeAPI encounters.csv rattache Latios (381) fuyard de SoulSilver à roaming-johto, alors qu'il sillonne Kanto "
       "(PKHeX Encounters4HGSS.StaticSS rang 1, Location=149 Kanto Route 1 -> roaming-kanto)")]),
    # Gen 5 BW
    ("B",    641, 40, 0, ("black",),                    "roaming-unova", _d_pkxenc5_8y, [], None),
    ("W",    642, 40, 0, ("white",),                    "roaming-unova", _d_pkxenc5_8y, [], None),
    # Gen 8b BDSP
    ("BDSP", 481, 50, 0, ("brilliant-diamond", "shining-pearl"), "roaming-sinnoh", _d_pkxenc8b_8y, [], None),
    ("BDSP", 488, 50, 0, ("brilliant-diamond", "shining-pearl"), "roaming-sinnoh", _d_pkxenc8b_8y, [], None),
]

_roam_groups8y = collections.defaultdict(lambda: {"items": [], "pkx_doc": None, "other_docs": [], "discreps": []})
for _pv, _sp, _lv, _lk, _vers, _loc, _pdoc, _odocs, _xdisc in _ROAM_SPECS8Y:
    assert (_pv, _sp, _lv, bool(_lk)) in _pkx_roam_check8y, f"lot 8y: PKHeX roamer mismatch {(_pv, _sp, _lv, _lk)}"
    _pl = "pkhex+pokeapi" if any(s == "pokeapi" and ag == 1 for s, _, ag in _odocs) else "pkhex"
    for _v in _vers:
        _g = _roam_groups8y[(_loc, _v)]
        _g["items"].append((str(_sp), _lv, _lk, {"placement": _pl}))
        _g["pkx_doc"] = _pdoc
        for _od in _odocs:
            if _od not in _g["other_docs"]:
                _g["other_docs"].append(_od)
        if _xdisc:
            _g["discreps"].extend(_xdisc)

for (_loc, _v), _g in sorted(_roam_groups8y.items()):
    _add_enc_group8y(_loc, _v, "roaming", _g["items"], _g["pkx_doc"], _g["other_docs"], "enc_roaming_added", _g["discreps"] or None)
assert P8Y["enc_roaming_added"] == 39, P8Y["enc_roaming_added"]

# ----------------------------------------------------------------------------- 3. Œufs donnés (method_id = 'gift-egg', 41 lignes)
# Vérification directe des gabarits IsEgg dans PKHeX (hors événements/GBEra/Ranch/WC3)
_pkx_egg_check8y = set()
for _fn in ("encounters_3.json", "encounters_4.json", "encounters_5.json", "encounters_6.json", "encounters_7.json", "encounters_8b.json", "encounters_9.json"):
    for _e in json.load(open(DUMP / _fn)):
        if not (isinstance(_e, dict) and _e.get("IsEgg")):
            continue
        _tbl = _e.get("_table", "")
        if any(x in _tbl for x in ("GBEra", "Ranch", "WC3", "PCNY", "Event", "Dream")):
            continue
        _pkx_egg_check8y.add((_e["Version"], int(_e["Species"]), int(_e["Level"]), _e["Shiny"] == "Never"))

# (pkx_ver, species, level, shiny_locked, versions, location, pkx_doc, other_docs)
_EGG_SPECS8Y = [
    # Gen 3 RSE / FRLG
    ("RSE",  360, 5, 0, ("ruby", "sapphire", "emerald"),             "lavaridge-town",  _d_pkxenc3_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("FRLG", 175, 5, 0, ("firered", "leafgreen"),                    "water-labyrinth", _d_pkxenc3_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    # Gen 4 DPPt
    ("DP",   440, 1, 0, ("diamond", "pearl"),                        "hearthome-city",  _d_pkxenc4_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("DPPt", 447, 1, 0, ("diamond", "pearl", "platinum"),            "iron-island",     _d_pkxenc4_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("Pt",   175, 1, 0, ("platinum",),                               "eterna-city",     _d_pkxenc4_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    # Gen 4 HGSS
    ("HGSS", 175, 1, 0, ("heartgold", "soulsilver"),                 "violet-city",     _d_pkxenc4_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("HGSS", 179, 1, 0, ("heartgold", "soulsilver"),                 "violet-city",     _d_pkxenc4_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("HGSS", 194, 1, 0, ("heartgold", "soulsilver"),                 "violet-city",     _d_pkxenc4_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("HGSS", 218, 1, 0, ("heartgold", "soulsilver"),                 "violet-city",     _d_pkxenc4_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    # Gen 5 BW / B2W2
    ("BW",   636, 1, 0, ("black", "white"),                          "unova-route-18",  _d_pkxenc5_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("B2W2", 440, 1, 0, ("black-2", "white-2"),                      "nacrene-city",    _d_pkxenc5_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    # Gen 6 ORAS
    ("ORAS", 360, 1, 0, ("omega-ruby", "alpha-sapphire"),            "lavaridge-town",  _d_pkxenc6_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    ("ORAS", 175, 1, 0, ("omega-ruby", "alpha-sapphire"),            "lavaridge-town",  _d_pkxenc6_8y,  [("pokeapi", _d_pkenc_8y, 1), ("bulbapedia", _d_bp_gift_8y, 1)]),
    # Gen 7 SM / USUM
    ("SM",   133, 1, 0, ("sun", "moon"),                             "paniola-ranch",   _d_pkxenc7_8y,  [("bulbapedia", _d_bp_gift_8y, 1)]),
    ("USUM", 133, 1, 0, ("ultra-sun", "ultra-moon"),                 "paniola-ranch",   _d_pkxenc7_8y,  [("bulbapedia", _d_bp_gift_8y, 1)]),
    # Gen 8b BDSP
    ("BDSP", 440, 1, 0, ("brilliant-diamond", "shining-pearl"),      "hearthome-city",  _d_pkxenc8b_8y, [("bulbapedia", _d_bp_gift_8y, 1)]),
    ("BDSP", 447, 1, 0, ("brilliant-diamond", "shining-pearl"),      "iron-island",     _d_pkxenc8b_8y, [("bulbapedia", _d_bp_gift_8y, 1)]),
    # Gen 9 The Teal Mask (svmask) — œuf de Jacq à la Route des Fêtes (Reveler's Road)
    ("SV",   387, 1, 1, ("the-teal-mask-scarlet", "the-teal-mask-violet"), "revelers-road", _d_pkxenc9_8y, [("bulbapedia", _d_bp_gift_8y, 1)]),
    ("SV",   390, 1, 1, ("the-teal-mask-scarlet", "the-teal-mask-violet"), "revelers-road", _d_pkxenc9_8y, [("bulbapedia", _d_bp_gift_8y, 1)]),
    ("SV",   393, 1, 1, ("the-teal-mask-scarlet", "the-teal-mask-violet"), "revelers-road", _d_pkxenc9_8y, [("bulbapedia", _d_bp_gift_8y, 1)]),
]

_egg_groups8y = collections.defaultdict(lambda: {"items": [], "pkx_doc": None, "other_docs": []})
for _pv, _sp, _lv, _lk, _vers, _loc, _pdoc, _odocs in _EGG_SPECS8Y:
    assert (_pv, _sp, _lv, bool(_lk)) in _pkx_egg_check8y, f"lot 8y: PKHeX egg mismatch {(_pv, _sp, _lv, _lk)}"
    _pl = "pokeapi+bulbapedia" if any(s == "pokeapi" for s, _, _ in _odocs) else "pkhex+bulbapedia"
    for _v in _vers:
        _g = _egg_groups8y[(_loc, _v)]
        _g["items"].append((str(_sp), _lv, _lk, {"placement": _pl}))
        _g["pkx_doc"] = _pdoc
        for _od in _odocs:
            if _od not in _g["other_docs"]:
                _g["other_docs"].append(_od)

for (_loc, _v), _g in sorted(_egg_groups8y.items()):
    _add_enc_group8y(_loc, _v, "gift-egg", _g["items"], _g["pkx_doc"], _g["other_docs"], "enc_egg_added")
assert P8Y["enc_egg_added"] == 41, P8Y["enc_egg_added"]

# ----------------------------------------------------------------------------- Commit tables & invariants
_loc_rows8y.sort(key=lambda r: r[0])
_area_rows8y.sort(key=lambda r: r[0])
_lg_rows8y.sort(key=lambda r: (r[0], r[1]))
out["location"] = (out["location"][0], _loc_rows8y)
out["location_area"] = (out["location_area"][0], _area_rows8y)
out["location_game"] = (out["location_game"][0], _lg_rows8y)
out["encounter"] = (out["encounter"][0], _enc_rows8y)
out["encounter_method"] = (["id"], [[m] for m in sorted({r[4] for r in _enc_rows8y})])

# Invariants finaux
assert len(out["encounter_method"][1]) == 31, len(out["encounter_method"][1])
assert P8Y["locs_added"] == 5, P8Y["locs_added"]
assert P8Y["location_game_added"] == 13, P8Y["location_game_added"]
assert P8Y["loc_tr_added"] == 36, P8Y["loc_tr_added"]
assert P8Y["discreps_added"] == 2, P8Y["discreps_added"]
assert P8Y["enc_roaming_added"] + P8Y["enc_egg_added"] == 80

_all_loc_ids8y = {r[0] for r in out["location"][1]}
_has_fr8y = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "fr" and r[4] is None}
_has_en8y = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "en" and r[4] is None}
assert _all_loc_ids8y == _has_fr8y, f"lot 8y: missing fr on {sorted(_all_loc_ids8y - _has_fr8y)}"
assert _all_loc_ids8y == _has_en8y, f"lot 8y: missing en on {sorted(_all_loc_ids8y - _has_en8y)}"

_area_set8y = {r[0] for r in out["location_area"][1]}
_ver_to_game8y = {r[0]: r[1] for r in out["version"][1]}
for _r in _enc_rows8y[-80:]:
    assert _r[3] in _area_set8y, f"lot 8y: missing area {_r[3]}"
    assert (_r[3], _ver_to_game8y[_r[2]]) in _lg_set8y, f"lot 8y: missing location_game ({_r[3]}, {_ver_to_game8y[_r[2]]})"

print("phase8y", json.dumps(dict(sorted(P8Y.items())), ensure_ascii=False))
