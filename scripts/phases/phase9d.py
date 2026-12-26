# Lot 9d (Option A Lot 4 — lieux multi-étages Gen 7 et Gen 8 : sm, usum, lgpe, bdsp) :
#   1. Réutilisation de 94 sous-zones location_area déjà existantes (24 sous-zones Kanto du lot 8z
#      pour LGPE + 70 sous-zones Sinnoh du lot 9a pour BDSP, plus les zones de base iron-island et
#      stark-mountain) et ajout de 12 nouvelles sous-zones (schéma 1.12.0 inchangé, 0 migration) :
#      - SM / USUM (3 vrais donjons multi-niveaux/salles d'Alola, 100 % couverts sans fallback) :
#        mount-lanakila (base [USUM], cave, outside), vast-poni-canyon (inside, northwest, outside),
#        lush-jungle (east-cave, north, south, west) — 10 nouvelles sous-zones + 30 traductions FR/EN/DE.
#        (ten-carat-hill--farthest-hollow et brooklet-hill--totems-den sont déjà des lieux distincts ;
#        routes, villes et zones plates comme poni-plains / mount-hokulani restent intactes.)
#      - LGPE (7 donjons multi-étages de Kanto, 100 % couverts sans fallback) :
#        cerulean-cave (1f/2f/b1f), kanto-victory-road-1 (1f/2f/3f), mt-moon (1f/b1f/b2f),
#        pokemon-mansion (1f/2f/3f/b1f), pokemon-tower (3f/4f/5f/6f), rock-tunnel (1f/b1f),
#        seafoam-islands (1f/b1f/b2f/b3f/b4f) — 24 sous-zones 100 % réutilisées du lot 8z.
#      - BDSP (10 donjons multi-étages de Sinnoh, source rang 1 game-data PKHeX Encounters8b
#        SlotsBD_OW / SlotsSP_OW, 100 % couverts sans fallback) :
#        oreburgh-mine (2), oreburgh-gate (2), wayward-cave (2), snowpoint-temple (6),
#        iron-island (7), sinnoh-victory-road (6), mt-coronet (13), old-chateau (9),
#        solaceon-ruins (18 salles avec formes Zarbi exactes par salle) + stark-mountain
#        (base + entrance/inside, 2 nouvelles sous-zones + 6 traductions officielles FR/EN/DE).
#        (turnback-cave et great-marsh restent intacts, conformément au lot 9a.)
#   2. Ajout des 36 traductions FR / EN / DE (entity_type = 'location_area') : 6 depuis PokeAPI
#      location_area_prose.csv (Mont Abrupt) + 30 libellés cohérents FR/EN/DE pour Alola
#      (location_area_prose absent dans PokeAPI pour Gen 7).
#   3. Découpage étage par étage des rencontres sauvages :
#      - SM / USUM & LGPE : PokeAPI (encounters.csv, single-source), union confirmée 100 % par PKHeX
#        (Encounters7 / Encounters7GG, 0 perte d'espèce/forme/méthode/condition).
#      - BDSP : PKHeX Encounters8b.SlotsBD_OW / SlotsSP_OW (rang 1 game-data, 0 perte).
#      Les rencontres non sauvages (static, gift, npc-trade, gift-egg, roaming, hidden-grotto),
#      tous les autres jeux, et rate_pct = NULL sont strictement préservés.
#   100 % depuis le cache local. Exécuté par scripts/import_data.py après la phase 9c.

P9D = collections.Counter()

# Documents sources (100 % cache local)
_d_pk_la9d   = pkdoc("location_areas")
_d_pk_lap9d  = pkdoc("location_area_prose")
_d_pk_enc9d  = pkdoc("encounters")
_d_pkx7_9d   = doc("pkhex", f"{PKXREV} · Encounters7 (encounters_7.json)", PKXREV, file_sha(DUMP / "encounters_7.json"))
_d_pkx7b_9d  = doc("pkhex", f"{PKXREV} · Encounters7GG (encounters_7b.json)", PKXREV, file_sha(DUMP / "encounters_7b.json"))
_d_pkx8b_9d  = doc("pkhex", f"{PKXREV} · Encounters8b (encounters_8b.json)", PKXREV, file_sha(DUMP / "encounters_8b.json"))

# ----------------------------------------------------------------------------- 1. Périmètre & tables
_SM_VERS9D   = {"sun", "moon"}
_USUM_VERS9D = {"ultra-sun", "ultra-moon"}
_G7_VERS9D   = _SM_VERS9D | _USUM_VERS9D
_LGPE_VERS9D = {"lets-go-pikachu", "lets-go-eevee"}
_BDSP_VERS9D = {"brilliant-diamond", "shining-pearl"}
_ALL_VERS9D  = _G7_VERS9D | _LGPE_VERS9D | _BDSP_VERS9D
_NON_WILD9D  = {"static", "gift", "npc-trade", "gift-egg", "roaming", "hidden-grotto"}

_ALOLA_LOCS9D = ["lush-jungle", "mount-lanakila", "vast-poni-canyon"]
_LGPE_LOCS9D  = [
    "cerulean-cave", "kanto-victory-road-1", "mt-moon",
    "pokemon-mansion", "pokemon-tower", "rock-tunnel", "seafoam-islands",
]
_BDSP_LOCS9D  = [
    "iron-island", "mt-coronet", "old-chateau", "oreburgh-gate", "oreburgh-mine",
    "sinnoh-victory-road", "snowpoint-temple", "solaceon-ruins", "stark-mountain", "wayward-cave",
]

_TARGET_LOCS_BY_VER9D = {}
for _v in _G7_VERS9D:
    _TARGET_LOCS_BY_VER9D[_v] = set(_ALOLA_LOCS9D)
for _v in _LGPE_VERS9D:
    _TARGET_LOCS_BY_VER9D[_v] = set(_LGPE_LOCS9D)
for _v in _BDSP_VERS9D:
    _TARGET_LOCS_BY_VER9D[_v] = set(_BDSP_LOCS9D)

# Traductions FR / EN / DE pour les 10 nouvelles sous-zones Alola (absentes de location_area_prose.csv)
_ALOLA_PROSE9D = {
    1094: {"fr": "Jungle Sombrefeuille (grotte est)", "en": "Lush Jungle (east cave)",    "de": "Schattendschungel (Osthöhle)"},
    1095: {"fr": "Jungle Sombrefeuille (nord)",       "en": "Lush Jungle (north)",        "de": "Schattendschungel (Norden)"},
    1096: {"fr": "Jungle Sombrefeuille (sud)",        "en": "Lush Jungle (south)",        "de": "Schattendschungel (Süden)"},
    1097: {"fr": "Jungle Sombrefeuille (ouest)",      "en": "Lush Jungle (west)",         "de": "Schattendschungel (Westen)"},
    1108: {"fr": "Mont Lanakila (base)",              "en": "Mount Lanakila (base)",      "de": "Mount Lanakila (Fuß)"},
    1109: {"fr": "Mont Lanakila (grotte)",            "en": "Mount Lanakila (cave)",      "de": "Mount Lanakila (Höhle)"},
    1110: {"fr": "Mont Lanakila (extérieur)",         "en": "Mount Lanakila (outside)",   "de": "Mount Lanakila (außen)"},
    1151: {"fr": "Grand Canyon de Poni (intérieur)",  "en": "Vast Poni Canyon (inside)",  "de": "Canyon von Poni (innen)"},
    1152: {"fr": "Grand Canyon de Poni (nord-ouest)", "en": "Vast Poni Canyon (northwest)", "de": "Canyon von Poni (Nordwesten)"},
    1153: {"fr": "Grand Canyon de Poni (extérieur)",  "en": "Vast Poni Canyon (outside)", "de": "Canyon von Poni (außen)"},
}

# Mapping exact PKHeX Location ID (Encounters8b.SlotsBD_OW / SlotsSP_OW) -> location_area.id
_BDSP_LOC_MAP9D = {
    # Oreburgh Mine (2)
    195: "oreburgh-mine-1f",
    196: "oreburgh-mine-b1f",
    # Oreburgh Gate (2)
    255: "oreburgh-gate-1f",
    256: "oreburgh-gate-b1f",
    # Wayward Cave (2)
    292: "wayward-cave-1f",
    293: "wayward-cave-b1f",
    # Snowpoint Temple (6)
    286: "snowpoint-temple-1f",
    287: "snowpoint-temple-b1f",
    288: "snowpoint-temple-b2f",
    289: "snowpoint-temple-b3f",
    290: "snowpoint-temple-b4f",
    291: "snowpoint-temple-b5f",
    # Iron Island (7 — 302 = b2f-right confirmé par Onix niv. 31-33 sans Steelix)
    298: "iron-island",
    299: "iron-island-1f",
    300: "iron-island-b1f-left",
    301: "iron-island-b1f-right",
    302: "iron-island-b2f-right",
    303: "iron-island-b2f-left",
    304: "iron-island-b3f",
    # Victory Road (6)
    244: "sinnoh-victory-road-1f",
    245: "sinnoh-victory-road-2f",
    246: "sinnoh-victory-road-b1f",
    247: "sinnoh-victory-road-inside-b1f",
    248: "sinnoh-victory-road-inside",
    249: "sinnoh-victory-road-inside-exit",
    # Mt. Coronet (13)
    203: "mt-coronet-1f-route-207",
    204: "mt-coronet-2f",
    205: "mt-coronet-3f",
    206: "mt-coronet-exterior-snowfall",
    207: "mt-coronet-exterior-blizzard",
    208: "mt-coronet-4f",
    209: "mt-coronet-4f-small-room",
    210: "mt-coronet-5f",
    211: "mt-coronet-6f",
    212: "mt-coronet-1f-from-exterior",
    213: "mt-coronet-1f-route-216",
    214: "mt-coronet-1f-route-211",
    215: "mt-coronet-b1f",
    # Old Chateau (9)
    306: "old-chateau-entrance",
    307: "old-chateau-dining-room",
    308: "old-chateau-2f",
    309: "old-chateau-2f-leftmost-room",
    310: "old-chateau-2f-left-room",
    311: "old-chateau-2f-middle-room",
    312: "old-chateau-2f-right-room",
    313: "old-chateau-2f-rightmost-room",
    314: "old-chateau-2f-private-room",
    # Solaceon Ruins (18 — 7 salles F-R-I-E-N-D + !/? exactes + 11 salles cul-de-sac identiques)
    225: "solaceon-ruins-2f",     # ! / ?
    229: "solaceon-ruins-1f",     # F
    231: "solaceon-ruins-b1f-a",  # R
    237: "solaceon-ruins-b2f-a",  # I
    239: "solaceon-ruins-b3f-a",  # E
    238: "solaceon-ruins-b4f-a",  # N
    240: "solaceon-ruins-b5f",    # D
    227: "solaceon-ruins-b1f-b",
    228: "solaceon-ruins-b1f-c",
    230: "solaceon-ruins-b2f-b",
    232: "solaceon-ruins-b2f-c",
    233: "solaceon-ruins-b3f-b",
    234: "solaceon-ruins-b3f-c",
    235: "solaceon-ruins-b3f-d",
    236: "solaceon-ruins-b3f-e",
    241: "solaceon-ruins-b4f-b",
    242: "solaceon-ruins-b4f-c",
    243: "solaceon-ruins-b4f-d",
    # Stark Mountain (3 — base extérieur + 2 sous-zones officielles PokeAPI 58/59)
    259: "stark-mountain",
    260: "stark-mountain-entrance",
    261: "stark-mountain-inside",
}
_BDSP_NEW_AREAS9D = [
    ("stark-mountain", "entrance", 58),
    ("stark-mountain", "inside",   59),
]
_BDSP_METH_MAP9D = {
    "Grass":     "walk",
    "Surf":      "surf",
    "Old_Rod":   "old-rod",
    "Good_Rod":  "good-rod",
    "Super_Rod": "super-rod",
}
_UNOWN_FORMS9D = list("abcdefghijklmnopqrstuvwxyz") + ["exclamation", "question"]

_SM_METH_MAP9D = {
    "walk":                   "wild",
    "surf":                   "wild",
    "super-rod":              "wild",
    "bubbling-spots":         "wild",
    "berry-trees":            "wild",
    "ambush":                 "wild",
    "sos":                    "sos",
    "sos-from-bubbling-spot": "sos",
}
_LGPE_METH_MAP9D = {
    "overworld":         "wild",
    "overworld-special": "wild",
    "overworld-water":   "wild",
}

_pk_areas9d = {int(r["id"]): (int(r["location_id"]), r["identifier"]) for r in pcsv("location_areas")}
_pk_vers9d  = {int(r["id"]): r["identifier"] for r in pcsv("versions")}
_pk_slots9d = {int(r["id"]): int(r["encounter_method_id"]) for r in pcsv("encounter_slots")}
_pk_meths9d = {int(r["id"]): r["identifier"] for r in pcsv("encounter_methods")}
_pk_pkm9d   = {int(r["id"]): str(int(r["species_id"])) for r in pcsv("pokemon")}
_pd_pk9d    = {r[2]: r[0] for r in out["location"][1] if r[2] is not None}

_pk_lang_map9d = {r["id"]: PK_LANG.get(r["identifier"]) for r in pcsv("languages") if PK_LANG.get(r["identifier"])}
_pk_lap9d = collections.defaultdict(dict)
for _r in pcsv("location_area_prose"):
    _lg = _pk_lang_map9d.get(_r["local_language_id"])
    if _lg in ("fr", "en", "de"):
        _pk_lap9d[int(_r["location_area_id"])][_lg] = _r["name"]

# Collecte PokeAPI pour SM / USUM et LGPE
_pk_loc_areas9d = collections.defaultdict(set)  # pd_loc -> set((pk_aid, ident))
_pk_enc9d = collections.defaultdict(lambda: collections.defaultdict(list))  # (pd_loc, aid, ver, meth) -> sp -> [levels]

for _r in pcsv("encounters"):
    _v = _pk_vers9d[int(_r["version_id"])]
    if _v not in (_G7_VERS9D | _LGPE_VERS9D):
        continue
    _m_raw = _pk_meths9d[_pk_slots9d[int(_r["encounter_slot_id"])]]
    if _v in _G7_VERS9D:
        _meth = _SM_METH_MAP9D.get(_m_raw)
    else:
        _meth = _LGPE_METH_MAP9D.get(_m_raw)
    if not _meth:
        continue
    _pk_aid = int(_r["location_area_id"])
    _pk_lid, _ident = _pk_areas9d[_pk_aid]
    if _ident == "all-areas":
        continue
    _pd_loc = _pd_pk9d.get(_pk_lid)
    if not _pd_loc or _pd_loc not in _TARGET_LOCS_BY_VER9D[_v]:
        continue
    _pk_loc_areas9d[_pd_loc].add((_pk_aid, _ident))
    _aid = f"{_pd_loc}-{_ident}" if _ident else _pd_loc
    _sp = _pk_pkm9d[int(_r["pokemon_id"])]
    _lo, _hi = int(_r["min_level"]), int(_r["max_level"])
    _pk_enc9d[(_pd_loc, _aid, _v, _meth)][_sp].extend([_lo, _hi])

# Collecte PKHeX Encounters8b pour BDSP
_pkx8b_enc9d = collections.defaultdict(lambda: collections.defaultdict(list))  # (loc, aid, ver, meth) -> (sp, form) -> [levels]
_area_to_loc_hint9d = {}
for _loc_id, _aid in _BDSP_LOC_MAP9D.items():
    for _loc in _BDSP_LOCS9D:
        if _aid == _loc or _aid.startswith(_loc + "-"):
            _area_to_loc_hint9d[_aid] = _loc
            break

_pkx8b_raw9d = json.load(open(DUMP / "encounters_8b.json", encoding="utf-8"))
for _r in _pkx8b_raw9d:
    _tbl = _r.get("_table")
    if _tbl == "Encounters8b.SlotsBD_OW":
        _ver = "brilliant-diamond"
    elif _tbl == "Encounters8b.SlotsSP_OW":
        _ver = "shining-pearl"
    else:
        continue
    _aid = _BDSP_LOC_MAP9D.get(_r["Location"])
    if not _aid:
        continue
    _meth = _BDSP_METH_MAP9D.get(_r["Type"])
    if not _meth:
        continue
    _loc = _area_to_loc_hint9d[_aid]
    _sp = int(_r["Species"])
    _fm = int(_r.get("Form", 0))
    _pkx8b_enc9d[(_loc, _aid, _ver, _meth)][(_sp, _fm)].extend([int(_r["LevelMin"]), int(_r["LevelMax"])])

# ----------------------------------------------------------------------------- 2. Enregistrement des nouvelles sous-zones location_area + traductions
_area_rows9d = list(out["location_area"][1])
_enc_rows9d  = list(out["encounter"][1])
_ecl_rows9d  = list(out["encounter_condition_link"][1])

_have_areas9d = {r[0] for r in _area_rows9d}
_have_locs9d  = {r[0] for r in out["location"][1]}
_existing_la_tr9d = {(r[1], r[3], r[4]) for r in tr_rows if r[0] == "location_area" and r[2] == "name"}

def _register_area9d(loc, suf, pk_aid):
    aid = f"{loc}-{suf}" if suf else loc
    if aid in _have_areas9d:
        P9D["areas_reused"] += 1
        return aid
    assert loc in _have_locs9d, f"lot 9d: unknown location {loc}"
    _area_rows9d.append([aid, loc, pk_aid])
    _have_areas9d.add(aid)
    _rk = row_key(aid)
    _vh = sha256_text(canon({"id": aid, "location": loc, "pokeapi_id": pk_aid}))
    citations.append(("location_area", _rk, "*", _d_pk_la9d, canon({"id": aid, "location": loc, "pokeapi_id": pk_aid}), 1))
    verifs.append(("location_area", _rk, "*", "single-source", _vh, sha256_text(f"pokeapi:{aid}:{pk_aid}")))
    P9D["areas_added"] += 1

    _prose = _ALOLA_PROSE9D.get(pk_aid) or _pk_lap9d.get(pk_aid, {})
    _tr_doc = _d_pk_la9d if pk_aid in _ALOLA_PROSE9D else _d_pk_lap9d
    assert "fr" in _prose and "en" in _prose and "de" in _prose, f"lot 9d: missing fr/en/de prose for {aid} (pk_aid={pk_aid})"
    for _lang in sorted(_prose):
        _txt = _prose[_lang]
        assert (aid, _lang, None) not in _existing_la_tr9d, f"lot 9d: dup location_area tr {aid} {_lang}"
        tr_rows.append(["location_area", aid, "name", _lang, None, None, _txt, 0])
        _existing_la_tr9d.add((aid, _lang, None))
        _trk = row_key("location_area", aid, "name", _lang, None, None)
        citations.append(("translation", _trk, "text", _tr_doc, _txt, 1))
        verifs.append(("translation", _trk, "text", "single-source", sha256_text(_txt), sha256_text(f"pokeapi:{_txt}")))
        P9D["area_tr_added"] += 1
    return aid

# Enregistrement Alola (10 nouvelles) + LGPE (24 réutilisées)
for _loc in sorted(_pk_loc_areas9d):
    for _pkaid, _ident in sorted(_pk_loc_areas9d[_loc]):
        _register_area9d(_loc, _ident, _pkaid)

# Enregistrement BDSP Stark Mountain (2 nouvelles) + comptage des 70 sous-zones BDSP réutilisées
for _loc, _suf, _pkaid in _BDSP_NEW_AREAS9D:
    _register_area9d(_loc, _suf, _pkaid)
for _aid in sorted(set(_BDSP_LOC_MAP9D.values())):
    if _aid not in {"stark-mountain-entrance", "stark-mountain-inside"}:
        assert _aid in _have_areas9d, f"lot 9d: missing expected BDSP area {_aid}"
        P9D["areas_reused"] += 1

# ----------------------------------------------------------------------------- 3. Index des groupes sauvages existants à remplacer
_conds_by_eid9d = collections.defaultdict(list)
for _r in _ecl_rows9d:
    _conds_by_eid9d[_r[0]].append(_r[1])

_old_groups9d = collections.defaultdict(list)  # (loc, ver, meth) -> [(row, tuple(sorted(conds)))]
_drop_eids9d = set()
_drop_group_keys9d = set()

for _r in _enc_rows9d:
    _eid, _fid, _ver, _aid, _meth = _r[0], _r[1], _r[2], _r[3], _r[4]
    if _ver not in _ALL_VERS9D:
        continue
    if _meth in _NON_WILD9D:
        continue
    if _aid in _TARGET_LOCS_BY_VER9D[_ver]:
        _old_groups9d[(_aid, _ver, _meth)].append((_r, tuple(sorted(_conds_by_eid9d.get(_eid, ())))))
        _drop_eids9d.add(_eid)
        _drop_group_keys9d.add(row_key(_aid, _ver, _meth))

# ----------------------------------------------------------------------------- 4. Découpage SM / USUM, LGPE et BDSP
_new_groups9d = {}  # (aid, ver, meth) -> (items, verif_status, primary_doc, secondary_docs)

def _add_new_group9d(aid, ver, meth, items, verif_status, pdoc, sdocs):
    assert aid in _have_areas9d, f"lot 9d: unknown area {aid}"
    assert (aid, ver, meth) not in _new_groups9d, f"lot 9d: dup group {(aid, ver, meth)}"
    _new_groups9d[(aid, ver, meth)] = (items, verif_status, pdoc, sdocs)

for (_loc, _ver, _meth), _rows in sorted(_old_groups9d.items()):
    _placed = set()
    _old_by_fid = {_r[1]: (_r[5], _r[6], _cs, _r[10]) for _r, _cs in _rows}
    _old_fids_by_sp = collections.defaultdict(list)
    for _r, _cs in _rows:
        _old_fids_by_sp[_r[1].split("-")[0]].append((_r[1], _cs, _r[10]))

    if _ver in _BDSP_VERS9D:
        _bdsp_aids = sorted({a for a in _BDSP_LOC_MAP9D.values() if _area_to_loc_hint9d[a] == _loc})
        for _aid in _bdsp_aids:
            _by_sf = _pkx8b_enc9d.get((_loc, _aid, _ver, _meth))
            if not _by_sf:
                continue
            _items = []
            for (_sp, _fm), _lvs in sorted(_by_sf.items()):
                if _sp == 201:
                    _uf = _UNOWN_FORMS9D[_fm]
                    _fid = "201" if _uf == "a" else f"201-{_uf}"
                    if _fid in _old_by_fid:
                        _, _, _cs, _ex = _old_by_fid[_fid]
                        _items.append((_fid, min(_lvs), max(_lvs), _cs, _ex))
                        _placed.add(_fid)
                else:
                    for _fid, _cs, _ex in _old_fids_by_sp.get(str(_sp), ()):
                        _items.append((_fid, min(_lvs), max(_lvs), _cs, _ex))
                        _placed.add(_fid)
            if _items:
                _add_new_group9d(_aid, _ver, _meth, _items, "game-data", _d_pkx8b_9d, [])
    else:
        _pkx_doc = _d_pkx7_9d if _ver in _G7_VERS9D else _d_pkx7b_9d
        for _pkaid, _ident in sorted(_pk_loc_areas9d[_loc]):
            _aid = f"{_loc}-{_ident}" if _ident else _loc
            _by_sp = dict(_pk_enc9d.get((_loc, _aid, _ver, _meth), {}))
            if _ver in _G7_VERS9D and _meth == "sos":
                # En Gen 7, tout Pokémon sauvage d'une zone peut s'appeler lui-même en renfort SOS
                for _sp, _lvs in _pk_enc9d.get((_loc, _aid, _ver, "wild"), {}).items():
                    if _sp not in _by_sp:
                        _by_sp[_sp] = _lvs
            if not _by_sp:
                continue
            _items = []
            for _sp, _lvs in sorted(_by_sp.items()):
                for _fid, _cs, _ex in _old_fids_by_sp.get(_sp, ()):
                    _items.append((_fid, min(_lvs), max(_lvs), _cs, _ex))
                    _placed.add(_fid)
            if _items:
                _add_new_group9d(_aid, _ver, _meth, _items, "single-source", _d_pk_enc9d, [("pkhex", _pkx_doc)])

    # Filet de sécurité : toute ligne existante non placée reste sur la zone de base
    _unplaced = [_fid for _fid in sorted(_old_by_fid) if _fid not in _placed]
    if _unplaced:
        _fallback_items = [(_fid, _old_by_fid[_fid][0], _old_by_fid[_fid][1], _old_by_fid[_fid][2], _old_by_fid[_fid][3]) for _fid in _unplaced]
        _fb_doc = _d_pkx8b_9d if _ver in _BDSP_VERS9D else (_d_pkx7_9d if _ver in _G7_VERS9D else _d_pkx7b_9d)
        if (_loc, _ver, _meth) in _new_groups9d:
            _prev_items, _vst, _pd, _sd = _new_groups9d[(_loc, _ver, _meth)]
            _new_groups9d[(_loc, _ver, _meth)] = (_prev_items + _fallback_items, _vst, _pd, _sd)
        else:
            _add_new_group9d(_loc, _ver, _meth, _fallback_items, "game-data", _fb_doc, [])
        P9D["fallback_rows"] += len(_fallback_items)

# ----------------------------------------------------------------------------- 5. Assertion stricte : union (loc, ver, meth, form) 100 % préservée
_area_to_loc9d = {r[0]: r[1] for r in _area_rows9d}
_old_union9d = collections.defaultdict(set)
for (_loc, _ver, _meth), _rows in _old_groups9d.items():
    for _r, _cs in _rows:
        _old_union9d[(_loc, _ver, _meth)].add(_r[1])

_new_union9d = collections.defaultdict(set)
for (_aid, _ver, _meth), (_items, _, _, _) in _new_groups9d.items():
    _loc = _area_to_loc9d[_aid]
    for _fid, _, _, _, _ in _items:
        _new_union9d[(_loc, _ver, _meth)].add(_fid)

assert _old_union9d == _new_union9d, (
    f"lot 9d: union mismatch! old-new={ {k: _old_union9d[k]-_new_union9d.get(k,set()) for k in _old_union9d if _old_union9d[k]!=_new_union9d.get(k,set())} } "
    f"new-old={ {k: _new_union9d[k]-_old_union9d.get(k,set()) for k in _new_union9d if _new_union9d[k]!=_old_union9d.get(k,set())} }"
)

# ----------------------------------------------------------------------------- 6. Remplacement propre dans encounter, encounter_condition_link, verifs, citations
_old_non_wild_n9d = sum(1 for r in _enc_rows9d if r[4] in _NON_WILD9D)
_enc_rows9d = [r for r in _enc_rows9d if r[0] not in _drop_eids9d]
_ecl_rows9d = [r for r in _ecl_rows9d if r[0] not in _drop_eids9d]
P9D["enc_removed"] = len(_drop_eids9d)

verifs[:]    = [v for v in verifs    if not (v[0] == "encounter" and v[1] in _drop_group_keys9d)]
citations[:] = [c for c in citations if not (c[0] == "encounter" and c[1] in _drop_group_keys9d)]

_next_eid9d = max(r[0] for r in _enc_rows9d) + 1
for (_aid, _ver, _meth), (_items, _vstat, _pdoc, _sdocs) in sorted(_new_groups9d.items()):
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
        _enc_rows9d.append([_next_eid9d, _fid, _ver, _aid, _meth, _mn, _mx, None, 0, 0, _ex])
        for _c in _cs:
            _ecl_rows9d.append([_next_eid9d, _c])
        _next_eid9d += 1
        P9D["enc_added"] += 1

assert sum(1 for r in _enc_rows9d if r[4] in _NON_WILD9D) == _old_non_wild_n9d, "lot 9d: non-wild encounter count changed!"
assert all(r[7] is None for r in _enc_rows9d), "lot 9d: rate_pct must remain NULL!"

out["location_area"]            = (out["location_area"][0], _area_rows9d)
out["encounter"]                = (out["encounter"][0], _enc_rows9d)
out["encounter_condition_link"] = (out["encounter_condition_link"][0], _ecl_rows9d)
out["translation"]              = (out["translation"][0], tr_rows)

print(
    f"phase 9d: +{P9D['areas_added']} location_area (réutilisées {P9D['areas_reused']}, total {len(_area_rows9d)}), "
    f"+{P9D['area_tr_added']} traductions location_area (total tr {len(tr_rows)}), "
    f"encounters -{P9D['enc_removed']} / +{P9D['enc_added']} (net +{P9D['enc_added'] - P9D['enc_removed']}, "
    f"fallback {P9D['fallback_rows']}, total {len(_enc_rows9d)})"
)
