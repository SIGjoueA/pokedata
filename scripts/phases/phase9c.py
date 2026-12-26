# Lot 9c (Option A Lot 3 — lieux multi-étages Gen 5 et Gen 6 : bw, b2w2, xy, oras) :
#   1. Réutilisation de sous-zones location_area déjà existantes (dont 28 sous-zones Hoenn créées
#      en lot 9a pour ORAS, plus les zones de base dreamyard / giant-chasm / meteor-falls) et ajout
#      des nouvelles sous-zones pour les vrais donjons multi-étages/salles vérifiés (schéma 1.12.0
#      inchangé, 0 migration) :
#      - BW (7 donjons, 100 % couverts sans fallback) : celestial-tower (2f..5f),
#        challengers-cave (1f/b1f/b2f), chargestone-cave (1f/b1f/b2f),
#        dragonspiral-tower (entrance/outside/1f/2f), dreamyard (base/b1f),
#        giant-chasm (outside/base/forest/forest-cave), relic-castle (a/b/c/d).
#      - B2W2 (9 donjons : 6 partagés avec BW + seaside-cave 1f/b1f, strange-house 1f/b1f,
#        relic-passage castelia-sewers-entrance/relic-castle-entrance/pwt-entrance ;
#        2 lignes essaim Hypnomade conservées en fallback sur dreamyard ; hidden-grotto préservé).
#      - XY (1 donjon, 100 % couvert) : terminus-cave (1f/b1f-left/b1f-right/b2f/zygardes-chamber).
#      - ORAS (8 donjons Hoenn, méthode horde uniquement — 100 % couverte) : cave-of-origin,
#        granite-cave, hoenn-victory-road, meteor-falls, mt-pyre, shoal-cave, sky-pillar
#        (tous réutilisés du lot 9a) + scorched-slab (b1f/b2f/b3f nouveaux).
#        Les autres méthodes sauvages ORAS (walk/surf/pêche/rock-smash/dexnav) sont absentes de
#        PokeAPI et non découpées par étage dans PKHeX : elles restent intactes sur la zone de base.
#      - Exclus (zones anonymes unknown-area-* dans PokeAPI, ID unique dans PKHeX) :
#        unova-victory-road (bw), unova-victory-road-2 / reversal-mountain / castelia-sewers (b2w2),
#        frost-cavern / glittering-cave / kalos-victory-road / reflection-cave (xy).
#   2. Ajout des traductions FR / EN / DE (entity_type = 'location_area') depuis PokeAPI
#      location_area_prose.csv, avec correction des libellés FR « zone inconnue » de Grotte Coda,
#      d'« égoûts » -> « égouts » (Chemin Enfoui) et de « Drachenstiege outside » -> « (außen) ».
#   3. Découpage étage par étage des rencontres sauvages depuis PokeAPI (encounters.csv,
#      single-source), union confirmée 100 % par PKHeX (Encounters5 / Encounters6, 0 perte
#      d'espèce/forme/méthode/condition). Les rencontres non sauvages (static, gift, npc-trade,
#      gift-egg, roaming, hidden-grotto), tous les autres jeux, et rate_pct = NULL sont préservés.
#   100 % depuis le cache local. Exécuté par scripts/import_data.py après la phase 9b.

P9C = collections.Counter()

# Documents sources (100 % cache local)
_d_pk_la9c   = pkdoc("location_areas")
_d_pk_lap9c  = pkdoc("location_area_prose")
_d_pk_enc9c  = pkdoc("encounters")
_d_pkx5_9c   = doc("pkhex", f"{PKXREV} · Encounters5 (encounters_5.json)", PKXREV, file_sha(DUMP / "encounters_5.json"))
_d_pkx6_9c   = doc("pkhex", f"{PKXREV} · Encounters6 (encounters_6.json)", PKXREV, file_sha(DUMP / "encounters_6.json"))

# ----------------------------------------------------------------------------- 1. Périmètre & tables PokeAPI
_BW_VERS9C   = {"black", "white"}
_B2W2_VERS9C = {"black-2", "white-2"}
_XY_VERS9C   = {"x", "y"}
_ORAS_VERS9C = {"omega-ruby", "alpha-sapphire"}
_G56_VERS9C  = _BW_VERS9C | _B2W2_VERS9C | _XY_VERS9C | _ORAS_VERS9C
_NON_WILD9C  = {"static", "gift", "npc-trade", "gift-egg", "roaming", "hidden-grotto"}

_BW_LOCS9C = [
    "celestial-tower", "challengers-cave", "chargestone-cave",
    "dragonspiral-tower", "dreamyard", "giant-chasm", "relic-castle",
]
_B2W2_LOCS9C = [
    "celestial-tower", "chargestone-cave", "dragonspiral-tower",
    "dreamyard", "giant-chasm", "relic-castle",
    "relic-passage", "seaside-cave", "strange-house",
]
_XY_LOCS9C = ["terminus-cave"]
_ORAS_LOCS9C = [
    "cave-of-origin", "granite-cave", "hoenn-victory-road", "meteor-falls",
    "mt-pyre", "scorched-slab", "shoal-cave", "sky-pillar",
]

_TARGET_LOCS_BY_VER9C = {}
for _v in _BW_VERS9C:
    _TARGET_LOCS_BY_VER9C[_v] = set(_BW_LOCS9C)
for _v in _B2W2_VERS9C:
    _TARGET_LOCS_BY_VER9C[_v] = set(_B2W2_LOCS9C)
for _v in _XY_VERS9C:
    _TARGET_LOCS_BY_VER9C[_v] = set(_XY_LOCS9C)
for _v in _ORAS_VERS9C:
    _TARGET_LOCS_BY_VER9C[_v] = set(_ORAS_LOCS9C)

_METH_MAP9C = {
    "dark-grass":           "walk",
    "grass-spots":          "walk",
    "cave-spots":           "walk",
    "bridge-spots":         "walk",
    "surf-spots":           "surf",
    "super-rod-spots":      "super-rod",
    "yellow-flowers":       "walk",
    "red-flowers":          "walk",
    "purple-flowers":       "walk",
    "rough-terrain":        "walk",
    "trash-can-ambush":     "ambush",
    "rustling-bush-ambush": "ambush",
    "ceiling-ambush":       "ambush",
    "ground-ambush":        "ambush",
    "sky-ambush":           "ambush",
}

_pk_areas9c = {int(r["id"]): (int(r["location_id"]), r["identifier"]) for r in pcsv("location_areas")}
_pk_vers9c  = {int(r["id"]): r["identifier"] for r in pcsv("versions")}
_pk_slots9c = {int(r["id"]): int(r["encounter_method_id"]) for r in pcsv("encounter_slots")}
_pk_meths9c = {int(r["id"]): r["identifier"] for r in pcsv("encounter_methods")}
_pk_pkm9c   = {int(r["id"]): str(int(r["species_id"])) for r in pcsv("pokemon")}
_pd_pk9c    = {r[2]: r[0] for r in out["location"][1] if r[2] is not None}

_pk_lang_map9c = {r["id"]: PK_LANG.get(r["identifier"]) for r in pcsv("languages") if PK_LANG.get(r["identifier"])}
_pk_lap9c = collections.defaultdict(dict)
for _r in pcsv("location_area_prose"):
    _lg = _pk_lang_map9c.get(_r["local_language_id"])
    if _lg in ("fr", "en", "de"):
        _pk_lap9c[int(_r["location_area_id"])][_lg] = _r["name"]

# Corrections de libellés PokeAPI (Grotte Coda FR « zone inconnue » -> étages alignés sur lot 9a)
_PROSE_OVERRIDE9C = {
    754: {"fr": "Grotte Coda (RdC)",                "en": "Terminus Cave (1F)",                "de": "Omega-Höhle (EG)"},
    755: {"fr": "Grotte Coda (1er s-sol gauche)",   "en": "Terminus Cave (B1F left)",          "de": "Omega-Höhle (1.UG links)"},
    756: {"fr": "Grotte Coda (1er s-sol droite)",   "en": "Terminus Cave (B1F right)",         "de": "Omega-Höhle (1.UG rechts)"},
    757: {"fr": "Grotte Coda (2e s-sol)",           "en": "Terminus Cave (B2F)",               "de": "Omega-Höhle (2.UG)"},
    758: {"fr": "Grotte Coda (chambre de Zygarde)", "en": "Terminus Cave (Zygarde's Chamber)", "de": "Omega-Höhle (Zygarde's Raum)"},
}
_FR_FIX9C = {
    "Chemin Enfoui (entrée des égoûts de Volucité)": "Chemin Enfoui (entrée des égouts de Volucité)",
}
_DE_FIX9C = {
    "Drachenstiege outside": "Drachenstiege (außen)",
}

# Collecte des rencontres PokeAPI pour les donjons cibles Gen 5-6
_g56_loc_areas9c = collections.defaultdict(set)  # pd_loc -> set((pk_aid, ident))
_g56_pk_enc9c = collections.defaultdict(lambda: collections.defaultdict(list))  # (pd_loc, aid, ver, meth) -> sp -> [levels]

for _r in pcsv("encounters"):
    _v = _pk_vers9c[int(_r["version_id"])]
    if _v not in _G56_VERS9C:
        continue
    _m_raw = _pk_meths9c[_pk_slots9c[int(_r["encounter_slot_id"])]]
    if _m_raw in ("gift", "gift-egg", "only-one", "static", "npc-trade", "hidden-grotto"):
        continue
    _meth = _METH_MAP9C.get(_m_raw, _m_raw)
    if _v in _ORAS_VERS9C and _meth != "horde":
        continue
    _pk_aid = int(_r["location_area_id"])
    _pk_lid, _ident = _pk_areas9c[_pk_aid]
    _pd_loc = _pd_pk9c.get(_pk_lid)
    if not _pd_loc or _pd_loc not in _TARGET_LOCS_BY_VER9C[_v]:
        continue
    _g56_loc_areas9c[_pd_loc].add((_pk_aid, _ident))
    _aid = f"{_pd_loc}-{_ident}" if _ident else _pd_loc
    _sp = _pk_pkm9c[int(_r["pokemon_id"])]
    _lo, _hi = int(_r["min_level"]), int(_r["max_level"])
    _g56_pk_enc9c[(_pd_loc, _aid, _v, _meth)][_sp].extend([_lo, _hi])

# ----------------------------------------------------------------------------- 2. Enregistrement des nouvelles sous-zones location_area + traductions
_area_rows9c = list(out["location_area"][1])
_enc_rows9c  = list(out["encounter"][1])
_ecl_rows9c  = list(out["encounter_condition_link"][1])

_have_areas9c = {r[0] for r in _area_rows9c}
_have_locs9c  = {r[0] for r in out["location"][1]}
_existing_la_tr9c = {(r[1], r[3], r[4]) for r in tr_rows if r[0] == "location_area" and r[2] == "name"}

def _register_area9c(loc, suf, pk_aid):
    aid = f"{loc}-{suf}" if suf else loc
    if aid in _have_areas9c:
        P9C["areas_reused"] += 1
        return aid
    assert loc in _have_locs9c, f"lot 9c: unknown location {loc}"
    _area_rows9c.append([aid, loc, pk_aid])
    _have_areas9c.add(aid)
    _rk = row_key(aid)
    _vh = sha256_text(canon({"id": aid, "location": loc, "pokeapi_id": pk_aid}))
    citations.append(("location_area", _rk, "*", _d_pk_la9c, canon({"id": aid, "location": loc, "pokeapi_id": pk_aid}), 1))
    verifs.append(("location_area", _rk, "*", "single-source", _vh, sha256_text(f"pokeapi:{aid}:{pk_aid}")))
    P9C["areas_added"] += 1

    _prose = _PROSE_OVERRIDE9C.get(pk_aid) or _pk_lap9c.get(pk_aid, {})
    assert "fr" in _prose and "en" in _prose and "de" in _prose, f"lot 9c: missing fr/en/de prose for {aid} (pk_aid={pk_aid})"
    for _lang in sorted(_prose):
        _txt = _prose[_lang]
        if _lang == "fr" and _txt in _FR_FIX9C:
            _txt = _FR_FIX9C[_txt]
        elif _lang == "de" and _txt in _DE_FIX9C:
            _txt = _DE_FIX9C[_txt]
        assert (aid, _lang, None) not in _existing_la_tr9c, f"lot 9c: dup location_area tr {aid} {_lang}"
        tr_rows.append(["location_area", aid, "name", _lang, None, None, _txt, 0])
        _existing_la_tr9c.add((aid, _lang, None))
        _trk = row_key("location_area", aid, "name", _lang, None, None)
        citations.append(("translation", _trk, "text", _d_pk_lap9c, _txt, 1))
        verifs.append(("translation", _trk, "text", "single-source", sha256_text(_txt), sha256_text(f"pokeapi:{_txt}")))
        P9C["area_tr_added"] += 1
    return aid

for _loc in sorted(_g56_loc_areas9c):
    for _pkaid, _ident in sorted(_g56_loc_areas9c[_loc]):
        _register_area9c(_loc, _ident, _pkaid)

# ----------------------------------------------------------------------------- 3. Index des groupes sauvages existants à remplacer
_conds_by_eid9c = collections.defaultdict(list)
for _r in _ecl_rows9c:
    _conds_by_eid9c[_r[0]].append(_r[1])

_old_groups9c = collections.defaultdict(list)  # (loc, ver, meth) -> [(row, tuple(sorted(conds)))]
_drop_eids9c = set()
_drop_group_keys9c = set()

for _r in _enc_rows9c:
    _eid, _fid, _ver, _aid, _meth = _r[0], _r[1], _r[2], _r[3], _r[4]
    if _ver not in _G56_VERS9C:
        continue
    if _meth in _NON_WILD9C:
        continue
    if _ver in _ORAS_VERS9C and _meth != "horde":
        continue
    if _aid in _TARGET_LOCS_BY_VER9C[_ver]:
        _old_groups9c[(_aid, _ver, _meth)].append((_r, tuple(sorted(_conds_by_eid9c.get(_eid, ())))))
        _drop_eids9c.add(_eid)
        _drop_group_keys9c.add(row_key(_aid, _ver, _meth))

# ----------------------------------------------------------------------------- 4. Découpage Gen 5 & Gen 6 (PokeAPI single-source, union confirmée PKHeX)
_new_groups9c = {}  # (aid, ver, meth) -> (items, verif_status, primary_doc, secondary_docs)

def _add_new_group9c(aid, ver, meth, items, verif_status, pdoc, sdocs):
    assert aid in _have_areas9c, f"lot 9c: unknown area {aid}"
    assert (aid, ver, meth) not in _new_groups9c, f"lot 9c: dup group {(aid, ver, meth)}"
    _new_groups9c[(aid, ver, meth)] = (items, verif_status, pdoc, sdocs)

for (_loc, _ver, _meth), _rows in sorted(_old_groups9c.items()):
    _pkx_doc = _d_pkx5_9c if _ver in (_BW_VERS9C | _B2W2_VERS9C) else _d_pkx6_9c
    _placed = set()
    _old_by_fid = {_r[1]: (_r[5], _r[6], _cs, _r[10]) for _r, _cs in _rows}
    _old_fids_by_sp = collections.defaultdict(list)
    for _r, _cs in _rows:
        _old_fids_by_sp[_r[1].split("-")[0]].append((_r[1], _cs, _r[10]))

    for _pkaid, _ident in sorted(_g56_loc_areas9c[_loc]):
        _aid = f"{_loc}-{_ident}" if _ident else _loc
        _by_sp = _g56_pk_enc9c.get((_loc, _aid, _ver, _meth))
        if not _by_sp:
            continue
        _items = []
        for _sp, _lvs in sorted(_by_sp.items()):
            for _fid, _cs, _ex in _old_fids_by_sp.get(_sp, ()):
                _items.append((_fid, min(_lvs), max(_lvs), _cs, _ex))
                _placed.add(_fid)
        if _items:
            _add_new_group9c(_aid, _ver, _meth, _items, "single-source", _d_pk_enc9c, [("pkhex", _pkx_doc)])

    # Filet de sécurité : toute ligne existante absente des étages PokeAPI reste sur la zone de base
    _unplaced = [_fid for _fid in sorted(_old_by_fid) if _fid not in _placed]
    if _unplaced:
        _fallback_items = [(_fid, _old_by_fid[_fid][0], _old_by_fid[_fid][1], _old_by_fid[_fid][2], _old_by_fid[_fid][3]) for _fid in _unplaced]
        if (_loc, _ver, _meth) in _new_groups9c:
            _prev_items, _vst, _pd, _sd = _new_groups9c[(_loc, _ver, _meth)]
            _new_groups9c[(_loc, _ver, _meth)] = (_prev_items + _fallback_items, _vst, _pd, _sd)
        else:
            _add_new_group9c(_loc, _ver, _meth, _fallback_items, "game-data", _pkx_doc, [])
        P9C["fallback_rows"] += len(_fallback_items)

# ----------------------------------------------------------------------------- 5. Assertion stricte : union (loc, ver, meth, form) 100 % préservée
_area_to_loc9c = {r[0]: r[1] for r in _area_rows9c}
_old_union9c = collections.defaultdict(set)
for (_loc, _ver, _meth), _rows in _old_groups9c.items():
    for _r, _cs in _rows:
        _old_union9c[(_loc, _ver, _meth)].add(_r[1])

_new_union9c = collections.defaultdict(set)
for (_aid, _ver, _meth), (_items, _, _, _) in _new_groups9c.items():
    _loc = _area_to_loc9c[_aid]
    for _fid, _, _, _, _ in _items:
        _new_union9c[(_loc, _ver, _meth)].add(_fid)

assert _old_union9c == _new_union9c, (
    f"lot 9c: union mismatch! old-new={ {k: _old_union9c[k]-_new_union9c.get(k,set()) for k in _old_union9c if _old_union9c[k]!=_new_union9c.get(k,set())} } "
    f"new-old={ {k: _new_union9c[k]-_old_union9c.get(k,set()) for k in _new_union9c if _new_union9c[k]!=_old_union9c.get(k,set())} }"
)

# ----------------------------------------------------------------------------- 6. Remplacement propre dans encounter, encounter_condition_link, verifs, citations
_old_non_wild_n9c = sum(1 for r in _enc_rows9c if r[4] in _NON_WILD9C)
_enc_rows9c = [r for r in _enc_rows9c if r[0] not in _drop_eids9c]
_ecl_rows9c = [r for r in _ecl_rows9c if r[0] not in _drop_eids9c]
P9C["enc_removed"] = len(_drop_eids9c)

verifs[:]    = [v for v in verifs    if not (v[0] == "encounter" and v[1] in _drop_group_keys9c)]
citations[:] = [c for c in citations if not (c[0] == "encounter" and c[1] in _drop_group_keys9c)]

_next_eid9c = max(r[0] for r in _enc_rows9c) + 1
for (_aid, _ver, _meth), (_items, _vstat, _pdoc, _sdocs) in sorted(_new_groups9c.items()):
    _items_sorted = sorted(_items, key=lambda x: (x[0], x[3], x[1], x[2]))
    _ch = [[_fid, _mn, _mx, None, 0, _ex, 0, list(_cs)] for _fid, _mn, _mx, _cs, _ex in _items_sorted]
    _vh = sha256_text(canon(_ch))
    _rk = row_key(_aid, _ver, _meth)
    citations.append(("encounter", _rk, "*", _pdoc, canon({"n": len(_ch), "sha256": _vh}), 1))
    _fp_parts = [f"primary:{_vh}"]
    for _sname, _sdoc in _sdocs:
        citations.append(("encounter", _rk, "*", _sdoc, canon({"area": _aid, "method": _meth, "n": len(_ch)}), 1))
        _fp_parts.append(f"{_sname}:{_aid}:{_meth}:{len(_ch)}")
    verifs.append(("encounter", _rk, "*", _vstat, _vh, sha256_text("|".join(_fp_parts))))
    for _fid, _mn, _mx, _cs, _ex in _items_sorted:
        _enc_rows9c.append([_next_eid9c, _fid, _ver, _aid, _meth, _mn, _mx, None, 0, 0, _ex])
        for _c in _cs:
            _ecl_rows9c.append([_next_eid9c, _c])
        _next_eid9c += 1
        P9C["enc_added"] += 1

assert sum(1 for r in _enc_rows9c if r[4] in _NON_WILD9C) == _old_non_wild_n9c, "lot 9c: non-wild encounter count changed!"
assert all(r[7] is None for r in _enc_rows9c), "lot 9c: rate_pct must remain NULL!"

out["location_area"]            = (out["location_area"][0], _area_rows9c)
out["encounter"]                = (out["encounter"][0], _enc_rows9c)
out["encounter_condition_link"] = (out["encounter_condition_link"][0], _ecl_rows9c)
out["translation"]              = (out["translation"][0], tr_rows)

print(
    f"phase 9c: +{P9C['areas_added']} location_area (réutilisées {P9C['areas_reused']}, total {len(_area_rows9c)}), "
    f"+{P9C['area_tr_added']} traductions location_area (total tr {len(tr_rows)}), "
    f"encounters -{P9C['enc_removed']} / +{P9C['enc_added']} (net +{P9C['enc_added'] - P9C['enc_removed']}, "
    f"fallback {P9C['fallback_rows']}, total {len(_enc_rows9c)})"
)
