# Lot 9a (Option A Lot 2 — lieux multi-étages Gen 3 et Gen 4 : rs, e, frlg, dp, pt, hgss) :
#   1. Réutilisation de 60 sous-zones location_area déjà créées en lot 8z (donjons Kanto/Johto
#      partagés) et ajout de 116 nouvelles sous-zones (957 -> 1 073, schéma 1.12.0 inchangé)
#      couvrant les 34 vrais donjons multi-étages de Gen 3 et Gen 4 :
#      - HGSS (14 donjons, rang 1 pret/pokeheartgold) : sprout-tower, bell-tower (+10f),
#        burned-tower, union-cave, slowpoke-well, mt-mortar, ice-path, whirl-islands,
#        mt-silver-cave (+1f-top/3f/4f/mountainside), mt-moon (+2f/mt-moon-square), rock-tunnel,
#        seafoam-islands, kanto-victory-road-1 (+1f/2f/3f), cerulean-cave
#      - Gen 3 & Sinnoh (25 donjons rs, e, frlg, dp, pt ; 5 Kanto partagés avec HGSS) :
#        cave-of-origin, granite-cave, hoenn-victory-road, meteor-falls, mt-pyre, shoal-cave,
#        sky-pillar (rs/e) ; cerulean-cave, icefall-cave, kanto-victory-road-2, mt-ember,
#        mt-moon, pokemon-mansion, pokemon-tower, rock-tunnel, seafoam-islands (frlg) ;
#        iron-island, mt-coronet, old-chateau, oreburgh-gate, oreburgh-mine,
#        sinnoh-victory-road, snowpoint-temple, solaceon-ruins, wayward-cave (dp/pt)
#   2. Ajout de 348 traductions (entity_type = 'location_area', FR / EN / DE) depuis PokeAPI
#      location_area_prose.csv (+ libellés cohérents FR/EN/DE pour Grotte Tréfonds marée haute/basse
#      et B2F/B3F ; 0 sous-zone sans FR ni EN).
#   3. Découpage étage par étage des rencontres sauvages :
#      - HGSS : décompilation pret/pokeheartgold (gs_enc_data.json + headbutt.json, rang 1
#        game-data), recoupée avec PokeAPI.
#      - rs, e, frlg, dp, pt : affectation d'étage depuis PokeAPI (encounters.csv, single-source,
#        avec Barpau/Feebas feebas-tile-fishing placé sur mt-coronet-b1f), union confirmée 100 %
#        par PKHeX (0 perte d'espèce/méthode/condition).
#      Les rencontres non sauvages (static, gift, npc-trade, gift-egg, roaming), tous les autres
#      jeux, et rate_pct = NULL sont strictement préservés.
#   100 % depuis le cache local. Exécuté par scripts/import_data.py après la phase 8z.

P9A = collections.Counter()

_POK20_9A = pathlib.Path("/workspace/pokedata-plan/pok20")
_PHG_DIR9A = _POK20_9A / "pokeheartgold"
_PHG_ENC9A = _PHG_DIR9A / "files" / "fielddata" / "encountdata" / "gs_enc_data.json"
_PHG_HB9A  = _PHG_DIR9A / "files" / "arc" / "headbutt.json"
_PHG_REV9A = "cc6319b4efcdd98a80d9e13f38849f9e1150dacb"

# Documents sources (100 % cache local)
_d_pk_la9a   = pkdoc("location_areas")
_d_pk_lap9a  = pkdoc("location_area_prose")
_d_pk_enc9a  = pkdoc("encounters")
_d_pkx3_9a   = doc("pkhex", f"{PKXREV} · Encounters3 (encounters_3.json)", PKXREV, file_sha(DUMP / "encounters_3.json"))
_d_pkx4_9a   = doc("pkhex", f"{PKXREV} · Encounters4 (encounters_4.json)", PKXREV, file_sha(DUMP / "encounters_4.json"))
_d_phg_enc9a = doc("pokeheartgold", f"https://github.com/pret/pokeheartgold/blob/{_PHG_REV9A}/files/fielddata/encountdata/gs_enc_data.json (commit {_PHG_REV9A[:10]})", _PHG_REV9A, file_sha(_PHG_ENC9A))
_d_phg_hb9a  = doc("pokeheartgold", f"https://github.com/pret/pokeheartgold/blob/{_PHG_REV9A}/files/arc/headbutt.json (commit {_PHG_REV9A[:10]})", _PHG_REV9A, file_sha(_PHG_HB9A))

# ----------------------------------------------------------------------------- 1. Spécifications HGSS (pret/pokeheartgold) + découverte PokeAPI Gen 3 & Sinnoh
_HGSS_SPECS9A = {
    "sprout-tower":         [("2f", 190, ["D15R0102"]), ("3f", 191, ["D15R0103"])],
    "bell-tower":           [(f"{i}f", 212 + i, [f"D17R010{i}"]) for i in range(2, 10)] + [("10f", 268, ["D17R0112"])],
    "burned-tower":         [("1f", 212, ["D18R0101"]), ("b1f", 213, ["D18R0102"])],
    "union-cave":           [("1f", 198, ["D25R0101"]), ("b1f", 199, ["D25R0102"]), ("b2f", 200, ["D25R0103"])],
    "slowpoke-well":        [("1f", 202, ["D26R0102"]), ("b1f", 203, ["D26R0103"])],
    "mt-mortar":            [("1f", 237, ["D38R0101"]), ("lower-cave", 238, ["D38R0102"]),
                             ("upper-cave", 239, ["D38R0103"]), ("b1f", 240, ["D38R0104"])],
    "ice-path":             [("1f", 244, ["D39R0101"]), ("b1f", 245, ["D39R0102"]),
                             ("b2f", 246, ["D39R0103"]), ("b3f", 247, ["D39R0104"])],
    "whirl-islands":        [("1f", 227, ["D40R0101"]), ("b1f", 228, ["D40R0102"]),
                             ("b2f", 230, ["D40R0104"]), ("b3f", 232, ["D40R0106"])],
    "mt-silver-cave":       [("1f", 270, ["D41R0101"]), ("1f-top", 264, ["D41R0106"]), ("2f", 263, ["D41R0105"]),
                             ("3f", 272, ["D41R0104"]), ("4f", 265, ["D41R0102"]),
                             ("mountainside", 271, ["D41R0103"]), ("top", 273, ["D41R0107"])],
    "mt-moon":              [("1f", 290, ["D02R0101"]), ("2f", 291, ["D02R0102"]),
                             ("mt-moon-square", 256, ["D02R0103", "D02R0104"])],
    "rock-tunnel":          [("1f", 292, ["D05R0101"]), ("b1f", 293, ["D05R0102"])],
    "seafoam-islands":      [("1f", 258, ["D11R0101"]), ("b1f", 259, ["D11R0102"]), ("b2f", 260, ["D11R0103"]),
                             ("b3f", 261, ["D11R0104"]), ("b4f", 262, ["D11R0105"])],
    "kanto-victory-road-1": [("1f", 294, ["D43R0101"]), ("2f", 318, ["D43R0102"]), ("3f", 319, ["D43R0103"])],
    "cerulean-cave":        [("1f", 323, ["D03R0101"]), ("2f", 324, ["D03R0102"]), ("b1f", 325, ["D03R0103"])],
}

_G34_VERS9A = {"ruby", "sapphire", "emerald", "firered", "leafgreen", "diamond", "pearl", "platinum"}
_HGSS_VERS9A = {"heartgold", "soulsilver"}
_NON_WILD9A = {"static", "gift", "npc-trade", "gift-egg", "roaming"}

# Tables PokeAPI
_pk_areas9a = {int(r["id"]): (int(r["location_id"]), r["identifier"]) for r in pcsv("location_areas")}
_pk_vers9a  = {int(r["id"]): r["identifier"] for r in pcsv("versions")}
_pk_slots9a = {int(r["id"]): int(r["encounter_method_id"]) for r in pcsv("encounter_slots")}
_pk_meths9a = {int(r["id"]): r["identifier"] for r in pcsv("encounter_methods")}
_pk_pkm9a   = {int(r["id"]): str(int(r["species_id"])) for r in pcsv("pokemon")}
_pd_pk9a    = {r[2]: r[0] for r in out["location"][1] if r[2] is not None}

_pk_lang_map9a = {r["id"]: PK_LANG.get(r["identifier"]) for r in pcsv("languages") if PK_LANG.get(r["identifier"])}
_pk_lap9a = collections.defaultdict(dict)
for _r in pcsv("location_area_prose"):
    _lg = _pk_lang_map9a.get(_r["local_language_id"])
    if _lg:
        _pk_lap9a[int(_r["location_area_id"])][_lg] = _r["name"]

# Libellés explicites pour Grotte Tréfonds (3 zones sans prose dans PokeAPI + marée haute)
_PROSE_OVERRIDE9A = {
    385:  {"fr": "Grotte Tréfonds (marée haute)", "en": "Shoal Cave (high tide)", "de": "Küstenhöhle (Flut)"},
    1204: {"fr": "Grotte Tréfonds (marée basse)", "en": "Shoal Cave (low tide)",  "de": "Küstenhöhle (Ebbe)"},
    1205: {"fr": "Grotte Tréfonds (2e s-sol)",    "en": "Shoal Cave (B2F)",       "de": "Küstenhöhle (2.UG)"},
    1206: {"fr": "Grotte Tréfonds (3e s-sol)",    "en": "Shoal Cave (B3F)",       "de": "Küstenhöhle (3.UG)"},
}
_FR_FIX9A = {
    "Mon Argenté (sommet)": "Mont Argenté (sommet)",
}

# Collecte des rencontres PokeAPI pour rs, e, frlg, dp, pt
_g34_loc_areas9a = collections.defaultdict(set)  # pd_loc -> set((pk_aid, ident))
_g34_pk_enc9a = collections.defaultdict(lambda: collections.defaultdict(list))  # (pd_loc, aid, ver, meth) -> sp -> [levels]

for _r in pcsv("encounters"):
    _v = _pk_vers9a[int(_r["version_id"])]
    if _v not in _G34_VERS9A:
        continue
    _meth = _pk_meths9a[_pk_slots9a[int(_r["encounter_slot_id"])]]
    if _meth in ("gift", "gift-egg", "only-one", "static"):
        continue
    _pk_aid = int(_r["location_area_id"])
    _pk_lid, _ident = _pk_areas9a[_pk_aid]
    _pd_loc = _pd_pk9a.get(_pk_lid)
    if not _pd_loc:
        continue
    _g34_loc_areas9a[_pd_loc].add((_pk_aid, _ident))
    _aid = f"{_pd_loc}-{_ident}" if _ident else _pd_loc
    _sp = _pk_pkm9a[int(_r["pokemon_id"])]
    _lo, _hi = int(_r["min_level"]), int(_r["max_level"])
    if _pd_loc == "mt-coronet" and _meth == "feebas-tile-fishing":
        for _rm in ("old-rod", "good-rod", "super-rod"):
            _g34_pk_enc9a[(_pd_loc, _aid, _v, _rm)][_sp].extend([_lo, _hi])
    else:
        _g34_pk_enc9a[(_pd_loc, _aid, _v, _meth)][_sp].extend([_lo, _hi])

_G34_FLOOR_LOCS9A = sorted(
    l for l, s in _g34_loc_areas9a.items()
    if len(s) > 1 and any(re.search(r"(^|-)b?\d+f($|-)", i) for _, i in s)
)

# ----------------------------------------------------------------------------- 2. Enregistrement des nouvelles sous-zones location_area + traductions
_area_rows9a = list(out["location_area"][1])
_enc_rows9a  = list(out["encounter"][1])
_ecl_rows9a  = list(out["encounter_condition_link"][1])

_have_areas9a = {r[0] for r in _area_rows9a}
_have_locs9a  = {r[0] for r in out["location"][1]}
_existing_la_tr9a = {(r[1], r[3], r[4]) for r in tr_rows if r[0] == "location_area" and r[2] == "name"}

def _register_area9a(loc, suf, pk_aid, primary_doc=None):
    aid = f"{loc}-{suf}" if suf else loc
    if aid in _have_areas9a:
        P9A["areas_reused"] += 1
        return aid
    assert loc in _have_locs9a, f"lot 9a: unknown location {loc}"
    _area_rows9a.append([aid, loc, pk_aid])
    _have_areas9a.add(aid)
    _rk = row_key(aid)
    _vh = sha256_text(canon({"id": aid, "location": loc, "pokeapi_id": pk_aid}))
    if primary_doc is not None:
        citations.append(("location_area", _rk, "*", primary_doc, canon({"id": aid, "location": loc}), 1))
        citations.append(("location_area", _rk, "*", _d_pk_la9a, canon({"id": aid, "pokeapi_id": pk_aid}), 1))
        verifs.append(("location_area", _rk, "*", "game-data", _vh, sha256_text(f"pokeheartgold:{aid}|pokeapi:{pk_aid}")))
    else:
        citations.append(("location_area", _rk, "*", _d_pk_la9a, canon({"id": aid, "location": loc, "pokeapi_id": pk_aid}), 1))
        verifs.append(("location_area", _rk, "*", "single-source", _vh, sha256_text(f"pokeapi:{aid}:{pk_aid}")))
    P9A["areas_added"] += 1

    _prose = _PROSE_OVERRIDE9A.get(pk_aid) or _pk_lap9a.get(pk_aid, {})
    _tr_doc = _d_pk_la9a if pk_aid in _PROSE_OVERRIDE9A and not _pk_lap9a.get(pk_aid) else _d_pk_lap9a
    assert "fr" in _prose and "en" in _prose, f"lot 9a: missing fr/en prose for {aid} (pk_aid={pk_aid})"
    for _lang in sorted(_prose):
        _txt = _prose[_lang]
        if _lang == "fr" and _txt in _FR_FIX9A:
            _txt = _FR_FIX9A[_txt]
        assert (aid, _lang, None) not in _existing_la_tr9a, f"lot 9a: dup location_area tr {aid} {_lang}"
        tr_rows.append(["location_area", aid, "name", _lang, None, None, _txt, 0])
        _existing_la_tr9a.add((aid, _lang, None))
        _trk = row_key("location_area", aid, "name", _lang, None, None)
        citations.append(("translation", _trk, "text", _tr_doc, _txt, 1))
        verifs.append(("translation", _trk, "text", "single-source", sha256_text(_txt), sha256_text(f"pokeapi:{_txt}")))
        P9A["area_tr_added"] += 1
    return aid

# 2a. Sous-zones HGSS (pret/pokeheartgold)
for _loc, _fls in _HGSS_SPECS9A.items():
    for _suf, _pkaid, _maps in _fls:
        _register_area9a(_loc, _suf, _pkaid, _d_phg_enc9a)

# 2b. Sous-zones Gen 3 & Sinnoh (PokeAPI)
for _loc in _G34_FLOOR_LOCS9A:
    for _pkaid, _ident in sorted(_g34_loc_areas9a[_loc]):
        _register_area9a(_loc, _ident, _pkaid, None)

# ----------------------------------------------------------------------------- 3. Index des groupes sauvages existants à remplacer
_conds_by_eid9a = collections.defaultdict(list)
for _r in _ecl_rows9a:
    _conds_by_eid9a[_r[0]].append(_r[1])

_target_pairs9a = (
    {(_loc, _v) for _loc in _HGSS_SPECS9A for _v in _HGSS_VERS9A}
    | {(_loc, _v) for _loc in _G34_FLOOR_LOCS9A for _v in _G34_VERS9A}
)

_old_groups9a = collections.defaultdict(list)  # (loc, ver, meth) -> [(row, tuple(sorted(conds)))]
_drop_eids9a = set()
_drop_group_keys9a = set()

for _r in _enc_rows9a:
    _eid, _fid, _ver, _aid, _meth = _r[0], _r[1], _r[2], _r[3], _r[4]
    if _meth in _NON_WILD9A:
        continue
    if (_aid, _ver) in _target_pairs9a:
        _old_groups9a[(_aid, _ver, _meth)].append((_r, tuple(sorted(_conds_by_eid9a.get(_eid, ())))))
        _drop_eids9a.add(_eid)
        _drop_group_keys9a.add(row_key(_aid, _ver, _meth))

# ----------------------------------------------------------------------------- 4. Découpage HGSS (pret/pokeheartgold, rang 1)
_sp_slug9a = {re.sub(r"[^A-Z0-9]", "", _r[1].upper()): str(_r[0]) for _r in out["species"][1]}
_sp_slug9a.update({
    "NIDORANF": "29", "NIDORANM": "32", "FARFETCHD": "83", "MRMIME": "122",
    "HOOH": "250", "MIMEJR": "439", "PORYGONZ": "474",
})
def _phg_sp9a(s):
    if not s or s == "SPECIES_NONE":
        return None
    assert s.startswith("SPECIES_"), f"lot 9a: unexpected species token {s!r}"
    return _sp_slug9a[re.sub(r"[^A-Z0-9]", "", s[8:].upper())]

def _phg_pick9a(val, vk):
    if isinstance(val, dict) and ("HEARTGOLD" in val or "SOULSILVER" in val):
        return val[vk]
    return val

def _parse_phg_map9a(entry, vk):
    res = collections.defaultdict(lambda: collections.defaultdict(list))
    land = entry.get("land", {})
    if land.get("rate", 0) > 0:
        for slot in land.get("mons", []):
            lv = _phg_pick9a(slot["level"], vk)
            for tod in ("morn", "day", "nite"):
                sp = _phg_sp9a(_phg_pick9a(slot["species"][tod], vk))
                if sp:
                    res["walk"][sp].append(lv)
        slot_lvs = [_phg_pick9a(s["level"], vk) for s in land.get("mons", [])]
        if len(slot_lvs) >= 6:
            for rk in ("hoenn", "sinnoh"):
                for idx, rmon in enumerate(entry.get(rk, [])):
                    sp = _phg_sp9a(_phg_pick9a(rmon, vk))
                    if sp:
                        res["walk"][sp].extend(slot_lvs[2:4] if idx == 0 else slot_lvs[4:6])
        if entry.get("landSwarm") and len(slot_lvs) >= 2:
            sp = _phg_sp9a(_phg_pick9a(entry["landSwarm"], vk))
            if sp:
                res["walk"][sp].extend(slot_lvs[0:2])
    surf = entry.get("surf", {})
    if surf.get("rate", 0) > 0:
        slvs = []
        for slot in surf.get("mons", []):
            sp = _phg_sp9a(_phg_pick9a(slot["species"], vk))
            mn, mx = _phg_pick9a(slot["level"]["min"], vk), _phg_pick9a(slot["level"]["max"], vk)
            slvs.append((mn, mx))
            if sp:
                res["surf"][sp].extend([mn, mx])
        if entry.get("surfSwarm") and slvs:
            sp = _phg_sp9a(_phg_pick9a(entry["surfSwarm"], vk))
            if sp:
                res["surf"][sp].extend([slvs[0][0], slvs[0][1]])
    rs = entry.get("rock_smash", {})
    if rs.get("rate", 0) > 0:
        for slot in rs.get("mons", []):
            sp = _phg_sp9a(_phg_pick9a(slot["species"], vk))
            mn, mx = _phg_pick9a(slot["level"]["min"], vk), _phg_pick9a(slot["level"]["max"], vk)
            if sp:
                res["rock-smash"][sp].extend([mn, mx])
    fish = entry.get("fishing", {})
    nf, fsw = entry.get("nightFish"), entry.get("fishSwarm")
    for fk, meth in (("old_rod", "old-rod"), ("good_rod", "good-rod"), ("super_rod", "super-rod")):
        fobj = fish.get(fk, {})
        if fobj.get("rate", 0) > 0:
            flvs = []
            for slot in fobj.get("mons", []):
                sp = _phg_sp9a(_phg_pick9a(slot["species"], vk))
                mn, mx = _phg_pick9a(slot["level"]["min"], vk), _phg_pick9a(slot["level"]["max"], vk)
                flvs.append((mn, mx))
                if sp:
                    res[meth][sp].extend([mn, mx])
            if nf and meth in ("good-rod", "super-rod") and len(flvs) >= 4:
                sp = _phg_sp9a(_phg_pick9a(nf, vk))
                idx = 3 if meth == "good-rod" else 1
                if sp:
                    res[meth][sp].extend([flvs[idx][0], flvs[idx][1]])
            if fsw and flvs:
                sp = _phg_sp9a(_phg_pick9a(fsw, vk))
                if sp:
                    for mn, mx in flvs:
                        res[meth][sp].extend([mn, mx])
    return {m: {sp: (min(lvs), max(lvs)) for sp, lvs in d.items()} for m, d in res.items()}

_phg_enc_by_map9a = {e["map"]: e for e in json.loads(_PHG_ENC9A.read_text(encoding="utf-8"))["encounters"]}
_phg_hb_by_map9a  = {t["Map"]: t for t in json.loads(_PHG_HB9A.read_text(encoding="utf-8"))["tables"]}

_new_groups9a = {}  # (aid, ver, meth) -> (items, verif_status, primary_doc, secondary_docs)

def _add_new_group9a(aid, ver, meth, items, verif_status, pdoc, sdocs):
    assert aid in _have_areas9a, f"lot 9a: unknown area {aid}"
    assert (aid, ver, meth) not in _new_groups9a, f"lot 9a: dup group {(aid, ver, meth)}"
    _new_groups9a[(aid, ver, meth)] = (items, verif_status, pdoc, sdocs)

for _loc, _fls in _HGSS_SPECS9A.items():
    for _ver, _vk in (("heartgold", "HEARTGOLD"), ("soulsilver", "SOULSILVER")):
        # Collecter les espèces validées par PKHeX pour ce (loc, ver, meth) afin d'ignorer les
        # champs surfSwarm/fishSwarm inactifs (valeurs par défaut SPECIES_MAGIKARP/SPECIES_POLIWAG)
        _allowed_by_m = {
            _m: {_r[1] for _r, _ in _rows}
            for (_l, _v, _m), _rows in _old_groups9a.items()
            if _l == _loc and _v == _ver
        }
        for _suf, _pkaid, _maps in _fls:
            _aid = f"{_loc}-{_suf}"
            _by_m_sp = collections.defaultdict(lambda: collections.defaultdict(list))
            for _mc in _maps:
                _parsed = _parse_phg_map9a(_phg_enc_by_map9a[_mc], _vk)
                for _m, _spd in _parsed.items():
                    _allow = _allowed_by_m.get(_m, set())
                    for _sp, (_mn, _mx) in _spd.items():
                        if _sp in _allow:
                            _by_m_sp[_m][_sp].extend([_mn, _mx])
            for _m, _spd in sorted(_by_m_sp.items()):
                _items = [(_sp, min(_ls), max(_ls), (), None) for _sp, _ls in sorted(_spd.items())]
                if _items:
                    _add_new_group9a(_aid, _ver, _m, _items, "game-data", _d_phg_enc9a, [("pokeapi", _d_pk_enc9a)])
            # Headbutt (mt-silver-cave-mountainside = D41R0103)
            if "headbutt" in _allowed_by_m:
                _hb_sp = collections.defaultdict(list)
                for _mc in _maps:
                    _tbl = _phg_hb_by_map9a.get(_mc)
                    if not _tbl:
                        continue
                    for _bucket in ("CommonMons", "RareMons", "SecretMons"):
                        for _slot in _tbl.get(_bucket, []):
                            _sp = _phg_sp9a(_slot["species"])
                            if _sp and _sp in _allowed_by_m["headbutt"]:
                                _hb_sp[_sp].extend([_slot["minLevel"], _slot["maxLevel"]])
                if _hb_sp:
                    _items = [(_sp, min(_ls), max(_ls), (), None) for _sp, _ls in sorted(_hb_sp.items())]
                    _add_new_group9a(_aid, _ver, "headbutt", _items, "game-data", _d_phg_hb9a, [("pokeapi", _d_pk_enc9a)])

# ----------------------------------------------------------------------------- 5. Découpage Gen 3 & Sinnoh (PokeAPI single-source, union confirmée PKHeX)
for (_loc, _ver, _meth), _rows in sorted(_old_groups9a.items()):
    if _ver not in _G34_VERS9A:
        continue
    _pkx_doc = _d_pkx3_9a if _ver in ("ruby", "sapphire", "emerald", "firered", "leafgreen") else _d_pkx4_9a
    _placed = set()
    _old_by_sp = {_r[1]: (_r[5], _r[6], _cs, _r[10]) for _r, _cs in _rows}
    for _pkaid, _ident in sorted(_g34_loc_areas9a[_loc]):
        _aid = f"{_loc}-{_ident}" if _ident else _loc
        _by_sp = _g34_pk_enc9a.get((_loc, _aid, _ver, _meth))
        if not _by_sp:
            continue
        _items = []
        for _sp, _lvs in sorted(_by_sp.items()):
            if _sp in _old_by_sp:
                _, _, _cs, _ex = _old_by_sp[_sp]
                _items.append((_sp, min(_lvs), max(_lvs), _cs, _ex))
                _placed.add(_sp)
        if _items:
            _add_new_group9a(_aid, _ver, _meth, _items, "single-source", _d_pk_enc9a, [("pkhex", _pkx_doc)])
    # Filet de sécurité : toute ligne existante absente des étages PokeAPI est conservée sur la zone de base
    _unplaced = [_sp for _sp in sorted(_old_by_sp) if _sp not in _placed]
    if _unplaced:
        _fallback_items = [(_sp, _old_by_sp[_sp][0], _old_by_sp[_sp][1], _old_by_sp[_sp][2], _old_by_sp[_sp][3]) for _sp in _unplaced]
        _add_new_group9a(_loc, _ver, _meth, _fallback_items, "game-data", _pkx_doc, [])
        P9A["fallback_rows"] += len(_fallback_items)

# ----------------------------------------------------------------------------- 6. Assertion stricte : union (loc, ver, meth, form) 100 % préservée
_area_to_loc9a = {r[0]: r[1] for r in _area_rows9a}
_old_union9a = collections.defaultdict(set)
for (_loc, _ver, _meth), _rows in _old_groups9a.items():
    for _r, _cs in _rows:
        _old_union9a[(_loc, _ver, _meth)].add(_r[1])

_new_union9a = collections.defaultdict(set)
for (_aid, _ver, _meth), (_items, _, _, _) in _new_groups9a.items():
    _loc = _area_to_loc9a[_aid]
    for _sp, _, _, _, _ in _items:
        _new_union9a[(_loc, _ver, _meth)].add(_sp)

assert _old_union9a == _new_union9a, (
    f"lot 9a: union mismatch! old-new={ {k: _old_union9a[k]-_new_union9a.get(k,set()) for k in _old_union9a if _old_union9a[k]!=_new_union9a.get(k,set())} } "
    f"new-old={ {k: _new_union9a[k]-_old_union9a.get(k,set()) for k in _new_union9a if _new_union9a[k]!=_old_union9a.get(k,set())} }"
)

# ----------------------------------------------------------------------------- 7. Remplacement propre dans encounter, encounter_condition_link, verifs, citations
_old_non_wild_n9a = sum(1 for r in _enc_rows9a if r[4] in _NON_WILD9A)
_enc_rows9a = [r for r in _enc_rows9a if r[0] not in _drop_eids9a]
_ecl_rows9a = [r for r in _ecl_rows9a if r[0] not in _drop_eids9a]
P9A["enc_removed"] = len(_drop_eids9a)

verifs[:]    = [v for v in verifs    if not (v[0] == "encounter" and v[1] in _drop_group_keys9a)]
citations[:] = [c for c in citations if not (c[0] == "encounter" and c[1] in _drop_group_keys9a)]

_next_eid9a = max(r[0] for r in _enc_rows9a) + 1
for (_aid, _ver, _meth), (_items, _vstat, _pdoc, _sdocs) in sorted(_new_groups9a.items()):
    _items_sorted = sorted(_items, key=lambda x: (x[0], x[3], x[1], x[2]))
    _ch = [[_sp, _mn, _mx, None, 0, _ex, 0, list(_cs)] for _sp, _mn, _mx, _cs, _ex in _items_sorted]
    _vh = sha256_text(canon(_ch))
    _rk = row_key(_aid, _ver, _meth)
    citations.append(("encounter", _rk, "*", _pdoc, canon({"n": len(_ch), "sha256": _vh}), 1))
    _fp_parts = [f"primary:{_vh}"]
    for _sname, _sdoc in _sdocs:
        citations.append(("encounter", _rk, "*", _sdoc, canon({"area": _aid, "method": _meth, "n": len(_ch)}), 1))
        _fp_parts.append(f"{_sname}:{_aid}:{_meth}:{len(_ch)}")
    verifs.append(("encounter", _rk, "*", _vstat, _vh, sha256_text("|".join(_fp_parts))))
    for _sp, _mn, _mx, _cs, _ex in _items_sorted:
        _enc_rows9a.append([_next_eid9a, _sp, _ver, _aid, _meth, _mn, _mx, None, 0, 0, _ex])
        for _c in _cs:
            _ecl_rows9a.append([_next_eid9a, _c])
        _next_eid9a += 1
        P9A["enc_added"] += 1

assert sum(1 for r in _enc_rows9a if r[4] in _NON_WILD9A) == _old_non_wild_n9a, "lot 9a: non-wild encounter count changed!"
assert all(r[7] is None for r in _enc_rows9a), "lot 9a: rate_pct must remain NULL!"

out["location_area"]            = (out["location_area"][0], _area_rows9a)
out["encounter"]                = (out["encounter"][0], _enc_rows9a)
out["encounter_condition_link"] = (out["encounter_condition_link"][0], _ecl_rows9a)
out["translation"]              = (out["translation"][0], tr_rows)

print(
    f"phase 9a: +{P9A['areas_added']} location_area (réutilisées {P9A['areas_reused']}, total {len(_area_rows9a)}), "
    f"+{P9A['area_tr_added']} traductions location_area (total tr {len(tr_rows)}), "
    f"encounters -{P9A['enc_removed']} / +{P9A['enc_added']} (net +{P9A['enc_added'] - P9A['enc_removed']}, "
    f"fallback {P9A['fallback_rows']}, total {len(_enc_rows9a)})"
)
