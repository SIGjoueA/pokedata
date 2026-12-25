# Lot 8x (Lot B lieux / rencontres) :
#   Échanges PNJ (method_id = 'npc-trade') dans encounter pour lgpe, sm, b2w2, za/zadlc et svdisk :
#   1. lgpe (lets-go-pikachu / lets-go-eevee) : 16 lignes (10 formes d'Alola, dont 6 communes + 2 exclusives par version).
#   2. sm (sun / moon) : 2 lignes (75-alola à tapu-village, niv. 32 ; PokeAPI listait 75 au lieu de 75-alola).
#   3. b2w2 (black-2 / white-2) : 34 lignes (17 formes distinctes Yancy / Curtis à nimbasa-city, niv. 50).
#   4. za (legends-za) : 4 lignes (214, 447, 79-galar, 26-alola) + zadlc (mega-dimension) : 1 ligne (233 à bleu-sector-6).
#   5. svdisk (the-indigo-disk-scarlet / the-indigo-disk-violet) : 60 lignes (30 échanges Club de la Ligue à blueberry-academy).
#   + 5 nouveaux lieux en langues officielles PKHeX (lavender-town, indigo-plateau, nimbasa-city, passage-du-palais,
#     blueberry-academy) et 9 couples location_game (5 nouveaux + 4 existants). Schéma 1.12.0 inchangé.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 8w.

P8X = collections.Counter()

# Documents sources (PKHeX rang 1, PokeAPI, Bulbapedia, Serebii, Poképédia)
_d_pkxenc5_8x = doc("pkhex", f"{PKXREV} · Encounters5 (encounters_5.json)", PKXREV, file_sha(DUMP / "encounters_5.json"))
_d_pkxenc7_8x = doc("pkhex", f"{PKXREV} · Encounters7 (encounters_7.json)", PKXREV, file_sha(DUMP / "encounters_7.json"))
_d_pkxenc7b_8x = doc("pkhex", f"{PKXREV} · Encounters7b (encounters_7b.json)", PKXREV, file_sha(DUMP / "encounters_7b.json"))
_d_pkxenc9_8x = doc("pkhex", f"{PKXREV} · Encounters9 (encounters_9.json)", PKXREV, file_sha(DUMP / "encounters_9.json"))
_d_pkxenc9a_8x = doc("pkhex", f"{PKXREV} · Encounters9a (encounters_9a.json)", PKXREV, file_sha(DUMP / "encounters_9a.json"))
_d_pkenc_8x = pkdoc("encounters")
_d_bp_trade_8x = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/In-game_trade", "cache", file_sha(ROOT / "cache/bulbapedia/In-game_trade.wiki"))
_d_ser_b2w2_8x = doc("serebii", "https://www.serebii.net/black2white2/ingametrade.shtml", "2026-12-25", file_sha(ROOT / "cache/lot8x/ser_b2w2_ingametrade.html"))
_d_ser_za_8x = doc("serebii", "https://www.serebii.net/legendsz-a/ingametrades.shtml", "2026-12-25", file_sha(ROOT / "cache/lot8x/ser_za_ingametrades.html"))
_d_ser_sv_8x = doc("serebii", "https://www.serebii.net/scarletviolet/leagueclubtrades.shtml", "2026-12-25", file_sha(ROOT / "cache/lot8x/ser_sv_leagueclubtrades.html"))
_d_pp_ech_8x = doc("pokepedia", "https://www.pokepedia.fr/%C3%89change_interne", "2026-12-25", file_sha(ROOT / "cache/lot8x/pp_Echange_interne.json"))
_d_pp_brenda_8x = doc("pokepedia", "https://www.pokepedia.fr/Brenda", "2026-12-25", file_sha(ROOT / "cache/lot8x/pp_Brenda.json"))
_d_pp_club_8x = doc("pokepedia", "https://www.pokepedia.fr/Club_de_la_Ligue", "2026-12-25", file_sha(ROOT / "cache/lot8x/pp_Club_de_la_Ligue.json"))

# Tables mutables en cours de phase
_loc_rows8x = list(out["location"][1])
_area_rows8x = list(out["location_area"][1])
_lg_rows8x = list(out["location_game"][1])
_enc_rows8x = list(out["encounter"][1])

_have_locs8x = {r[0] for r in _loc_rows8x}
_lg_set8x = {(r[0], r[1]) for r in _lg_rows8x}
_existing_loc_tr8x = {(r[1], r[3], r[4]) for r in tr_rows if r[0] == "location" and r[2] == "name"}
_next_eid8x = max(r[0] for r in _enc_rows8x) + 1
_enc_seen8x = {(r[1], r[2], r[3], r[4], r[5], r[6], r[8]) for r in _enc_rows8x}

def _ensure_lg8x(lid, game_id, doc_id):
    if (lid, game_id) in _lg_set8x:
        return
    assert lid in _have_locs8x, f"lot 8x: unknown location {lid} for location_game {game_id}"
    _lg_rows8x.append([lid, game_id])
    _lg_set8x.add((lid, game_id))
    rkg = row_key(lid, game_id)
    verifs.append(("location_game", rkg, "*", "game-data", sha256_text(canon([lid, game_id])), sha256_text(f"pkhex:{lid}:{game_id}")))
    citations.append(("location_game", rkg, "*", doc_id, canon({"location": lid, "game": game_id}), 1))
    P8X["location_game_added"] += 1

# ----------------------------------------------------------------------------- 1. Nouveaux lieux (5) + location_game existants (4)
# (location_id, region_id, game_id, pkhex_loc_table, pkhex_loc_idx)
_NEW_LOCS8X = [
    ("lavender-town",     "kanto",     "lgpe",   "gg",  32),
    ("indigo-plateau",    "kanto",     "lgpe",   "gg",  37),
    ("nimbasa-city",      "unova",     "b2w2",   "bw2", 9),
    ("passage-du-palais", "kalos",     "za",     "za",  217),
    ("blueberry-academy", "blueberry", "svdisk", "sv",  172),
]

for _lid, _reg, _g, _tbl, _idx in _NEW_LOCS8X:
    assert _lid not in _have_locs8x, f"lot 8x: location already exists {_lid}"
    _en_name = PKX_LOCN[_tbl]["en"][str(_idx)].strip()
    assert _en_name, f"lot 8x: empty en name for {_lid}"
    _loc_rows8x.append([_lid, _reg, None])
    _area_rows8x.append([_lid, _lid, None])
    _have_locs8x.add(_lid)
    _rk = row_key(_lid)
    _obs_h = sha256_text(f"pkhex:{_tbl}:{_idx}")
    citations.append(("location", _rk, "*", d_pkxloc, canon({"met": [[_g, _idx, _en_name, _tbl]]}), 1))
    verifs.append(("location", _rk, "*", "game-data", sha256_text(canon({"id": _lid, "region": _reg})), _obs_h))
    citations.append(("location_area", _rk, "*", d_pkxloc, canon({"location": _lid}), 1))
    verifs.append(("location_area", _rk, "*", "game-data", sha256_text(canon({"id": _lid, "location": _lid})), _obs_h))
    _ensure_lg8x(_lid, _g, d_pkxloc)
    for _lang in sorted(GL[_g]):
        _raw = PKX_LOCN[_tbl].get(_lang, {}).get(str(_idx), "").strip()
        assert _raw, f"lot 8x: missing {_lang} for {_lid} in {_tbl}[{_idx}]"
        for _gg in (_g, None):
            assert (_lid, _lang, _gg) not in _existing_loc_tr8x, f"lot 8x: dup tr {_lid} {_lang} {_gg}"
            _rkt = row_key("location", _lid, "name", _lang, _gg, None)
            _obs = [("pkhex", d_pkxloc, _raw)]
            if _lang in pk_locnames.get(_lid, {}):
                _obs.append(("pokeapi", d_pkln, pk_locnames[_lid][_lang]))
            _v, _st = resolve("translation", _rkt, "text", _obs, lambda x: canon(p3_norm(x)))
            assert _v and _st in PUBLISHED, f"lot 8x: unresolved tr {_lid} {_lang} {_gg}: {_st}"
            tr_rows.append(["location", _lid, "name", _lang, _gg, None, _v, 1])
            _existing_loc_tr8x.add((_lid, _lang, _gg))
            P8X["loc_tr_added"] += 1
    P8X["locs_added"] += 1

_ensure_lg8x("celadon-city",   "lgpe",  _d_pkxenc7b_8x)
_ensure_lg8x("fuchsia-city",   "lgpe",  _d_pkxenc7b_8x)
_ensure_lg8x("quasartico-inc", "za",    _d_pkxenc9a_8x)
_ensure_lg8x("bleu-sector-6",  "zadlc", _d_pkxenc9a_8x)

# ----------------------------------------------------------------------------- Helper d'insertion d'un groupe (loc, ver, npc-trade)
def _add_trade_group8x(loc, ver, items, pkx_doc, wiki_docs, game_counter_key, extra_discreps=None):
    """items: list of (form_id, level, shiny_locked, extra_dict_or_None)."""
    global _next_eid8x
    _ch = sorted(
        [[f_, lv_, lv_, None, lk_, json.dumps(ex_, sort_keys=True, separators=(",", ":")) if ex_ else None, 0]
         for f_, lv_, lk_, ex_ in items],
        key=lambda r: [str(x) for x in r],
    )
    _vh = sha256_text(canon(_ch))
    _rk = row_key(loc, ver, "npc-trade")
    citations.append(("encounter", _rk, "*", pkx_doc, canon({"n": len(_ch), "sha256": _vh}), 1))
    _fp_parts = [f"pkhex:{_vh}"]
    for _src_name, _wdoc, _agrees in wiki_docs:
        citations.append(("encounter", _rk, "*", _wdoc, canon({"location": loc, "n": len(_ch)}), _agrees))
        _fp_parts.append(f"{_src_name}:{loc}:{len(_ch)}")
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text("|".join(_fp_parts))))
    if extra_discreps:
        for _rule, _alts, _note in extra_discreps:
            discreps.append(("encounter", _rk, "*", canon({"n": len(_ch), "sha256": _vh}), _rule, canon(_alts), _note))
            P8X["discreps_added"] += 1
    for f_, lv_, lk_, ex_ in sorted(items, key=lambda x: x[0]):
        _key = (f_, ver, loc, "npc-trade", lv_, lv_, 0)
        assert _key not in _enc_seen8x, f"lot 8x: duplicate encounter {_key}"
        _ex_s = json.dumps(ex_, sort_keys=True, separators=(",", ":")) if ex_ else None
        _enc_rows8x.append([_next_eid8x, f_, ver, loc, "npc-trade", lv_, lv_, None, 0, lk_, _ex_s])
        _enc_seen8x.add(_key)
        _next_eid8x += 1
        P8X[game_counter_key] += 1

# ----------------------------------------------------------------------------- 2. LGPE (16 lignes : 10 formes d'Alola)
_pkx7b_trades8x = [
    x for x in json.load(open(DUMP / "encounters_7b.json"))
    if isinstance(x, dict) and x.get("_type") == "EncounterTrade7b"
]
assert len(_pkx7b_trades8x) == 10, len(_pkx7b_trades8x)

_LGPE_LOC8X = {
    19:  ("19-alola",  "cerulean-city"),
    50:  ("50-alola",  "lavender-town"),
    26:  ("26-alola",  "saffron-city"),
    105: ("105-alola", "fuchsia-city"),
    103: ("103-alola", "indigo-plateau"),
    74:  ("74-alola",  "vermilion-city"),
    27:  ("27-alola",  "celadon-city"),
    88:  ("88-alola",  "cinnabar-island"),
    37:  ("37-alola",  "celadon-city"),
    52:  ("52-alola",  "cinnabar-island"),
}
_lgpe_groups8x = collections.defaultdict(list)
for _t in _pkx7b_trades8x:
    assert _t["Form"] == 1 and _t["Shiny"] == "Random", _t
    _fid, _loc = _LGPE_LOC8X[_t["Species"]]
    _vers = ("lets-go-pikachu", "lets-go-eevee") if _t["Version"] == "GG" else (("lets-go-pikachu",) if _t["Version"] == "GP" else ("lets-go-eevee",))
    for _v in _vers:
        _lgpe_groups8x[(_loc, _v)].append((_fid, int(_t["LevelMin"]), 0, {"placement": "pokeapi+bulbapedia"}))

for (_loc, _v), _items in sorted(_lgpe_groups8x.items()):
    _add_trade_group8x(
        _loc, _v, _items, _d_pkxenc7b_8x,
        [("pokeapi", _d_pkenc_8x, 1), ("bulbapedia", _d_bp_trade_8x, 1)],
        "enc_lgpe_added",
    )
assert P8X["enc_lgpe_added"] == 16, P8X["enc_lgpe_added"]

# ----------------------------------------------------------------------------- 3. SM (2 lignes : 75-alola à tapu-village)
_pkx7_sm75_8x = [
    x for x in json.load(open(DUMP / "encounters_7.json"))
    if isinstance(x, dict) and x.get("_type") == "EncounterTrade7" and x.get("Version") == "SM" and x.get("Species") == 75
]
assert len(_pkx7_sm75_8x) == 1 and _pkx7_sm75_8x[0]["Form"] == 1 and _pkx7_sm75_8x[0]["LevelMin"] == 32, _pkx7_sm75_8x

for _v in ("sun", "moon"):
    _add_trade_group8x(
        "tapu-village", _v,
        [("75-alola", 32, 1, {"placement": "pkhex+bulbapedia"})],
        _d_pkxenc7_8x,
        [("bulbapedia", _d_bp_trade_8x, 1), ("pokeapi", _d_pkenc_8x, 0)],
        "enc_sm_added",
        extra_discreps=[(
            "game-data",
            [{"source": "pokeapi", "document_id": _d_pkenc_8x, "missing": [["75-alola", 32, 32, None]], "extra": [["75", 32, 32, None]]}],
            "lot 8x: PokeAPI encounters.csv liste graveler (75) au lieu de graveler-alola (75-alola) à Tapu Village dans Sun/Moon ; "
            "PKHeX Encounters7SM.TradeGift_SM (rang 1, Form=1) et Bulbapedia donnent 75-alola niv. 32"
        )],
    )
assert P8X["enc_sm_added"] == 2, P8X["enc_sm_added"]

# ----------------------------------------------------------------------------- 4. B2W2 (34 lignes : 17 formes Yancy / Curtis à nimbasa-city)
_pkx5_b2w2_8x = [
    x for x in json.load(open(DUMP / "encounters_5.json"))
    if isinstance(x, dict) and x.get("_type") == "EncounterTrade5B2W2" and x.get("LevelMin") == 50
]
assert len(_pkx5_b2w2_8x) == 24, len(_pkx5_b2w2_8x)

_YANCY_ONLY8X = {"52", "216", "303", "410", "422"}
_CURTIS_ONLY8X = {"56", "231", "302", "408", "422-east"}
_b2w2_forms8x = {}
for _t in _pkx5_b2w2_8x:
    assert _t["Version"] == "B2W2" and _t["LevelMin"] == 50 and _t["Shiny"] == "Never", _t
    _fid = "422-east" if (_t["Species"] == 422 and _t["Form"] == 1) else str(_t["Species"])
    _trader = "yancy" if _fid in _YANCY_ONLY8X else ("curtis" if _fid in _CURTIS_ONLY8X else "yancy+curtis")
    _b2w2_forms8x[_fid] = (_fid, 50, 1, {"placement": "pkhex+wikis", "trader": _trader})

assert len(_b2w2_forms8x) == 17, len(_b2w2_forms8x)
for _v in ("black-2", "white-2"):
    _add_trade_group8x(
        "nimbasa-city", _v,
        list(_b2w2_forms8x.values()),
        _d_pkxenc5_8x,
        [("bulbapedia", _d_bp_trade_8x, 1), ("serebii", _d_ser_b2w2_8x, 1), ("pokepedia", _d_pp_brenda_8x, 1)],
        "enc_b2w2_added",
    )
assert P8X["enc_b2w2_added"] == 34, P8X["enc_b2w2_added"]

# ----------------------------------------------------------------------------- 5. ZA (4 lignes) + ZADLC (1 ligne)
_pkx9a_trades8x = {
    (x["Species"], x["Form"]): x
    for x in json.load(open(DUMP / "encounters_9a.json"))
    if isinstance(x, dict) and x.get("_type") == "EncounterTrade9a"
}
assert len(_pkx9a_trades8x) == 5, len(_pkx9a_trades8x)

_ZA_TRADES8X = [
    ((214, 0), "214",      "legends-za",     "passage-du-palais", "enc_za_added"),
    ((447, 0), "447",      "legends-za",     "academie-etoile",   "enc_za_added"),
    ((79,  1), "79-galar", "legends-za",     "south-boulevard",   "enc_za_added"),
    ((26,  1), "26-alola", "legends-za",     "quasartico-inc",    "enc_za_added"),
    ((233, 0), "233",      "mega-dimension", "bleu-sector-6",     "enc_zadlc_added"),
]
for (_sp, _fm), _fid, _ver, _loc, _ckey in _ZA_TRADES8X:
    _t = _pkx9a_trades8x[(_sp, _fm)]
    assert _t["Shiny"] == "Never", _t
    _lv = int(_t["LevelMin"])
    _ser_agrees = 0 if _fid in ("214", "233") else 1
    _xdisc = None
    if _fid == "214":
        _xdisc = [(
            "majority",
            [{"source": "serebii", "document_id": _d_ser_za_8x, "missing": [["214", 12, 12, "passage-du-palais"]], "extra": [["214", 12, 12, "rouge-street"]]}],
            "lot 8x: pour Scarhino (214) en échange PNJ dans Z-A, Serebii indique « Rouge Street » (galerie attenante) "
            "tandis que Bulbapedia et Poképédia indiquent « Passage du Palais » (passage-du-palais, lieu PKHeX za[217]) — majorité 2/3"
        )]
    elif _fid == "233":
        _xdisc = [(
            "game-data",
            [{"source": "serebii", "document_id": _d_ser_za_8x, "missing": [["233", 50, 50, None]], "extra": [["233", 64, 64, None]]}],
            "lot 8x: pour Porygon2 (233) en échange PNJ dans Méga-Dimension, l'en-tête Serebii affiche par erreur « Level 64 » "
            "(tout en indiquant « Met at Lv. 50 » dessous) ; PKHeX Encounters9a.Trades (rang 1), Bulbapedia et Poképédia donnent niv. 50"
        )]
    _add_trade_group8x(
        _loc, _ver,
        [(_fid, _lv, 1, {"placement": "pkhex+wikis"})],
        _d_pkxenc9a_8x,
        [("bulbapedia", _d_bp_trade_8x, 1), ("pokepedia", _d_pp_ech_8x, 1), ("serebii", _d_ser_za_8x, _ser_agrees)],
        _ckey,
        extra_discreps=_xdisc,
    )
assert P8X["enc_za_added"] == 4, P8X["enc_za_added"]
assert P8X["enc_zadlc_added"] == 1, P8X["enc_zadlc_added"]

# ----------------------------------------------------------------------------- 6. SVDISK (60 lignes : 30 échanges Club de la Ligue à blueberry-academy)
_SV_BASE_ONLY8X = {(194, 0), (93, 0), (872, 0)}  # échanges du jeu de base Paldea (Cascarrafa, Levincia, Cortondo)
_SV_FORM_MAP8X = {
    (52,  1): "52-alola",
    (128, 1): "128-paldea-combat-breed",
    (194, 1): "194-paldea",
}
_svdisk_items8x = []
for _t in json.load(open(DUMP / "encounters_9.json")):
    if not (isinstance(_t, dict) and _t.get("_type") == "EncounterTrade9"):
        continue
    _sf = (_t["Species"], _t["Form"])
    if _sf in _SV_BASE_ONLY8X:
        continue
    _fid = _SV_FORM_MAP8X.get(_sf, str(_t["Species"]))
    _lv = int(_t["LevelMin"])
    _is_always_shiny = (_t["Shiny"] == "Always")
    _lk = 0 if _is_always_shiny else 1
    _ex = {"placement": "pkhex+wikis", "sub_location": "league-club-room"}
    if _is_always_shiny:
        _ex["shiny"] = "always"
    _svdisk_items8x.append((_fid, _lv, _lk, _ex))

assert len(_svdisk_items8x) == 30, len(_svdisk_items8x)
for _v in ("the-indigo-disk-scarlet", "the-indigo-disk-violet"):
    _add_trade_group8x(
        "blueberry-academy", _v,
        _svdisk_items8x,
        _d_pkxenc9_8x,
        [
            ("bulbapedia", _d_bp_trade_8x, 1),
            ("serebii", _d_ser_sv_8x, 1),
            ("pokepedia", _d_pp_ech_8x, 1),
            ("pokepedia", _d_pp_club_8x, 1),
        ],
        "enc_svdisk_added",
    )
assert P8X["enc_svdisk_added"] == 60, P8X["enc_svdisk_added"]

# ----------------------------------------------------------------------------- Commit tables & invariants
_loc_rows8x.sort(key=lambda r: r[0])
_area_rows8x.sort(key=lambda r: r[0])
_lg_rows8x.sort(key=lambda r: (r[0], r[1]))
out["location"] = (out["location"][0], _loc_rows8x)
out["location_area"] = (out["location_area"][0], _area_rows8x)
out["location_game"] = (out["location_game"][0], _lg_rows8x)
out["encounter"] = (out["encounter"][0], _enc_rows8x)

# Invariants finaux
assert P8X["locs_added"] == 5, P8X["locs_added"]
assert P8X["location_game_added"] == 9, P8X["location_game_added"]
assert P8X["loc_tr_added"] == 88, P8X["loc_tr_added"]
assert P8X["discreps_added"] == 4, P8X["discreps_added"]

_all_loc_ids8x = {r[0] for r in out["location"][1]}
_has_fr8x = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "fr" and r[4] is None}
_has_en8x = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "en" and r[4] is None}
assert _all_loc_ids8x == _has_fr8x, f"lot 8x: missing fr on {sorted(_all_loc_ids8x - _has_fr8x)}"
assert _all_loc_ids8x == _has_en8x, f"lot 8x: missing en on {sorted(_all_loc_ids8x - _has_en8x)}"

_area_set8x = {r[0] for r in out["location_area"][1]}
_ver_to_game8x = {r[0]: r[1] for r in out["version"][1]}
for _r in _enc_rows8x[-117:]:
    assert _r[3] in _area_set8x, f"lot 8x: missing area {_r[3]}"
    assert (_r[3], _ver_to_game8x[_r[2]]) in _lg_set8x, f"lot 8x: missing location_game ({_r[3]}, {_ver_to_game8x[_r[2]]})"

print("phase8x", json.dumps(dict(sorted(P8X.items())), ensure_ascii=False))
