# Lot 9b (4 correctifs encounters remontés par P-Bec) :
#   1. y — Casino de Céladopole : +2 encounter gift (Abra 63 niv. 15, Porygon 137 niv. 26) sur
#      ("celadon-city", "yellow", "gift") depuis pret/pokeyellow (rang 1, prizes.asm + prize_mon_levels.asm)
#      recoupé PokeAPI encounters.csv ; citations / vérification / écart du groupe réécrits (7 lignes,
#      PKHeX Encounters1.StaticYW ne liste ni 63 ni 137). availability yellow : 63 +gift ;
#      137 : trade-version-exclusive (from:rb) et transfer (time-capsule:c,gs) remplacés par gift.
#   2. xy — 9 échanges PNJ (npc-trade, +18 encounter sur x et y) : 3 lieux officiels (vaniville-town,
#      santalune-city, snowbelle-city) + lieu synthétique kalos-hotels ; PKHeX Encounters6XY.TradeGift_XY
#      recoupé 3/3 wikis (Bulbapedia, Serebii, Poképédia).
#   3. sm / usum — Magearna (801) : +4 gift niv. 50 shiny_locked sur hauoli-city--shopping-district
#      (PKHeX EncounterStatic7) ; Poké Loisir (poke-pelago, PokeAPI 1052) : +100 gift (25 espèces × 4 versions,
#      créneaux EncounterSlot7 lieu 30016 consolidés min/max par espèce et version).
#   4. zadlc — Prismillon (666) : rien à modifier (666-garden déjà en encounter sur mega-dimension /
#      hyperspace-lumiose, 666 déjà en encounter sur legends-za) ; non-régression dans les tests.
# 100 % depuis le cache local. Schéma 1.12.0 inchangé. Exécuté par scripts/import_data.py après la phase 9a.

P9B = collections.Counter()

_d_pkxenc1_9b = doc("pkhex", f"{PKXREV} · Encounters1 (encounters_1.json)", PKXREV, file_sha(DUMP / "encounters_1.json"))
_d_pkxenc6_9b = doc("pkhex", f"{PKXREV} · Encounters6 (encounters_6.json)", PKXREV, file_sha(DUMP / "encounters_6.json"))
_d_pkxenc7_9b = doc("pkhex", f"{PKXREV} · Encounters7 (encounters_7.json)", PKXREV, file_sha(DUMP / "encounters_7.json"))
_d_pkenc_9b = pkdoc("encounters")
_PY_REV9B = "30b5c7d30456ec4af493b3a4b5d1bb870472b1fa"
_PY_DIR9B = ROOT / "cache" / "lot9b" / "pokeyellow"
_d_py_prizes9b = doc("pokeyellow", f"https://github.com/pret/pokeyellow/blob/{_PY_REV9B}/data/events/prizes.asm (commit {_PY_REV9B[:10]})",
                     _PY_REV9B, file_sha(_PY_DIR9B / "data" / "events" / "prizes.asm"))
_d_py_levels9b = doc("pokeyellow", f"https://github.com/pret/pokeyellow/blob/{_PY_REV9B}/data/events/prize_mon_levels.asm (commit {_PY_REV9B[:10]})",
                     _PY_REV9B, file_sha(_PY_DIR9B / "data" / "events" / "prize_mon_levels.asm"))
_d_bp_trade_9b = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/In-game_trade", "cache", file_sha(ROOT / "cache/bulbapedia/In-game_trade.wiki"))
_d_ser_xy_9b = doc("serebii", "https://www.serebii.net/xy/ingametrade.shtml", "2026-12-26", file_sha(ROOT / "cache/lot9b/ser_xy_ingametrade.html"))
_d_pp_ech_9b = doc("pokepedia", "https://www.pokepedia.fr/%C3%89change_interne", "2026-12-26", file_sha(ROOT / "cache/lot9b/pp_echange.json"))

_loc_rows9b = list(out["location"][1])
_area_rows9b = list(out["location_area"][1])
_lg_rows9b = list(out["location_game"][1])
_enc_rows9b = list(out["encounter"][1])
_av_rows9b = list(out["availability"][1])

_have_locs9b = {r[0] for r in _loc_rows9b}
_have_areas9b = {r[0] for r in _area_rows9b}
_lg_set9b = {(r[0], r[1]) for r in _lg_rows9b}
_existing_loc_tr9b = {(r[1], r[3], r[4]) for r in tr_rows if r[0] == "location" and r[2] == "name"}
_next_eid9b = max(r[0] for r in _enc_rows9b) + 1
_enc_seen9b = {(r[1], r[2], r[3], r[4], r[5], r[6], r[8]) for r in _enc_rows9b}
_form_ids9b = {r[0] for r in out["form"][1]}

def _ensure_lg9b(lid, game_id, doc_id):
    if (lid, game_id) in _lg_set9b:
        return
    assert lid in _have_locs9b, f"lot 9b: unknown location {lid} for location_game {game_id}"
    _lg_rows9b.append([lid, game_id])
    _lg_set9b.add((lid, game_id))
    rkg = row_key(lid, game_id)
    verifs.append(("location_game", rkg, "*", "game-data", sha256_text(canon([lid, game_id])), sha256_text(f"pkhex:{lid}:{game_id}")))
    citations.append(("location_game", rkg, "*", doc_id, canon({"location": lid, "game": game_id}), 1))
    P9B["location_game_added"] += 1

def _add_tr9b(lid, lang, game, text_, obs, is_off=1):
    assert text_, f"lot 9b: empty location name {lid} {lang} {game}"
    assert (lid, lang, game) not in _existing_loc_tr9b, f"lot 9b: duplicate translation {lid} {lang} {game}"
    rkt = row_key("location", lid, "name", lang, game, None)
    if len(obs) == 1 and is_off == 0:
        citations.append(("translation", rkt, "text", obs[0][1], canon(text_), 1))
        verifs.append(("translation", rkt, "text", "manual", sha256_text(canon(text_)), sha256_text(f"lot9b:{lid}:{lang}:{text_}")))
        v_ = text_
    else:
        v_, st = resolve("translation", rkt, "text", obs, lambda x: canon(p3_norm(x)))
        assert v_ and st in PUBLISHED, f"lot 9b: unresolved translation {lid} {lang} {game} -> {st}"
    tr_rows.append(["location", lid, "name", lang, game, None, v_, is_off])
    _existing_loc_tr9b.add((lid, lang, game))
    P9B["loc_tr_added"] += 1

def _add_enc9b(form, ver, area, method, lo, hi, locked, extra):
    global _next_eid9b
    assert form in _form_ids9b, f"lot 9b: unknown form {form}"
    assert area in _have_areas9b, f"lot 9b: unknown area {area}"
    key = (form, ver, area, method, lo, hi, 0)
    assert key not in _enc_seen9b, f"lot 9b: duplicate encounter {key}"
    ex_s = json.dumps(extra, sort_keys=True, separators=(",", ":")) if extra else None
    _enc_rows9b.append([_next_eid9b, form, ver, area, method, lo, hi, None, 0, locked, ex_s])
    _enc_seen9b.add(key)
    _next_eid9b += 1

def _group_hash9b(rows):
    ch = sorted([[r[1], r[5], r[6], r[7], r[9], r[10]] for r in rows], key=lambda r: [str(x) for x in r])
    return ch, sha256_text(canon(ch))

# ============================================================================= 1. y — Casino de Céladopole (Abra + Porygon)
_py_prizes9b = (_PY_DIR9B / "data" / "events" / "prizes.asm").read_text(encoding="utf-8")
_py_levels9b = (_PY_DIR9B / "data" / "events" / "prize_mon_levels.asm").read_text(encoding="utf-8")
_PY_SPECIES9B = {"ABRA": "63", "VULPIX": "37", "WIGGLYTUFF": "40", "SCYTHER": "123", "PINSIR": "127", "PORYGON": "137"}
_py_prize_set9b = {_PY_SPECIES9B[m] for m in re.findall(r"^\s*db\s+(ABRA|VULPIX|WIGGLYTUFF|SCYTHER|PINSIR|PORYGON)\s*$", _py_prizes9b, re.M)}
_py_prize_lv9b = {_PY_SPECIES9B[m]: int(lv) for m, lv in re.findall(r"^\s*db\s+(ABRA|VULPIX|WIGGLYTUFF|SCYTHER|PINSIR|PORYGON),\s*(\d+)", _py_levels9b, re.M)}
assert _py_prize_set9b == {"63", "37", "40", "123", "127", "137"}, _py_prize_set9b
assert _py_prize_lv9b == {"63": 15, "37": 18, "40": 22, "123": 30, "127": 30, "137": 26}, _py_prize_lv9b

# PokeAPI encounters.csv : zone prize-corner (Céladopole), version yellow (id 3), méthode gift (18)
_pk_prize9b = {}
_pk_la9b = {r["id"]: r for r in pcsv("location_areas")}
_pk_slots9b = {r["id"]: r["encounter_method_id"] for r in pcsv("encounter_slots")}
for _e in pcsv("encounters"):
    if _e["version_id"] == "3" and _pk_la9b[_e["location_area_id"]]["identifier"] == "prize-corner" \
            and _pk_slots9b[_e["encounter_slot_id"]] == "18":
        _pk_prize9b[str(int(_e["pokemon_id"]))] = int(_e["min_level"])
assert _pk_prize9b.get("63") == 15 and _pk_prize9b.get("137") == 26, _pk_prize9b
assert set(_pk_prize9b) == _py_prize_set9b, _pk_prize9b

_Y_GROUP9B = row_key("celadon-city", "yellow", "gift")
_y_before9b = [r for r in _enc_rows9b if r[3] == "celadon-city" and r[2] == "yellow" and r[4] == "gift"]
assert sorted(r[1] for r in _y_before9b) == ["123", "127", "133", "37", "40"], sorted(r[1] for r in _y_before9b)
_extra_y9b = {"placement": "pokeapi"}
for _f in ("63", "137"):
    _add_enc9b(_f, "yellow", "celadon-city", "gift", _py_prize_lv9b[_f], _py_prize_lv9b[_f], 0, _extra_y9b)
    P9B["enc_y_casino_added"] += 1
_y_after9b = [r for r in _enc_rows9b if r[3] == "celadon-city" and r[2] == "yellow" and r[4] == "gift"]
assert len(_y_after9b) == 7 and {r[1] for r in _y_after9b} == _py_prize_set9b | {"133"}, sorted(r[1] for r in _y_after9b)
for _r in _y_after9b:
    if _r[1] in _py_prize_lv9b:
        assert _r[5] == _py_prize_lv9b[_r[1]], f"lot 9b: yellow prize level mismatch {_r}"

# PKHeX : gabarits StaticYW + StaticRBY (communs) ; ni 63 ni 137 pour Jaune
_pkx_yw9b = {}
for _x in json.load(open(DUMP / "encounters_1.json", encoding="utf-8")):
    if isinstance(_x, dict) and _x.get("_table") in ("Encounters1.StaticYW", "Encounters1.StaticRBY"):
        _pkx_yw9b.setdefault(str(_x["Species"]), set()).add(int(_x["LevelMin"]))
_pkx_yw_prize9b = {s: sorted(l) for s, l in _pkx_yw9b.items() if s in {r[1] for r in _y_after9b}}
assert "63" not in _pkx_yw_prize9b and "137" not in _pkx_yw_prize9b, _pkx_yw_prize9b

_ch_y9b, _vh_y9b = _group_hash9b(_y_after9b)
_proj_y9b = sorted([[r[1], r[5], r[6], r[7]] for r in _y_after9b], key=str)
_sh_y9b = sha256_text(canon(_proj_y9b))
_py_proj9b = sorted([[s, lv, lv, None] for s, lv in _py_prize_lv9b.items()] + [["133", 25, 25, None]], key=str)
citations[:] = [c for c in citations if not (c[0] == "encounter" and c[1] == _Y_GROUP9B)]
verifs[:] = [v for v in verifs if not (v[0] == "encounter" and v[1] == _Y_GROUP9B)]
discreps[:] = [d for d in discreps if not (d[0] == "encounter" and d[1] == _Y_GROUP9B)]
citations.append(("encounter", _Y_GROUP9B, "*", _d_py_prizes9b, canon({"n": len(_py_prize_set9b), "species": sorted(_py_prize_set9b, key=int)}), 1))
citations.append(("encounter", _Y_GROUP9B, "*", _d_py_levels9b, canon({"levels": {s: _py_prize_lv9b[s] for s in sorted(_py_prize_lv9b, key=int)}}), 1))
citations.append(("encounter", _Y_GROUP9B, "*", _d_pkenc_9b, canon({"n": len(_proj_y9b), "sha256": _sh_y9b}), 1))
citations.append(("encounter", _Y_GROUP9B, "*", _d_pkxenc1_9b, canon({"n": len(_ch_y9b), "sha256": _vh_y9b}), 0))
verifs.append(("encounter", _Y_GROUP9B, "*", "game-data", _vh_y9b,
               sha256_text(f"pokeyellow:{'prizes'}|pokeapi:{_sh_y9b}|pkhex:{_vh_y9b}")))
_pkx_missing9b = [[s, lv, lv, None] for s, lv in sorted(((r[1], r[5]) for r in _y_after9b), key=lambda x: int(x[0]))
                  if s not in _pkx_yw_prize9b]
_pkx_lvdiff9b = [[s, _pkx_yw_prize9b[s][0], r_lv] for s, r_lv in sorted(((r[1], r[5]) for r in _y_after9b), key=lambda x: int(x[0]))
                 if s in _pkx_yw_prize9b and _pkx_yw_prize9b[s] != [r_lv]]
assert [m[0] for m in _pkx_missing9b] == ["63", "137"], _pkx_missing9b
discreps.append((
    "encounter", _Y_GROUP9B, "*", canon({"n": len(_ch_y9b), "sha256": _vh_y9b}), "game-data",
    canon([{"source": "pkhex", "document_id": _d_pkxenc1_9b,
            "missing": _pkx_missing9b + [[s, lv, lv, None] for s, plv, lv in _pkx_lvdiff9b],
            "extra": [[s, plv, plv, None] for s, plv, lv in _pkx_lvdiff9b]}]),
    "lot 9b: le groupe celadon-city/yellow/gift compte 7 lignes (5 prix déjà publiés + Abra 63 niv. 15 + Porygon 137 niv. 26, "
    "lot 9b) ; pret/pokeyellow (prizes.asm + prize_mon_levels.asm, rang 1) et PokeAPI encounters.csv (prize-corner) concordent. "
    "PKHeX Encounters1.StaticYW ne liste ni 63 ni 137, et Encounters1.StaticRBY fusionne les niveaux du Casino au minimum "
    "inter-versions (123 niv. 25) pour la légalité ; niveaux exacts de Jaune retenus depuis pret/pokeyellow"
))
P9B["y_group_discrep_rewritten"] += 1

# availability yellow
def _av_remove9b(form, ver, status):
    global _av_rows9b
    n0 = len(_av_rows9b)
    _av_rows9b = [r for r in _av_rows9b if not (r[0] == form and r[1] == ver and r[2] == status)]
    assert len(_av_rows9b) == n0 - 1, f"lot 9b: availability to remove not found {form} {ver} {status}"
    rk = row_key(form, ver, status)
    citations[:] = [c for c in citations if not (c[0] == "availability" and c[1] == rk)]
    verifs[:] = [v for v in verifs if not (v[0] == "availability" and v[1] == rk)]
    discreps[:] = [d for d in discreps if not (d[0] == "availability" and d[1] == rk)]
    P9B["availability_removed"] += 1

def _av_add_gift9b(form, ver, dex):
    assert not any(r[0] == form and r[1] == ver and r[2] == "gift" for r in _av_rows9b), f"lot 9b: gift already present {form} {ver}"
    _av_rows9b.append([form, ver, "gift", None, dex])
    rk = row_key(form, ver, "gift")
    val = canon(["gift", None, dex])
    citations.append(("availability", rk, "*", _d_py_prizes9b, canon({"status": "gift", "detail": None}), 1))
    citations.append(("availability", rk, "*", _d_py_levels9b, canon({"status": "gift", "level": _py_prize_lv9b[form]}), 1))
    citations.append(("availability", rk, "*", _d_pkenc_9b, canon({"status": "gift", "detail": None}), 1))
    verifs.append(("availability", rk, "*", "game-data", sha256_text(val), sha256_text(f"pokeyellow:prize|pokeapi:prize-corner|{form}:{ver}")))
    P9B["availability_added"] += 1

_dex63_9b = next(r[4] for r in _av_rows9b if r[0] == "63" and r[1] == "yellow" and r[2] == "wild")
_dex137_9b = next(r[4] for r in _av_rows9b if r[0] == "137" and r[1] == "yellow" and r[2] == "trade-version-exclusive")
assert next(r[3] for r in _av_rows9b if r[0] == "137" and r[1] == "yellow" and r[2] == "trade-version-exclusive") == "from:rb"
assert next(r[3] for r in _av_rows9b if r[0] == "137" and r[1] == "yellow" and r[2] == "transfer") == "time-capsule:c,gs"
_av_add_gift9b("63", "yellow", _dex63_9b)
_av_remove9b("137", "yellow", "trade-version-exclusive")
_av_remove9b("137", "yellow", "transfer")
_av_add_gift9b("137", "yellow", _dex137_9b)

# ============================================================================= 2. xy — 9 échanges PNJ
_pk_loc_ident9b = {r["id"]: r["identifier"] for r in pcsv("locations")}
for _pid, _lid in (("587", "vaniville-town"), ("596", "santalune-city"), ("649", "snowbelle-city"), ("1052", "poke-pelago")):
    assert _pk_loc_ident9b.get(_pid) == _lid, f"lot 9b: pokeapi {_pid} -> {_pk_loc_ident9b.get(_pid)}"

_NEW_XY_LOCS9B = [("vaniville-town", 587, 6), ("santalune-city", 596, 18), ("snowbelle-city", 649, 94)]
for _lid, _pid, _idx in _NEW_XY_LOCS9B:
    assert _lid not in _have_locs9b, f"lot 9b: location already exists {_lid}"
    _en_name = PKX_LOCN["xy"]["en"][str(_idx)].strip()
    _loc_rows9b.append([_lid, "kalos", _pid])
    _area_rows9b.append([_lid, _lid, None])
    _have_locs9b.add(_lid)
    _have_areas9b.add(_lid)
    _rk = row_key(_lid)
    _obs_h = sha256_text(f"pkhex:xy:{_idx}")
    citations.append(("location", _rk, "*", d_pkxloc, canon({"met": [["xy", _idx, _en_name, "xy"]], "pokeapi_id": _pid}), 1))
    verifs.append(("location", _rk, "*", "game-data", sha256_text(canon({"id": _lid, "region": "kalos"})), _obs_h))
    citations.append(("location_area", _rk, "*", d_pkxloc, canon({"location": _lid}), 1))
    verifs.append(("location_area", _rk, "*", "game-data", sha256_text(canon({"id": _lid, "location": _lid})), _obs_h))
    _ensure_lg9b(_lid, "xy", d_pkxloc)
    for _lang in sorted(GL["xy"]):
        _raw = PKX_LOCN["xy"].get(_lang, {}).get(str(_idx), "").strip()
        _obs = [("pkhex", d_pkxloc, _raw)]
        if _lang in pk_locnames.get(_lid, {}):
            _obs.append(("pokeapi", d_pkln, pk_locnames[_lid][_lang]))
        for _gg in ("xy", None):
            _add_tr9b(_lid, _lang, _gg, _raw, _obs)
    P9B["locs_added"] += 1
assert sorted(GL["xy"]) == ["de", "en", "es", "fr", "it", "ja", "ko"], sorted(GL["xy"])

# Lieu synthétique kalos-hotels (is_official = 0, comme roaming-* du lot 8y)
_HOTEL_NAMES9B = {"fr": "Hôtels de Kalos", "en": "Kalos Hotels", "de": "Hotels von Kalos"}
assert "kalos-hotels" not in _have_locs9b
_loc_rows9b.append(["kalos-hotels", "kalos", None])
_area_rows9b.append(["kalos-hotels", "kalos-hotels", None])
_have_locs9b.add("kalos-hotels")
_have_areas9b.add("kalos-hotels")
_rk = row_key("kalos-hotels")
citations.append(("location", _rk, "*", _d_pkxenc6_9b, canon({"location": "kalos-hotels", "region": "kalos", "synthetic": True}), 1))
verifs.append(("location", _rk, "*", "manual", sha256_text(canon({"id": "kalos-hotels", "region": "kalos"})), sha256_text("lot9b:kalos-hotels")))
citations.append(("location_area", _rk, "*", _d_pkxenc6_9b, canon({"location": "kalos-hotels"}), 1))
verifs.append(("location_area", _rk, "*", "manual", sha256_text(canon({"id": "kalos-hotels", "location": "kalos-hotels"})), sha256_text("lot9b:kalos-hotels")))
_ensure_lg9b("kalos-hotels", "xy", _d_pkxenc6_9b)
for _lang in sorted(_HOTEL_NAMES9B):
    for _gg in ("xy", None):
        _add_tr9b("kalos-hotels", _lang, _gg, _HOTEL_NAMES9B[_lang], [("manual", _d_ser_xy_9b, _HOTEL_NAMES9B[_lang])], is_off=0)
P9B["locs_added"] += 1

for _lid in ("cyllage-city", "lumiose-city"):
    assert (_lid, "xy") in _lg_set9b, f"lot 9b: missing location_game {_lid} xy"

_pkx_xy_trades9b = {
    str(x["Species"]): x for x in json.load(open(DUMP / "encounters_6.json", encoding="utf-8"))
    if isinstance(x, dict) and x.get("_type") == "EncounterTrade6" and x.get("_table") == "Encounters6XY.TradeGift_XY"
}
assert set(_pkx_xy_trades9b) == {"129", "133", "83", "208", "625", "656", "650", "653", "280"}, sorted(_pkx_xy_trades9b)
for _s, _x in _pkx_xy_trades9b.items():
    assert _x["Shiny"] == "Never" and _x["Form"] == 0, _x

_XY_TRADES9B = [
    ("83", 10, "santalune-city"),
    ("208", 20, "cyllage-city"),
    ("625", 50, "snowbelle-city"),
    ("650", 5, "vaniville-town"),
    ("653", 5, "vaniville-town"),
    ("656", 5, "vaniville-town"),
    ("280", 5, "lumiose-city"),
    ("129", 5, "kalos-hotels"),
    ("133", 5, "kalos-hotels"),
]
_xy_groups9b = collections.defaultdict(list)
for _f, _lv, _lid in _XY_TRADES9B:
    assert int(_pkx_xy_trades9b[_f]["LevelMin"]) == _lv, f"lot 9b: PKHeX level mismatch {_f}"
    for _v in ("x", "y"):
        _xy_groups9b[(_lid, _v)].append((_f, _lv))

_extra_xy9b = {"placement": "pkhex+wikis"}
for (_lid, _v), _items in sorted(_xy_groups9b.items()):
    for _f, _lv in _items:
        _add_enc9b(_f, _v, _lid, "npc-trade", _lv, _lv, 1, _extra_xy9b)
        P9B["enc_xy_trade_added"] += 1
    _rows = [r for r in _enc_rows9b if r[3] == _lid and r[2] == _v and r[4] == "npc-trade"]
    assert len(_rows) == len(_items)
    _ch, _vh = _group_hash9b(_rows)
    _rk = row_key(_lid, _v, "npc-trade")
    citations.append(("encounter", _rk, "*", _d_pkxenc6_9b, canon({"n": len(_ch), "sha256": _vh}), 1))
    _fp = [f"pkhex:{_vh}"]
    for _sn, _wd in (("bulbapedia", _d_bp_trade_9b), ("serebii", _d_ser_xy_9b), ("pokepedia", _d_pp_ech_9b)):
        citations.append(("encounter", _rk, "*", _wd, canon({"location": _lid, "n": len(_ch)}), 1))
        _fp.append(f"{_sn}:{_lid}:{len(_ch)}")
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text("|".join(_fp))))
assert P9B["enc_xy_trade_added"] == 18, P9B["enc_xy_trade_added"]

# ============================================================================= 3. sm / usum — Magearna + Poké Loisir
for _g in ("sm", "usum"):
    assert ("hauoli-city--shopping-district", _g) in _lg_set9b
    assert "hauoli-city--shopping-district" in _have_areas9b
_e7_9b = json.load(open(DUMP / "encounters_7.json", encoding="utf-8"))
_mag9b = [x for x in _e7_9b if isinstance(x, dict) and x.get("_type") == "EncounterStatic7" and x.get("Species") == 801]
assert sorted(x["Version"] for x in _mag9b) == ["SM", "USUM"], _mag9b
assert all(x["LevelMin"] == 50 and x["LevelMax"] == 50 and x["Shiny"] == "Never" and x["Form"] == 0 for x in _mag9b)
for _v in ("sun", "moon", "ultra-sun", "ultra-moon"):
    _add_enc9b("801", _v, "hauoli-city--shopping-district", "gift", 50, 50, 1, None)
    _rows = [r for r in _enc_rows9b if r[3] == "hauoli-city--shopping-district" and r[2] == _v and r[4] == "gift"]
    assert len(_rows) == 1
    _ch, _vh = _group_hash9b(_rows)
    _rk = row_key("hauoli-city--shopping-district", _v, "gift")
    citations.append(("encounter", _rk, "*", _d_pkxenc7_9b, canon({"n": len(_ch), "sha256": _vh}), 1))
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text(f"pkhex:{_vh}")))
    P9B["enc_magearna_added"] += 1
assert P9B["enc_magearna_added"] == 4

# Poké Loisir : lieu + traductions
_SM_TXT_DIR9B = pathlib.Path("/workspace/pokedata-src/pkhex/PKHeX.Core/Resources/text/locations/gen7")
_sm_txt_docs9b, _sm_txt_lines9b = {}, {}
for _lang in sorted(GL["sm"]):
    _p = _SM_TXT_DIR9B / f"text_sm_30000_{_lang}.txt"
    assert _p.exists(), f"lot 9b: missing {_p}"
    _sm_txt_docs9b[_lang] = doc(
        "pkhex",
        f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/locations/gen7/text_sm_30000_{_lang}.txt",
        "26.10.18",
        file_sha(_p),
    )
    _sm_txt_lines9b[_lang] = _p.read_text(encoding="utf-8-sig").splitlines()
_PELAGO_IDX9B = 30016 - 30000
_PELAGO_EXPECT9B = {"fr": "Poké Loisir", "en": "Poké Pelago", "de": "Pokémon-Resort", "es": "Poké Resort", "it": "Poké Resort",
                    "ja": "ポケリゾート", "ko": "포켓리조트", "zh-Hans": "宝可度假地", "zh-Hant": "度假勝地"}
assert sorted(GL["sm"]) == sorted(_PELAGO_EXPECT9B) and sorted(GL["usum"]) == sorted(_PELAGO_EXPECT9B)
assert "poke-pelago" not in _have_locs9b
_loc_rows9b.append(["poke-pelago", "alola", 1052])
_area_rows9b.append(["poke-pelago", "poke-pelago", None])
_have_locs9b.add("poke-pelago")
_have_areas9b.add("poke-pelago")
_rk = row_key("poke-pelago")
_obs_h = sha256_text("pkhex:sm:30016")
citations.append(("location", _rk, "*", _sm_txt_docs9b["en"], canon({"met": [["sm", 30016, "Poké Pelago", "text_sm_30000"]], "pokeapi_id": 1052}), 1))
verifs.append(("location", _rk, "*", "game-data", sha256_text(canon({"id": "poke-pelago", "region": "alola"})), _obs_h))
citations.append(("location_area", _rk, "*", _sm_txt_docs9b["en"], canon({"location": "poke-pelago"}), 1))
verifs.append(("location_area", _rk, "*", "game-data", sha256_text(canon({"id": "poke-pelago", "location": "poke-pelago"})), _obs_h))
_ensure_lg9b("poke-pelago", "sm", _sm_txt_docs9b["en"])
_ensure_lg9b("poke-pelago", "usum", _sm_txt_docs9b["en"])
for _lang in sorted(_PELAGO_EXPECT9B):
    _t = _sm_txt_lines9b[_lang][_PELAGO_IDX9B].strip()
    assert _t == _PELAGO_EXPECT9B[_lang], f"lot 9b: pelago name {_lang}: {_t!r}"
    _obs = [("pkhex", _sm_txt_docs9b[_lang], _t)]
    if _lang in pk_locnames.get("poke-pelago", {}):
        _obs.append(("pokeapi", d_pkln, pk_locnames["poke-pelago"][_lang]))
    for _gg in ("sm", "usum", None):
        _add_tr9b("poke-pelago", _lang, _gg, _t, _obs)
P9B["locs_added"] += 1

_PEL_VER9B = {"SN": "sun", "MN": "moon", "US": "ultra-sun", "UM": "ultra-moon"}
_pel9b = collections.defaultdict(lambda: [999, 0])
_pel_slots9b = collections.Counter()
for _x in _e7_9b:
    if isinstance(_x, dict) and _x.get("_type") == "EncounterSlot7" and _x.get("Location") == 30016:
        assert _x["Form"] == 0 and not _x.get("IsEgg"), _x
        _v = _PEL_VER9B[_x["Version"]]
        _e = _pel9b[(str(_x["Species"]), _v)]
        _e[0] = min(_e[0], int(_x["LevelMin"]))
        _e[1] = max(_e[1], int(_x["LevelMax"]))
        _pel_slots9b[_x["Version"]] += 1
_pel_species9b = collections.defaultdict(set)
for (_s, _v) in _pel9b:
    _pel_species9b[_v].add(_s)
assert {v: len(s) for v, s in _pel_species9b.items()} == {"sun": 25, "moon": 25, "ultra-sun": 25, "ultra-moon": 25}
assert "627" in _pel_species9b["sun"] and "627" not in _pel_species9b["moon"]
assert "629" in _pel_species9b["moon"] and "629" not in _pel_species9b["sun"]
assert "228" in _pel_species9b["ultra-sun"] and "228" not in _pel_species9b["ultra-moon"]
assert "309" in _pel_species9b["ultra-moon"] and "309" not in _pel_species9b["ultra-sun"]
assert len(_pel9b) == 100, len(_pel9b)

for (_s, _v), (_lo, _hi) in sorted(_pel9b.items(), key=lambda kv: (kv[0][1], int(kv[0][0]))):
    _add_enc9b(_s, _v, "poke-pelago", "gift", _lo, _hi, 0, None)
    P9B["enc_pelago_added"] += 1
for _v in ("sun", "moon", "ultra-sun", "ultra-moon"):
    _rows = [r for r in _enc_rows9b if r[3] == "poke-pelago" and r[2] == _v and r[4] == "gift"]
    assert len(_rows) == 25
    _ch, _vh = _group_hash9b(_rows)
    _rk = row_key("poke-pelago", _v, "gift")
    citations.append(("encounter", _rk, "*", _d_pkxenc7_9b, canon({"n": len(_ch), "sha256": _vh}), 1))
    verifs.append(("encounter", _rk, "*", "game-data", _vh, sha256_text(f"pkhex:{_vh}")))
assert P9B["enc_pelago_added"] == 100, P9B["enc_pelago_added"]

# ============================================================================= Commit tables & invariants
assert P9B["enc_y_casino_added"] == 2
assert P9B["locs_added"] == 5, P9B["locs_added"]
assert P9B["location_game_added"] == 6, P9B["location_game_added"]
assert P9B["loc_tr_added"] == 42 + 6 + 27, P9B["loc_tr_added"]
assert P9B["availability_added"] == 2 and P9B["availability_removed"] == 2

_loc_rows9b.sort(key=lambda r: r[0])
_area_rows9b.sort(key=lambda r: r[0])
_lg_rows9b.sort(key=lambda r: (r[0], r[1]))
_av_rows9b.sort(key=lambda r: (r[1], r[0], r[2]))
out["location"] = (out["location"][0], _loc_rows9b)
out["location_area"] = (out["location_area"][0], _area_rows9b)
out["location_game"] = (out["location_game"][0], _lg_rows9b)
out["encounter"] = (out["encounter"][0], _enc_rows9b)
out["availability"] = (out["availability"][0], _av_rows9b)
out["translation"] = (out["translation"][0], tr_rows)

assert all(r[7] is None for r in _enc_rows9b), "lot 9b: rate_pct must remain NULL!"
_all_loc_ids9b = {r[0] for r in _loc_rows9b}
_has_fr9b = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "fr" and r[4] is None}
_has_en9b = {r[1] for r in tr_rows if r[0] == "location" and r[2] == "name" and r[3] == "en" and r[4] is None}
assert _all_loc_ids9b == _has_fr9b, f"lot 9b: missing fr on {sorted(_all_loc_ids9b - _has_fr9b)}"
assert _all_loc_ids9b == _has_en9b, f"lot 9b: missing en on {sorted(_all_loc_ids9b - _has_en9b)}"
_ver_to_game9b = {r[0]: r[1] for r in out["version"][1]}
_loc_of_area9b = {r[0]: r[1] for r in _area_rows9b}
for _r in _enc_rows9b:
    if _r[3] in ("poke-pelago", "kalos-hotels", "vaniville-town", "santalune-city", "snowbelle-city"):
        assert (_loc_of_area9b[_r[3]], _ver_to_game9b[_r[2]]) in _lg_set9b, f"lot 9b: missing location_game for {_r}"

print("phase9b", json.dumps(dict(sorted(P9B.items())), ensure_ascii=False))
