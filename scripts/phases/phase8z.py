# Lot 8z (Option A Lot 1 — lieux multi-étages Gen 1 et Gen 2 : rb, y, gs, c) :
#   1. Ajout de 58 sous-zones location_area (899 -> 957, schéma 1.12.0 inchangé) couvrant les
#      16 vrais donjons multi-étages de Gen 1 (7 donjons) et Gen 2 (10 donjons, dont Grotte commun) :
#      - Gen 1 (rb, y) : mt-moon (3), rock-tunnel (2), pokemon-tower (5), seafoam-islands (5),
#        pokemon-mansion (4), kanto-victory-road-2 (3), cerulean-cave (3)
#      - Gen 2 (gs, c) : sprout-tower (2), bell-tower (8), burned-tower (2), union-cave (3),
#        slowpoke-well (2), mt-mortar (4), ice-path (4), whirl-islands (4), mt-silver-cave (4),
#        rock-tunnel (2, partagé)
#   2. Ajout de 174 traductions (entity_type = 'location_area', FR / EN / DE) depuis PokeAPI
#      location_area_prose.csv (0 sous-zone sans FR ni EN, convention FR RdC / 1er ét. / sous-sol).
#   3. Découpage étage par étage des rencontres sauvages de ces 16 donjons dans rb, y, gs, c
#      à partir des désassemblages pret locaux (pokered, pokegold, pokecrystal, rang 1) recoupés
#      avec PokeAPI (et PokeAPI + PKHeX pour y). Les rencontres non sauvages (static, gift, etc.),
#      tous les autres jeux, et rate_pct = NULL sont strictement préservés.
#   100 % depuis le cache local. Exécuté par scripts/import_data.py après la phase 8y.

P8Z = collections.Counter()

_POK20_8Z = pathlib.Path("/workspace/pokedata-plan/pok20")
_PR_DIR8Z = _POK20_8Z / "pokered" / "data" / "wild"
_PG_DIR8Z = _POK20_8Z / "pokegold" / "data" / "wild"
_PC_DIR8Z = _POK20_8Z / "pokecrystal" / "data" / "wild"
_PC_MAPS8Z = _POK20_8Z / "pokecrystal" / "data" / "maps" / "maps.asm"

_PR_REV8Z = "1982c0c7c5fee5ce28c6e3406cca1f4dc6b2b9c7"
_PG_REV8Z = "5141f8d2348550609e7a9d181fb4c82007254805"
_PC_REV8Z = "96e5274b540c3b7f82be6622c18b6c419ea81f72"

# Documents sources (100 % cache local)
_d_pk_la8z   = pkdoc("location_areas")
_d_pk_lap8z  = pkdoc("location_area_prose")
_d_pk_enc8z  = pkdoc("encounters")
_d_pkx1_8z   = doc("pkhex", f"{PKXREV} · Encounters1 (encounters_1.json)", PKXREV, file_sha(DUMP / "encounters_1.json"))
_d_pr_sr8z   = doc("pokered", f"https://github.com/pret/pokered/blob/{_PR_REV8Z}/data/wild/super_rod.asm (commit {_PR_REV8Z[:10]})", _PR_REV8Z, file_sha(_PR_DIR8Z / "super_rod.asm"))
_d_pg_jg8z   = doc("pokegold", f"https://github.com/pret/pokegold/blob/{_PG_REV8Z}/data/wild/johto_grass.asm (commit {_PG_REV8Z[:10]})", _PG_REV8Z, file_sha(_PG_DIR8Z / "johto_grass.asm"))
_d_pg_jw8z   = doc("pokegold", f"https://github.com/pret/pokegold/blob/{_PG_REV8Z}/data/wild/johto_water.asm (commit {_PG_REV8Z[:10]})", _PG_REV8Z, file_sha(_PG_DIR8Z / "johto_water.asm"))
_d_pg_kg8z   = doc("pokegold", f"https://github.com/pret/pokegold/blob/{_PG_REV8Z}/data/wild/kanto_grass.asm (commit {_PG_REV8Z[:10]})", _PG_REV8Z, file_sha(_PG_DIR8Z / "kanto_grass.asm"))
_d_pc_jg8z   = doc("pokecrystal", f"https://github.com/pret/pokecrystal/blob/{_PC_REV8Z}/data/wild/johto_grass.asm (commit {_PC_REV8Z[:10]})", _PC_REV8Z, file_sha(_PC_DIR8Z / "johto_grass.asm"))
_d_pc_jw8z   = doc("pokecrystal", f"https://github.com/pret/pokecrystal/blob/{_PC_REV8Z}/data/wild/johto_water.asm (commit {_PC_REV8Z[:10]})", _PC_REV8Z, file_sha(_PC_DIR8Z / "johto_water.asm"))
_d_pc_kg8z   = doc("pokecrystal", f"https://github.com/pret/pokecrystal/blob/{_PC_REV8Z}/data/wild/kanto_grass.asm (commit {_PC_REV8Z[:10]})", _PC_REV8Z, file_sha(_PC_DIR8Z / "kanto_grass.asm"))
_d_pc_maps8z = doc("pokecrystal", f"https://github.com/pret/pokecrystal/blob/{_PC_REV8Z}/data/maps/maps.asm (commit {_PC_REV8Z[:10]})", _PC_REV8Z, file_sha(_PC_MAPS8Z))
_d_pc_fish8z = doc("pokecrystal", f"https://github.com/pret/pokecrystal/blob/{_PC_REV8Z}/data/wild/fish.asm (commit {_PC_REV8Z[:10]})", _PC_REV8Z, file_sha(_PC_DIR8Z / "fish.asm"))
_d_pc_tm8z   = doc("pokecrystal", f"https://github.com/pret/pokecrystal/blob/{_PC_REV8Z}/data/wild/treemon_maps.asm (commit {_PC_REV8Z[:10]})", _PC_REV8Z, file_sha(_PC_DIR8Z / "treemon_maps.asm"))

# ----------------------------------------------------------------------------- 1. Définition des 58 sous-zones
# (location_id, suffix, pokeapi_area_id, pret_doc_for_area)
_G1_MAP_SPECS8Z = {
    "mt-moon":              [("1f", 290, "MtMoon1F"), ("b1f", 326, "MtMoonB1F"), ("b2f", 327, "MtMoonB2F")],
    "rock-tunnel":          [("1f", 292, "RockTunnel1F"), ("b1f", 293, "RockTunnelB1F")],
    "pokemon-tower":        [("3f", 336, "PokemonTower3F"), ("4f", 337, "PokemonTower4F"), ("5f", 338, "PokemonTower5F"), ("6f", 339, "PokemonTower6F"), ("7f", 340, "PokemonTower7F")],
    "seafoam-islands":      [("1f", 258, "SeafoamIslands1F"), ("b1f", 259, "SeafoamIslandsB1F"), ("b2f", 260, "SeafoamIslandsB2F"), ("b3f", 261, "SeafoamIslandsB3F"), ("b4f", 262, "SeafoamIslandsB4F")],
    "pokemon-mansion":      [("1f", 341, "PokemonMansion1F"), ("2f", 342, "PokemonMansion2F"), ("3f", 343, "PokemonMansion3F"), ("b1f", 344, "PokemonMansionB1F")],
    "kanto-victory-road-2": [("1f", 331, "VictoryRoad1F"), ("2f", 332, "VictoryRoad2F"), ("3f", 333, "VictoryRoad3F")],
    "cerulean-cave":        [("1f", 323, "CeruleanCave1F"), ("2f", 324, "CeruleanCave2F"), ("b1f", 325, "CeruleanCaveB1F")],
}

_G2_MAP_SPECS8Z = {
    "sprout-tower":  [("2f", 190, ["SPROUT_TOWER_2F"]), ("3f", 191, ["SPROUT_TOWER_3F"])],
    "bell-tower":    [(f"{i}f", 212 + i, [f"TIN_TOWER_{i}F"]) for i in range(2, 10)],
    "burned-tower":  [("1f", 212, ["BURNED_TOWER_1F"]), ("b1f", 213, ["BURNED_TOWER_B1F"])],
    "union-cave":    [("1f", 198, ["UNION_CAVE_1F"]), ("b1f", 199, ["UNION_CAVE_B1F"]), ("b2f", 200, ["UNION_CAVE_B2F"])],
    "slowpoke-well": [("1f", 202, ["SLOWPOKE_WELL_B1F"]), ("b1f", 203, ["SLOWPOKE_WELL_B2F"])],
    "mt-mortar":     [("1f", 237, ["MOUNT_MORTAR_1F_OUTSIDE"]), ("lower-cave", 238, ["MOUNT_MORTAR_1F_INSIDE"]),
                      ("upper-cave", 239, ["MOUNT_MORTAR_2F_INSIDE"]), ("b1f", 240, ["MOUNT_MORTAR_B1F"])],
    "ice-path":      [("1f", 244, ["ICE_PATH_1F"]), ("b1f", 245, ["ICE_PATH_B1F"]),
                      ("b2f", 246, ["ICE_PATH_B2F_MAHOGANY_SIDE", "ICE_PATH_B2F_BLACKTHORN_SIDE"]), ("b3f", 247, ["ICE_PATH_B3F"])],
    "whirl-islands": [("1f", 227, ["WHIRL_ISLAND_NW", "WHIRL_ISLAND_NE", "WHIRL_ISLAND_SW", "WHIRL_ISLAND_CAVE", "WHIRL_ISLAND_SE"]),
                      ("b1f", 228, ["WHIRL_ISLAND_B1F"]), ("b2f", 230, ["WHIRL_ISLAND_B2F"]), ("b3f", 232, ["WHIRL_ISLAND_LUGIA_CHAMBER"])],
    "mt-silver-cave":[("outside", 269, ["SILVER_CAVE_OUTSIDE"]), ("1f", 270, ["SILVER_CAVE_ROOM_1"]),
                      ("2f", 263, ["SILVER_CAVE_ROOM_2", "SILVER_CAVE_ITEM_ROOMS"]), ("top", 273, ["SILVER_CAVE_ROOM_3"])],
    "rock-tunnel":   [("1f", 292, ["ROCK_TUNNEL_1F"]), ("b1f", 293, ["ROCK_TUNNEL_B1F"])],
}

# Document pokered par carte de donjon (hachage individuel de chaque fichier .asm)
_pr_map_docs8z = {}
for _loc, _fls in _G1_MAP_SPECS8Z.items():
    for _suf, _pkaid, _fn in _fls:
        _fp = _PR_DIR8Z / "maps" / f"{_fn}.asm"
        _pr_map_docs8z[_fn] = doc("pokered", f"https://github.com/pret/pokered/blob/{_PR_REV8Z}/data/wild/maps/{_fn}.asm (commit {_PR_REV8Z[:10]})", _PR_REV8Z, file_sha(_fp))

# Prose PokeAPI pour les location_area
_pk_lang_map8z = {r["id"]: PK_LANG.get(r["identifier"]) for r in pcsv("languages") if PK_LANG.get(r["identifier"])}
_pk_lap8z = collections.defaultdict(dict)
for _r in pcsv("location_area_prose"):
    _lg = _pk_lang_map8z.get(_r["local_language_id"])
    if _lg:
        _pk_lap8z[int(_r["location_area_id"])][_lg] = _r["name"]

_FR_FIX8Z = {
    "Mon Argenté (sommet)": "Mont Argenté (sommet)",
}

# Tables mutables en cours de phase
_area_rows8z = list(out["location_area"][1])
_enc_rows8z  = list(out["encounter"][1])
_ecl_rows8z  = list(out["encounter_condition_link"][1])

_have_areas8z = {r[0] for r in _area_rows8z}
_have_locs8z  = {r[0] for r in out["location"][1]}
_existing_la_tr8z = {(r[1], r[3], r[4]) for r in tr_rows if r[0] == "location_area" and r[2] == "name"}

def _register_area8z(loc, suf, pk_aid, pret_doc):
    aid = f"{loc}-{suf}"
    if aid in _have_areas8z:
        return aid
    assert loc in _have_locs8z, f"lot 8z: unknown location {loc}"
    _area_rows8z.append([aid, loc, pk_aid])
    _have_areas8z.add(aid)
    _rk = row_key(aid)
    _vh = sha256_text(canon({"id": aid, "location": loc, "pokeapi_id": pk_aid}))
    _obs_h = sha256_text(f"pret:{aid}|pokeapi:{pk_aid}")
    citations.append(("location_area", _rk, "*", pret_doc, canon({"id": aid, "location": loc}), 1))
    citations.append(("location_area", _rk, "*", _d_pk_la8z, canon({"id": aid, "pokeapi_id": pk_aid}), 1))
    verifs.append(("location_area", _rk, "*", "game-data", _vh, _obs_h))
    P8Z["areas_added"] += 1

    _prose = _pk_lap8z.get(pk_aid, {})
    assert "fr" in _prose and "en" in _prose, f"lot 8z: missing fr/en prose for {aid} (pk_aid={pk_aid})"
    for _lang in sorted(_prose):
        _txt = _prose[_lang]
        if _lang == "fr" and _txt in _FR_FIX8Z:
            _txt = _FR_FIX8Z[_txt]
        assert (aid, _lang, None) not in _existing_la_tr8z, f"lot 8z: dup location_area tr {aid} {_lang}"
        tr_rows.append(["location_area", aid, "name", _lang, None, None, _txt, 0])
        _existing_la_tr8z.add((aid, _lang, None))
        _trk = row_key("location_area", aid, "name", _lang, None, None)
        citations.append(("translation", _trk, "text", _d_pk_lap8z, _txt, 1))
        verifs.append(("translation", _trk, "text", "single-source", sha256_text(_txt), sha256_text(f"pokeapi:{_txt}")))
        P8Z["area_tr_added"] += 1
    return aid

for _loc, _fls in _G1_MAP_SPECS8Z.items():
    for _suf, _pkaid, _fn in _fls:
        _register_area8z(_loc, _suf, _pkaid, _pr_map_docs8z[_fn])

for _loc, _fls in _G2_MAP_SPECS8Z.items():
    _pdoc = _d_pc_kg8z if _loc == "rock-tunnel" else _d_pc_jg8z
    for _suf, _pkaid, _mns in _fls:
        _register_area8z(_loc, _suf, _pkaid, _pdoc)

assert P8Z["areas_added"] == 58, f"lot 8z: expected 58 new areas, got {P8Z['areas_added']}"

# ----------------------------------------------------------------------------- 2. Parseurs pret (pokered, pokegold, pokecrystal)
_sp_slug8z = {}
for _r in out["species"][1]:
    _sp_slug8z[re.sub(r"[^A-Z0-9]", "", _r[1].upper())] = str(_r[0])
_sp_slug8z.update({
    "NIDORAN_F": "29", "NIDORAN_M": "32", "FARFETCH_D": "83", "MR__MIME": "122", "HO_OH": "250",
})
def _sp_id8z(name):
    if name in _sp_slug8z:
        return _sp_slug8z[name]
    k = re.sub(r"[^A-Z0-9]", "", name.upper())
    assert k in _sp_slug8z, f"lot 8z: unknown species {name!r}"
    return _sp_slug8z[k]

def _parse_pokered_map8z(path, ver_flag):
    stack = [True]
    mode = None
    grass, water = [], []
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.split(";")[0].strip()
        if not s:
            continue
        if s.startswith("IF DEF("):
            sym = s[7:s.index(")")]
            stack.append(stack[-1] and (sym == ver_flag))
            continue
        if s.startswith("ELIF DEF("):
            sym = s[9:s.index(")")]
            parent = stack[-2] if len(stack) >= 2 else True
            stack[-1] = parent and (sym == ver_flag)
            continue
        if s == "ELSE":
            parent = stack[-2] if len(stack) >= 2 else True
            stack[-1] = parent and (not stack[-1])
            continue
        if s == "ENDC":
            stack.pop()
            continue
        if not stack[-1]:
            continue
        if s.startswith("def_grass_wildmons"):
            mode = "grass"; continue
        if s.startswith("def_water_wildmons"):
            mode = "water"; continue
        if s.startswith("end_grass_wildmons") or s.startswith("end_water_wildmons"):
            mode = None; continue
        m = re.match(r"^db\s+(\d+),\s*([A-Z0-9_]+)$", s)
        if m and mode:
            (grass if mode == "grass" else water).append((_sp_id8z(m.group(2)), int(m.group(1))))
    return grass, water

def _parse_g2_wild8z(path, ver_flag=None, is_water=False):
    res = {}
    stack = [True]
    cur = None
    slots = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.split(";")[0].strip()
        if not s:
            continue
        if s.startswith("if DEF(") or s.startswith("IF DEF("):
            sym = s[7:s.index(")")]
            stack.append(stack[-1] and (sym == ver_flag))
            continue
        if s.startswith("elif DEF(") or s.startswith("ELIF DEF("):
            sym = s[9:s.index(")")]
            parent = stack[-2] if len(stack) >= 2 else True
            stack[-1] = parent and (sym == ver_flag)
            continue
        if s in ("else", "ELSE"):
            parent = stack[-2] if len(stack) >= 2 else True
            stack[-1] = parent and (not stack[-1])
            continue
        if s in ("endc", "ENDC"):
            stack.pop(); continue
        if not stack[-1]:
            continue
        m = re.match(r"^def_(?:grass|water)_wildmons\s+([A-Z0-9_]+)$", s)
        if m:
            cur = m.group(1); slots = []; continue
        if s.startswith("end_grass_wildmons") or s.startswith("end_water_wildmons"):
            if cur:
                if is_water:
                    res[cur] = slots
                else:
                    assert len(slots) == 21, f"lot 8z: {path} {cur}: expected 21 slots, got {len(slots)}"
                    res[cur] = {"time-morning": slots[0:7], "time-day": slots[7:14], "time-night": slots[14:21]}
            cur = None; continue
        m = re.match(r"^db\s+(\d+),\s*([A-Z0-9_]+)$", s)
        if m and cur:
            slots.append((_sp_id8z(m.group(2)), int(m.group(1))))
    return res

def _collapse_g2_walk8z(mnames, grass_dict):
    # Aggregate slots across sub-maps belonging to the same floor (e.g. Whirl Islands 1F, Ice Path B2F, Silver Cave 2F+ItemRooms)
    by_sp_t = collections.defaultdict(lambda: collections.defaultdict(list))
    for mn in mnames:
        if mn not in grass_dict:
            continue
        for t, lst in grass_dict[mn].items():
            for sp, lvl in lst:
                by_sp_t[sp][t].append(lvl)
    rows = []
    for sp in sorted(by_sp_t):
        td = {t: (min(ls), max(ls)) for t, ls in by_sp_t[sp].items()}
        if len(td) == 3 and len(set(td.values())) == 1:
            mn_l, mx_l = next(iter(td.values()))
            rows.append((sp, mn_l, mx_l, ()))
        else:
            for t in ("time-morning", "time-day", "time-night"):
                if t in td:
                    rows.append((sp, td[t][0], td[t][1], (t,)))
    return rows

def _collapse_water8z(mnames, water_dict):
    by_sp = collections.defaultdict(list)
    for mn in mnames:
        for sp, lvl in water_dict.get(mn, []):
            by_sp[sp].append(lvl)
    return [(sp, min(ls), max(ls), ()) for sp, ls in sorted(by_sp.items())]

# ----------------------------------------------------------------------------- 3. Index des anciennes rencontres sauvages à découper
_NON_WILD8Z = {"static", "gift", "npc-trade", "gift-egg", "roaming"}
_G1_VERS8Z = {"red", "blue", "red-japan", "green-japan", "yellow"}
_G2_VERS8Z = {"gold", "silver", "crystal"}

_old_conds8z = collections.defaultdict(list)
for _eid, _cid in _ecl_rows8z:
    _old_conds8z[_eid].append(_cid)

# Old wild rows grouped by (loc, ver, method)
_old_groups8z = collections.defaultdict(list)
_drop_eids8z = set()
_drop_group_keys8z = set()

for _r in _enc_rows8z:
    _eid, _fid, _ver, _aid, _meth = _r[0], _r[1], _r[2], _r[3], _r[4]
    if _meth in _NON_WILD8Z:
        continue
    if (_ver in _G1_VERS8Z and _aid in _G1_MAP_SPECS8Z) or (_ver in _G2_VERS8Z and _aid in _G2_MAP_SPECS8Z):
        _old_groups8z[(_aid, _ver, _meth)].append((_r, tuple(sorted(_old_conds8z[_eid]))))
        _drop_eids8z.add(_eid)
        _drop_group_keys8z.add(row_key(_aid, _ver, _meth))

# Prepare new encounter groups: (area_id, ver, method) -> (rows_list, primary_doc, secondary_docs)
# where rows_list is list of (form_id, min_level, max_level, conds_tuple, extra_str_or_None)
_new_groups8z = {}

def _add_new_group8z(aid, ver, meth, items, pdoc, sdocs):
    assert (aid, ver, meth) not in _new_groups8z, f"lot 8z: dup group {(aid, ver, meth)}"
    _new_groups8z[(aid, ver, meth)] = (items, pdoc, sdocs)

# 3a. Gen 1 rb (red, red-japan, blue, green-japan) — pokered
_RB_FISH_FLOORS8Z = {
    "seafoam-islands": ["b3f", "b4f"],
    "cerulean-cave":   ["1f", "b1f"],
}
for _loc, _fls in _G1_MAP_SPECS8Z.items():
    for _ver, _flag in (("red", "_RED"), ("red-japan", "_RED"), ("blue", "_BLUE"), ("green-japan", "_BLUE")):
        if (_loc, _ver, "walk") in _old_groups8z:
            for _suf, _pkaid, _fn in _fls:
                _g, _w = _parse_pokered_map8z(_PR_DIR8Z / "maps" / f"{_fn}.asm", _flag)
                _by_sp = collections.defaultdict(list)
                for _sp, _lv in _g:
                    _by_sp[_sp].append(_lv)
                _items = [(_sp, min(_ls), max(_ls), (), None) for _sp, _ls in sorted(_by_sp.items())]
                if _items:
                    _add_new_group8z(f"{_loc}-{_suf}", _ver, "walk", _items, _pr_map_docs8z[_fn], [("pokeapi", _d_pk_enc8z)])
        for _rm in ("old-rod", "good-rod", "super-rod"):
            if (_loc, _ver, _rm) in _old_groups8z:
                _old_items = [(_r[1], _r[5], _r[6], _cs, None) for _r, _cs in _old_groups8z[(_loc, _ver, _rm)]]
                for _suf in _RB_FISH_FLOORS8Z[_loc]:
                    _add_new_group8z(f"{_loc}-{_suf}", _ver, _rm, _old_items, _d_pr_sr8z, [("pokeapi", _d_pk_enc8z)])

# 3b. Gen 1 y (yellow) — PokeAPI floor split corroborated against PKHeX-verified DB set
_pk_areas8z = {int(r["id"]): (int(r["location_id"]), r["identifier"]) for r in pcsv("location_areas")}
_pk_vers8z  = {int(r["id"]): r["identifier"] for r in pcsv("versions")}
_pk_slots8z = {int(r["id"]): int(r["encounter_method_id"]) for r in pcsv("encounter_slots")}
_pk_meths8z = {int(r["id"]): r["identifier"] for r in pcsv("encounter_methods")}
_pk_pkm8z   = {int(r["id"]): str(int(r["species_id"])) for r in pcsv("pokemon")}
_pd_pk8z    = {r[2]: r[0] for r in out["location"][1] if r[2] is not None}

_y_pk_enc8z = collections.defaultdict(lambda: collections.defaultdict(list))  # (aid, meth) -> sp -> [levels]
for _r in pcsv("encounters"):
    if _pk_vers8z[int(_r["version_id"])] != "yellow":
        continue
    _pk_lid, _ident = _pk_areas8z[int(_r["location_area_id"])]
    _pd_loc = _pd_pk8z.get(_pk_lid)
    if _pd_loc not in _G1_MAP_SPECS8Z:
        continue
    _meth = _pk_meths8z[_pk_slots8z[int(_r["encounter_slot_id"])]]
    if _meth in _NON_WILD8Z or _meth == "only-one":
        continue
    # PokeAPI mislabels Gen 1 Rock Tunnel 1F/B1F as b1f/b2f; align with pokered floor numbering
    _suf = {"b1f": "1f", "b2f": "b1f"}[_ident] if _pd_loc == "rock-tunnel" else _ident
    _aid = f"{_pd_loc}-{_suf}"
    assert _aid in _have_areas8z, f"lot 8z: unknown yellow area {_aid}"
    _sp = _pk_pkm8z[int(_r["pokemon_id"])]
    _y_pk_enc8z[(_aid, _meth)][_sp].extend([int(_r["min_level"]), int(_r["max_level"])])

for (_aid, _meth), _by_sp in sorted(_y_pk_enc8z.items()):
    _items = [(_sp, min(_ls), max(_ls), (), None) for _sp, _ls in sorted(_by_sp.items())]
    _add_new_group8z(_aid, "yellow", _meth, _items, _d_pkx1_8z, [("pokeapi", _d_pk_enc8z)])

# 3c. Gen 2 gs (gold, silver) et c (crystal) — pokegold / pokecrystal
_G2_FISH_SPECS8Z = {
    # location -> list of (suffix, allowed_species_set_or_None)
    "union-cave":     [("1f", {"118", "119", "129"}), ("b1f", {"118", "119", "129"}),
                       ("b2f", {"98", "99", "120", "129", "222"})],
    "slowpoke-well":  [("1f", None), ("b1f", None)],
    "mt-mortar":      [("1f", None), ("upper-cave", None), ("b1f", None)],
    "whirl-islands":  [("1f", None), ("b2f", None), ("b3f", None)],
    "mt-silver-cave": [("outside", {"60", "129"}), ("2f", {"118", "119", "129"})],
}

_g2_sources8z = [
    ("gold",    _PG_DIR8Z, "_GOLD",   _d_pg_jg8z, _d_pg_jw8z, _d_pg_kg8z),
    ("silver",  _PG_DIR8Z, "_SILVER", _d_pg_jg8z, _d_pg_jw8z, _d_pg_kg8z),
    ("crystal", _PC_DIR8Z, None,      _d_pc_jg8z, _d_pc_jw8z, _d_pc_kg8z),
]

for _ver, _wdir, _vflag, _djg, _djw, _dkg in _g2_sources8z:
    _grass = {**_parse_g2_wild8z(_wdir / "johto_grass.asm", _vflag, False),
              **_parse_g2_wild8z(_wdir / "kanto_grass.asm", _vflag, False)}
    _water = {**_parse_g2_wild8z(_wdir / "johto_water.asm", _vflag, True),
              **_parse_g2_wild8z(_wdir / "kanto_water.asm", _vflag, True)}
    for _loc, _fls in _G2_MAP_SPECS8Z.items():
        _gdoc = _dkg if _loc == "rock-tunnel" else _djg
        if (_loc, _ver, "walk") in _old_groups8z:
            for _suf, _pkaid, _mns in _fls:
                _wrows = _collapse_g2_walk8z(_mns, _grass)
                if _wrows:
                    _items = [(_sp, _mn, _mx, _cs, None) for _sp, _mn, _mx, _cs in _wrows]
                    _add_new_group8z(f"{_loc}-{_suf}", _ver, "walk", _items, _gdoc, [("pokeapi", _d_pk_enc8z)])
        if (_loc, _ver, "surf") in _old_groups8z:
            for _suf, _pkaid, _mns in _fls:
                _srows = _collapse_water8z(_mns, _water)
                if _srows:
                    _items = [(_sp, _mn, _mx, _cs, None) for _sp, _mn, _mx, _cs in _srows]
                    _add_new_group8z(f"{_loc}-{_suf}", _ver, "surf", _items, _djw, [("pokeapi", _d_pk_enc8z)])
        for _rm in ("old-rod", "good-rod", "super-rod"):
            if (_loc, _ver, _rm) in _old_groups8z:
                for _suf, _allowed in _G2_FISH_SPECS8Z[_loc]:
                    _items = [(_r[1], _r[5], _r[6], _cs, None)
                              for _r, _cs in _old_groups8z[(_loc, _ver, _rm)]
                              if _allowed is None or _r[1] in _allowed]
                    if _items:
                        _add_new_group8z(f"{_loc}-{_suf}", _ver, _rm, _items, _d_pc_maps8z, [("pokecrystal-fish", _d_pc_fish8z), ("pokeapi", _d_pk_enc8z)])
        if (_loc, _ver, "rock-smash") in _old_groups8z:
            assert _loc == "slowpoke-well"
            _items = [(_r[1], _r[5], _r[6], _cs, None) for _r, _cs in _old_groups8z[(_loc, _ver, "rock-smash")]]
            _add_new_group8z("slowpoke-well-1f", _ver, "rock-smash", _items, _d_pc_tm8z, [("pokeapi", _d_pk_enc8z)])
        if (_loc, _ver, "headbutt") in _old_groups8z:
            assert _loc == "mt-silver-cave"
            _items = [(_r[1], _r[5], _r[6], _cs, None) for _r, _cs in _old_groups8z[(_loc, _ver, "headbutt")]]
            _add_new_group8z("mt-silver-cave-outside", _ver, "headbutt", _items, _d_pc_tm8z, [("pokeapi", _d_pk_enc8z)])

# ----------------------------------------------------------------------------- 4. Assertion stricte : union (ver, loc, meth, form) 100 % préservée
_area_to_loc8z = {r[0]: r[1] for r in _area_rows8z}
_old_union8z = collections.defaultdict(set)
for (_loc, _ver, _meth), _rows in _old_groups8z.items():
    for _r, _cs in _rows:
        _old_union8z[(_loc, _ver, _meth)].add(_r[1])

_new_union8z = collections.defaultdict(set)
for (_aid, _ver, _meth), (_items, _, _) in _new_groups8z.items():
    _loc = _area_to_loc8z[_aid]
    for _sp, _, _, _, _ in _items:
        _new_union8z[(_loc, _ver, _meth)].add(_sp)

assert _old_union8z == _new_union8z, (
    f"lot 8z: union mismatch! old-new={ {k: _old_union8z[k]-_new_union8z.get(k,set()) for k in _old_union8z if _old_union8z[k]!=_new_union8z.get(k,set())} } "
    f"new-old={ {k: _new_union8z[k]-_old_union8z.get(k,set()) for k in _new_union8z if _new_union8z[k]!=_old_union8z.get(k,set())} }"
)

# ----------------------------------------------------------------------------- 5. Remplacement propre dans encounter, encounter_condition_link, verifs, citations
_old_non_wild_n8z = sum(1 for r in _enc_rows8z if r[4] in _NON_WILD8Z)
_enc_rows8z = [r for r in _enc_rows8z if r[0] not in _drop_eids8z]
_ecl_rows8z = [r for r in _ecl_rows8z if r[0] not in _drop_eids8z]
P8Z["enc_removed"] = len(_drop_eids8z)

# Nettoyage des anciennes vérifications/citations remplacées
verifs[:]    = [v for v in verifs    if not (v[0] == "encounter" and v[1] in _drop_group_keys8z)]
citations[:] = [c for c in citations if not (c[0] == "encounter" and c[1] in _drop_group_keys8z)]

_next_eid8z = max(r[0] for r in _enc_rows8z) + 1
for (_aid, _ver, _meth), (_items, _pdoc, _sdocs) in sorted(_new_groups8z.items()):
    _items_sorted = sorted(_items, key=lambda x: (x[0], x[3], x[1], x[2]))
    _ch = [[_sp, _mn, _mx, None, 0, _ex, 0, list(_cs)] for _sp, _mn, _mx, _cs, _ex in _items_sorted]
    _vh = sha256_text(canon(_ch))
    _rk = row_key(_aid, _ver, _meth)
    citations.append(("encounter", _rk, "*", _pdoc, canon({"n": len(_ch), "sha256": _vh}), 1))
    _fp_parts = [f"primary:{_vh}"]
    for _sname, _sdoc in _sdocs:
        citations.append(("encounter", _rk, "*", _sdoc, canon({"area": _aid, "method": _meth, "n": len(_ch)}), 1))
        _fp_parts.append(f"{_sname}:{_aid}:{_meth}:{len(_ch)}")
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text("|".join(_fp_parts))))
    for _sp, _mn, _mx, _cs, _ex in _items_sorted:
        _enc_rows8z.append([_next_eid8z, _sp, _ver, _aid, _meth, _mn, _mx, None, 0, 0, _ex])
        for _c in _cs:
            _ecl_rows8z.append([_next_eid8z, _c])
        _next_eid8z += 1
        P8Z["enc_added"] += 1

assert sum(1 for r in _enc_rows8z if r[4] in _NON_WILD8Z) == _old_non_wild_n8z, "lot 8z: non-wild encounter count changed!"
assert all(r[7] is None for r in _enc_rows8z), "lot 8z: rate_pct must remain NULL!"

out["location_area"]            = (out["location_area"][0], _area_rows8z)
out["encounter"]                = (out["encounter"][0], _enc_rows8z)
out["encounter_condition_link"] = (out["encounter_condition_link"][0], _ecl_rows8z)
out["translation"]              = (out["translation"][0], tr_rows)

print(
    f"phase 8z: +{P8Z['areas_added']} location_area (total {len(_area_rows8z)}), "
    f"+{P8Z['area_tr_added']} traductions location_area (total tr {len(tr_rows)}), "
    f"encounters -{P8Z['enc_removed']} / +{P8Z['enc_added']} (net +{P8Z['enc_added'] - P8Z['enc_removed']}, total {len(_enc_rows8z)})"
)
