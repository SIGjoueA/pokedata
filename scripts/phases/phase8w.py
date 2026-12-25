# Lot 8w (Lot A lieux / rencontres) :
#   1. Traductions des 6 lieux sans nom FR (alola-route-1, accumula-town, malie-city, royal-avenue, birth-island, navel-rock)
#      depuis PKHeX locations.json (rang 1), sans toucher aux 881 autres lieux. Invariant : 0 lieu sans fr ni en.
#   2. Cadeaux / starters / Casino rb (14 × 4 = 56 lignes) et y (10 lignes) dans encounter (method_id = 'gift'),
#      avec niveaux Casino exacts par version (PokeAPI encounters.csv) et consignation des écarts face aux gabarits
#      fusionnés de PKHeX (Encounters1.StaticRBY / StaticRB).
#   3. Cadeaux / missions spéciales Légendes Z-A (za, 19 lignes) et Méga-Dimension (zadlc, 4 lignes) dans encounter
#      (method_id = 'gift'), avec création des 2 lieux lumiose-museum (30029) et quasartico-inc (30035) en 10 langues
#      depuis PKHeX text_za_30000_*.txt et ajout des couples location_game manquants.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 8v. Schéma 1.12.0 inchangé.

P8W = collections.Counter()
_d_pkxenc1_8w = doc("pkhex", f"{PKXREV} · Encounters1 (encounters_1.json)", PKXREV, file_sha(DUMP / "encounters_1.json"))
_d_pkxenc9a_8w = doc("pkhex", f"{PKXREV} · Encounters9a (encounters_9a.json)", PKXREV, file_sha(DUMP / "encounters_9a.json"))
_d_pkenc_8w = pkdoc("encounters")

# ----------------------------------------------------------------------------- 1. 6 lieux sans nom FR
_VER_TAG8W = re.compile(r"\s*\((?:RFVF|E|FRBG|Sm|S|RFVH|FRLG)\)\s*$")
_PAREN8W = re.compile(r"\s*\([^)]*\)\s*$")

_existing_loc_tr8w = {
    (r[1], r[3], r[4])
    for r in tr_rows
    if r[0] == "location" and r[2] == "name"
}

def _add_loc_tr8w(lid, lang, game, text_):
    assert text_, f"lot 8w: empty location name {lid} {lang} {game}"
    assert (lid, lang, game) not in _existing_loc_tr8w, f"lot 8w: duplicate translation {lid} {lang} {game}"
    rk = row_key("location", lid, "name", lang, game, None)
    obs = [("pkhex", d_pkxloc, text_)]
    if lang in pk_locnames.get(lid, {}):
        obs.append(("pokeapi", d_pkln, pk_locnames[lid][lang]))
    v_, st = resolve("translation", rk, "text", obs, lambda x: canon(p3_norm(x)))
    assert v_ and st in PUBLISHED, f"lot 8w: unresolved translation {lid} {lang} {game} -> {st}"
    tr_rows.append(["location", lid, "name", lang, game, None, v_, 1])
    _existing_loc_tr8w.add((lid, lang, game))
    P8W["loc6_tr_added"] += 1

# (location_id, pkhex_table, games_tuple, id_by_game_or_int, only_langs_or_None, cleaner)
_LOC6_8W = [
    ("alola-route-1", "sm", ("sm", "usum"), {"sm": 8, "usum": 8}, None, lambda s: _PAREN8W.sub("", s).strip()),
    ("accumula-town", "bw2", ("b2w2",), {"b2w2": 5}, None, strip_name),
    ("malie-city", "sm", ("sm",), {"sm": 132}, None, strip_name),
    ("royal-avenue", "sm", ("usum",), {"usum": 74}, None, strip_name),
    ("birth-island", "rsefrlg", ("e", "frlg"), {"e": 200, "frlg": 187}, ("de", "es", "fr", "it"), lambda s: _VER_TAG8W.sub("", s).strip()),
    ("navel-rock", "rsefrlg", ("e", "frlg"), {"e": 211, "frlg": 174}, ("de", "es", "fr", "it"), lambda s: _VER_TAG8W.sub("", s).strip()),
]

for _lid, _tbl, _games, _idx_map, _only_langs, _clean in _LOC6_8W:
    _latest_g = max(_games, key=lambda g: GAME_ORDER.get(g, 0))
    _langs = sorted(_only_langs if _only_langs is not None else GL[_latest_g])
    for _lang in _langs:
        for _g in _games:
            _raw = PKX_LOCN[_tbl].get(_lang, {}).get(str(_idx_map[_g]))
            _t = _clean(_raw) if _raw else ""
            # Pour alola-route-1, vérifie que sm[6] sans suffixe correspond bien à sm[8]
            if _lid == "alola-route-1":
                _raw6 = PKX_LOCN["sm"].get(_lang, {}).get("6", "")
                assert _clean(_raw6) == _t, f"lot 8w: alola-route-1 mismatch {_lang}: {_raw6!r} vs {_t!r}"
            _add_loc_tr8w(_lid, _lang, _g, _t)
        _raw_gen = PKX_LOCN[_tbl].get(_lang, {}).get(str(_idx_map[_latest_g]))
        _add_loc_tr8w(_lid, _lang, None, _clean(_raw_gen))

# ----------------------------------------------------------------------------- helpers location_game / encounter
_loc_rows8w = list(out["location"][1])
_area_rows8w = list(out["location_area"][1])
_lg_rows8w = list(out["location_game"][1])
_lg_set8w = {(r[0], r[1]) for r in _lg_rows8w}
_enc_rows8w = list(out["encounter"][1])
_next_eid8w = max(r[0] for r in _enc_rows8w) + 1
_enc_seen8w = {(r[1], r[2], r[3], r[4], r[5], r[6], r[8]) for r in _enc_rows8w}

def _ensure_lg8w(lid, game_id, doc_id):
    if (lid, game_id) in _lg_set8w:
        return
    _lg_rows8w.append([lid, game_id])
    _lg_set8w.add((lid, game_id))
    rkg = row_key(lid, game_id)
    verifs.append(("location_game", rkg, "*", "game-data", sha256_text(canon([lid, game_id])), sha256_text(f"pkhex:{lid}:{game_id}")))
    citations.append(("location_game", rkg, "*", doc_id, canon({"location": lid, "game": game_id}), 1))
    P8W["location_game_added"] += 1

# ----------------------------------------------------------------------------- 2. Cadeaux / starters / Casino rb et y
for _lid in ("saffron-city", "kanto-route-4"):
    _ensure_lg8w(_lid, "rb", _d_pkxenc1_8w)
    _ensure_lg8w(_lid, "y", _d_pkxenc1_8w)

# Niveaux PKHeX (Encounters1.StaticRBY / StaticRB) pour consigner les écarts Casino
_PKX1_LV8W = {
    "35": 8, "63": 6, "123": 25, "137": 18, "147": 18,
}

_RB_COMMON8W = [
    ("1", "pallet-town", 5),
    ("4", "pallet-town", 5),
    ("7", "pallet-town", 5),
    ("106", "saffron-city", 30),
    ("107", "saffron-city", 30),
    ("131", "saffron-city", 15),
    ("129", "kanto-route-4", 5),
    ("133", "celadon-city", 25),
]
_RB_VER8W = {
    "red":         [("30", "celadon-city", 17), ("35", "celadon-city", 8),  ("63", "celadon-city", 9),  ("123", "celadon-city", 25), ("137", "celadon-city", 26), ("147", "celadon-city", 18)],
    "red-japan":   [("30", "celadon-city", 17), ("35", "celadon-city", 8),  ("63", "celadon-city", 9),  ("123", "celadon-city", 25), ("137", "celadon-city", 26), ("147", "celadon-city", 18)],
    "blue":        [("33", "celadon-city", 17), ("35", "celadon-city", 12), ("63", "celadon-city", 6),  ("127", "celadon-city", 20), ("137", "celadon-city", 18), ("147", "celadon-city", 24)],
    "green-japan": [("33", "celadon-city", 17), ("35", "celadon-city", 12), ("63", "celadon-city", 6),  ("127", "celadon-city", 20), ("137", "celadon-city", 18), ("147", "celadon-city", 24)],
}
_Y_GIFTS8W = [
    ("25", "pallet-town", 5),
    ("37", "celadon-city", 18),
    ("40", "celadon-city", 22),
    ("123", "celadon-city", 30),
    ("127", "celadon-city", 30),
    ("133", "celadon-city", 25),
    ("106", "saffron-city", 30),
    ("107", "saffron-city", 30),
    ("131", "saffron-city", 15),
    ("129", "kanto-route-4", 5),
]

_rby_sets8w = collections.defaultdict(list)  # (loc, version) -> [(form, lv)]
for _v, _excl in _RB_VER8W.items():
    for _f, _loc, _lv in _RB_COMMON8W + _excl:
        _rby_sets8w[(_loc, _v)].append((_f, _lv))
for _f, _loc, _lv in _Y_GIFTS8W:
    _rby_sets8w[(_loc, "yellow")].append((_f, _lv))

_extra_rby8w = json.dumps({"placement": "pokeapi"}, separators=(",", ":"))
for (_loc, _v), _items in sorted(_rby_sets8w.items()):
    _ch = sorted([[_f, _lv, _lv, None, 0, _extra_rby8w] for _f, _lv in _items], key=lambda r: [str(x) for x in r])
    _vh = sha256_text(canon(_ch))
    _rk = row_key(_loc, _v, "gift")
    _pk_proj = sorted([[_f, _lv, _lv, None] for _f, _lv in _items], key=str)
    _sh = sha256_text(canon(_pk_proj))
    _diff = []
    if _loc == "celadon-city":
        for _f, _lv in sorted(_items, key=lambda x: int(x[0])):
            if _f in _PKX1_LV8W and _PKX1_LV8W[_f] != _lv:
                _diff.append([_f, _PKX1_LV8W[_f], _lv])
    citations.append(("encounter", _rk, "*", _d_pkxenc1_8w, canon({"n": len(_ch), "sha256": _vh}), 0 if _diff else 1))
    citations.append(("encounter", _rk, "*", _d_pkenc_8w, canon({"n": len(_pk_proj), "sha256": _sh}), 1))
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text(f"pkhex:{_vh}|pokeapi:{_sh}")))
    if _diff:
        discreps.append((
            "encounter", _rk, "*", canon({"n": len(_ch), "sha256": _vh}), "game-data",
            canon([{"source": "pkhex", "document_id": _d_pkxenc1_8w,
                    "missing": [[f_, vlv, vlv, None] for f_, plv, vlv in _diff],
                    "extra": [[f_, plv, plv, None] for f_, plv, vlv in _diff]}]),
            "lot 8w: PKHeX Encounters1.StaticRBY/StaticRB fusionne les niveaux du Casino de Céladopole au minimum inter-versions "
            "(63 niv.6, 35 niv.8, 123 niv.25, 137 niv.18, 147 niv.18) pour la légalité ; niveaux exacts par version retenus depuis PokeAPI encounters.csv"
        ))
        P8W["rby_casino_discreps"] += 1
    for _f, _lv in sorted(_items, key=lambda x: int(x[0])):
        _key = (_f, _v, _loc, "gift", _lv, _lv, 0)
        assert _key not in _enc_seen8w, f"lot 8w: duplicate encounter {_key}"
        _enc_rows8w.append([_next_eid8w, _f, _v, _loc, "gift", _lv, _lv, None, 0, 0, _extra_rby8w])
        _enc_seen8w.add(_key)
        _next_eid8w += 1
        P8W["enc_rb_added" if _v != "yellow" else "enc_y_added"] += 1

assert P8W["enc_rb_added"] == 56, P8W["enc_rb_added"]
assert P8W["enc_y_added"] == 10, P8W["enc_y_added"]

# ----------------------------------------------------------------------------- 3. Cadeaux / missions spéciales Légendes Z-A (za / zadlc)
_ZA_TXT_DIR8W = pathlib.Path("/workspace/pokedata-src/pkhex/PKHeX.Core/Resources/text/locations/gen9a")
_za_txt_docs8w = {}
_za_txt_lines8w = {}
for _lang in sorted(GL["za"]):
    _p = _ZA_TXT_DIR8W / f"text_za_30000_{_lang}.txt"
    assert _p.exists(), f"lot 8w: missing {_p}"
    _za_txt_docs8w[_lang] = doc(
        "pkhex",
        f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/locations/gen9a/text_za_30000_{_lang}.txt",
        "26.10.18",
        file_sha(_p),
    )
    _za_txt_lines8w[_lang] = _p.read_text(encoding="utf-8-sig").splitlines()

_NEW_ZA_LOCS8W = [
    ("lumiose-museum", 30029, "za"),
    ("quasartico-inc", 30035, "zadlc"),
]
_have_locs8w = {r[0] for r in _loc_rows8w}
for _lid, _met_id, _g in _NEW_ZA_LOCS8W:
    assert _lid not in _have_locs8w, f"lot 8w: location already exists {_lid}"
    _idx = _met_id - 30000
    _en_raw = _za_txt_lines8w["en"][_idx].strip()
    _en_clean = re.sub(r"^the\s+", "", _en_raw)
    _loc_rows8w.append([_lid, "kalos", None])
    _area_rows8w.append([_lid, _lid, None])
    _have_locs8w.add(_lid)
    _rk = row_key(_lid)
    _obs_h = sha256_text(f"pkhex:{_g}:{_met_id}")
    citations.append(("location", _rk, "*", _za_txt_docs8w["en"], canon({"met": [[_g, _met_id, _en_raw, "text_za_30000"]]}), 1))
    verifs.append(("location", _rk, "*", "game-data", sha256_text(canon({"id": _lid, "region": "kalos"})), _obs_h))
    citations.append(("location_area", _rk, "*", _za_txt_docs8w["en"], canon({"location": _lid}), 1))
    verifs.append(("location_area", _rk, "*", "game-data", sha256_text(canon({"id": _lid, "location": _lid})), _obs_h))
    _ensure_lg8w(_lid, _g, _za_txt_docs8w["en"])
    for _lang in sorted(GL[_g]):
        _raw = _za_txt_lines8w[_lang][_idx].strip()
        _t = re.sub(r"^the\s+", "", _raw) if _lang == "en" else _raw
        assert _t, f"lot 8w: empty ZA loc text {_lid} {_lang}"
        for _gg in (_g, None):
            _rkt = row_key("location", _lid, "name", _lang, _gg, None)
            _v, _st = resolve("translation", _rkt, "text", [("pkhex", _za_txt_docs8w[_lang], _t)], lambda x: canon(p3_norm(x)))
            assert _v and _st in PUBLISHED
            tr_rows.append(["location", _lid, "name", _lang, _gg, None, _v, 1])
            _existing_loc_tr8w.add((_lid, _lang, _gg))
            P8W["za_loc_tr_added"] += 1
    P8W["za_locs_added"] += 1

# Couples location_game manquants pour les lieux existants utilisés par les cadeaux ZA / ZADLC
_ensure_lg8w("lumiose-city", "za", _d_pkxenc9a_8w)
_ensure_lg8w("rouge-sector-1", "zadlc", _d_pkxenc9a_8w)

# Map met_id -> (location_id, version_id)
_ZA_MET8W = {
    30026: ("lumiose-city", "legends-za"),
    30027: ("pokemon-research-lab", "legends-za"),
    30028: ("wild-zone-11", "legends-za"),
    30029: ("lumiose-museum", "legends-za"),
    30030: ("academie-etoile", "legends-za"),
    30031: ("magenta-sector-2", "legends-za"),
    30033: ("rouge-sector-1", "mega-dimension"),
    30034: ("hyperspace-lumiose", "mega-dimension"),
    30035: ("quasartico-inc", "mega-dimension"),
}
_ZA_FORM8W = {
    (670, 5): "670-eternal",
    (618, 1): "618-galar",
    (665, 8): "665-marine",
}

_e9a_raw8w = json.loads((DUMP / "encounters_9a.json").read_text(encoding="utf-8"))
# Déduplication : pour 696 et 698 niv.20 (deux gabarits : Shiny=Never + Shiny=Random), fusion en 1 ligne non shiny-locked
_za_merged8w = {}  # (loc, ver, form_id, lv_min, lv_max, is_alpha) -> shiny_locked (min)
for _r in _e9a_raw8w:
    _met = _r.get("Location", 0)
    if _met not in _ZA_MET8W:
        continue
    assert _r.get("_type") == "EncounterGift9a", _r
    _loc, _ver = _ZA_MET8W[_met]
    _sp, _fm = int(_r["Species"]), int(_r.get("Form", 0))
    _fid = _ZA_FORM8W.get((_sp, _fm), str(_sp) if _fm == 0 else None)
    assert _fid is not None, f"lot 8w: unmapped ZA form {(_sp, _fm)}"
    _lo, _hi = int(_r["LevelMin"]), int(_r["LevelMax"])
    _alpha = 1 if _r.get("IsAlpha") else 0
    _locked = 1 if _r.get("Shiny") == "Never" else 0
    _k = (_loc, _ver, _fid, _lo, _hi, _alpha)
    if _k in _za_merged8w:
        _za_merged8w[_k] = min(_za_merged8w[_k], _locked)
        P8W["za_fossil_dupes_merged"] += 1
    else:
        _za_merged8w[_k] = _locked

assert P8W["za_fossil_dupes_merged"] == 2, P8W["za_fossil_dupes_merged"]

_za_sets8w = collections.defaultdict(list)
for (_loc, _ver, _fid, _lo, _hi, _alpha), _locked in sorted(_za_merged8w.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2], kv[0][3], kv[0][5])):
    _za_sets8w[(_loc, _ver)].append((_fid, _lo, _hi, _alpha, _locked))

for (_loc, _ver), _items in sorted(_za_sets8w.items()):
    _ch = sorted([[_f, _lo, _hi, None, _lk, None, _al] for _f, _lo, _hi, _al, _lk in _items], key=lambda r: [str(x) for x in r])
    _vh = sha256_text(canon(_ch))
    _rk = row_key(_loc, _ver, "gift")
    citations.append(("encounter", _rk, "*", _d_pkxenc9a_8w, canon({"n": len(_ch), "sha256": _vh}), 1))
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text(f"pkhex:{_vh}")))
    for _f, _lo, _hi, _al, _lk in _items:
        _key = (_f, _ver, _loc, "gift", _lo, _hi, _al)
        assert _key not in _enc_seen8w, f"lot 8w: duplicate ZA encounter {_key}"
        _enc_rows8w.append([_next_eid8w, _f, _ver, _loc, "gift", _lo, _hi, None, _al, _lk, None])
        _enc_seen8w.add(_key)
        _next_eid8w += 1
        P8W["enc_za_added" if _ver == "legends-za" else "enc_zadlc_added"] += 1

assert P8W["enc_za_added"] == 19, P8W["enc_za_added"]
assert P8W["enc_zadlc_added"] == 4, P8W["enc_zadlc_added"]

# Sort & commit tables
_loc_rows8w.sort(key=lambda r: r[0])
_area_rows8w.sort(key=lambda r: r[0])
_lg_rows8w.sort(key=lambda r: (r[0], r[1]))
out["location"] = (out["location"][0], _loc_rows8w)
out["location_area"] = (out["location_area"][0], _area_rows8w)
out["location_game"] = (out["location_game"][0], _lg_rows8w)
out["encounter"] = (out["encounter"][0], _enc_rows8w)

# Invariant final : 0 lieu sans fr ni en
_all_loc_ids8w = {r[0] for r in out["location"][1]}
_has_fr8w = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "fr" and r[4] is None}
_has_en8w = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "en" and r[4] is None}
assert _all_loc_ids8w == _has_fr8w, f"lot 8w: missing fr on {sorted(_all_loc_ids8w - _has_fr8w)}"
assert _all_loc_ids8w == _has_en8w, f"lot 8w: missing en on {sorted(_all_loc_ids8w - _has_en8w)}"

print("phase8w", json.dumps(dict(sorted(P8W.items())), ensure_ascii=False))
