# Phase 4, lot 4d: Pokémon GO, delta from a second GAME_MASTER photo (alexelgt mirror, 2026-12-08), game data only, schema 1.7.0 unchanged.
# Only the rows asked for are re-dated; everything else keeps the 2026-11-30 photo (lot 4a). A row that changes is closed (valid_to = the day
# before the new photo) and a new row opens at the new photo's date; a new row only opens one. Not applied here (listed in docs/plan.md §40):
# the other movepool additions and PvP rebalancings of the photo, Silvally / Multi-Attack and the 2027 Pikachu costumes (not official), the Mega
# Glalie move (not in the photo yet), Dynamax / Gigantamax forms and shiny flags (not in the GAME_MASTER).
#   1. Pyukumuku: SOAK_FAST joins its quick moves (go_learnset).
#   2. Mega Slowbro: its exclusive charged move (go_move, go_move_stats, go_pokemon.extra.mega_move).
#   3. Mega Clefable: its exclusive move changes (PvE power 160 -> 192): old row closed, new row opened.
#   4. Winter 2026 costumes (Tangela, Tangrowth, Paldean Wooper, Clodsire): form, go_pokemon, go_learnset, go_costume. No release row, date or
#      shiny flag: the GAME_MASTER has none and the wikis are not updated yet (same rule as lot 4c).
import datetime as _dt

_dm = MAN["go-gm:alexelgt:delta"]
GMD = {t["templateId"]: t["data"] for t in json.load(open(ROOT / _dm["path"], encoding="utf-8"))}
d_gmd = doc("go-gm", f"{_dm['url']} (uploadTime {_dm['timestamp_ms']})", _dm["revision"], _dm["sha256"])
GMD_DATE = _dt.datetime.fromtimestamp(_dm["timestamp_ms"] / 1000, _dt.timezone.utc).strftime("%Y-%m-%d")
GMD_PREV = (_dt.date.fromisoformat(GMD_DATE) - _dt.timedelta(days=1)).isoformat()   # valid_to of a closed row
P4D = collections.defaultdict(collections.Counter)
_D4D = len(discreps)


def _rehash(table, rk, row):
    for i, v in enumerate(verifs):
        if v[0] == table and v[1] == rk:
            verifs[i] = (v[0], v[1], v[2], v[3], sha256_text(canon(row)), v[5])
            return
    raise AssertionError((table, rk))


def _close(table, cols, key, new_row_fn, note, obs_new, old_obs_val):
    """Close the open row of `table` whose first column(s) equal `key`; open the replacement row. Returns (old, new) as lists."""
    rows = out[table][1]
    i = next(i for i, r in enumerate(rows) if list(r[:len(key)]) == list(key) and r[cols.index("valid_to")] is None)
    old = list(rows[i]); old_rk = row_key(*key, old[cols.index("valid_from")])
    new = new_row_fn(list(old))
    new[cols.index("valid_from")] = GMD_DATE; new[cols.index("valid_to")] = None
    old[cols.index("valid_to")] = GMD_PREV
    rows[i] = old; _rehash(table, old_rk, old)
    rows.append(new)
    obs = [("go-gm", d_gmd, obs_new, True), ("go-gm", d_gm, old_obs_val, False)]
    p4_record(table, row_key(*key, GMD_DATE), new, "game-data", obs, note=note)
    P4D[table]["closed"] += 1; P4D[table]["opened"] += 1
    return old, new


# 1. Pyukumuku: Soak joins its quick moves --------------------------------------------------------------------------------------------
_p = GMD["V0771_POKEMON_PYUKUMUKU_NORMAL"]["pokemonSettings"]
assert "SOAK_FAST" in _p["quickMoves"] and "SOAK_FAST" in GO_MOVES
assert not any(r[0] == "771" and r[1] == "SOAK_FAST" for r in out["go_learnset"][1])
_row = ["771", "SOAK_FAST", "normal", GMD_DATE, None]
out["go_learnset"][1].append(_row)
p4_record("go_learnset", row_key("771", "SOAK_FAST", GMD_DATE), _row, "game-data", [("go-gm", d_gmd, {"list": "normal", "template": "V0771_POKEMON_PYUKUMUKU_NORMAL", "quickMoves": _p["quickMoves"]}, True)])
P4D["go_learnset"]["pyukumuku"] += 1

# 2. Mega Slowbro move ------------------------------------------------------------------------------------------------------------------
_mid = "TEMP_EVOLUTION_MEGA_V0080_POKEMON_SLOWBRO"
_vm = GMD["VM_MOVE_" + _mid]["moveSettings"]
assert _mid not in GO_MOVES
_base = next(r[1] for r in out["go_move"][1] if r[0] == "CHILLING_WATER")           # same vfxName (chilling_water) as the regular move
out["go_move"][1].append([_mid, _base, "charged"]); GO_MOVES.add(_mid)
p4_record("go_move", row_key(_mid), [_mid, _base, "charged"], "game-data", [("go-gm", d_gmd, {"template": "VM_MOVE_" + _mid, "vfx": _vm.get("vfxName"), "kind": "charged"}, True)])
_ms = {"go_move_id": _mid, "valid_from": GMD_DATE, "valid_to": None, "type_id": GO_TYPE.get(_vm["pokemonType"]), "pve_power": int(_vm["power"]),
       "pve_energy": _vm["energyDelta"], "pve_duration_ms": _vm["durationMs"], "pve_damage_window_start_ms": _vm["damageWindowStartMs"],
       "pve_damage_window_end_ms": _vm["damageWindowEndMs"], "pvp_power": None, "pvp_energy": None, "pvp_turns": None, "pvp_buffs": None}
_msr = [_ms[c] for c in GMS_COLS]
out["go_move_stats"][1].append(_msr)
p4_record("go_move_stats", row_key(_mid, GMD_DATE), _msr, "game-data", [("go-gm", d_gmd, {"template": "VM_MOVE_" + _mid, **_vm}, True)])
P4D["go_move_stats"]["slowbro_move"] += 1
_ov = next(o for o in GMD["V0080_POKEMON_SLOWBRO_NORMAL"]["pokemonSettings"]["tempEvoOverrides"] if o["tempEvoId"] == "TEMP_EVOLUTION_MEGA")
assert _ov["specialMove"] == _mid
_ci = GP_COLS.index("extra")
_close("go_pokemon", GP_COLS, ("80-mega",), lambda r: r[:_ci] + [canon({**json.loads(r[_ci]), "mega_move": _mid})] + r[_ci + 1:],
       "la Méga-Slowbro gagne son attaque exclusive", {"template": "V0080_POKEMON_SLOWBRO_NORMAL", "mega_move": _mid},
       {"template": "V0080_POKEMON_SLOWBRO_NORMAL", "mega_move": None})
# PvP side seen in the photo (not published, as for the other Mega moves): power 45, energy -40, target attack -1 (chance 1.0)
_cm = GMD["COMBAT_VM_MOVE_" + _mid]["combatMove"]
P4D["observed"]["slowbro_pvp"] = {"power": _cm["power"], "energy": _cm["energyDelta"], "buffs": _cm.get("buffs")}

# 3. Mega Clefable move: PvE power 160 -> 192 ---------------------------------------------------------------------------------------------
_cid = "TEMP_EVOLUTION_MEGA_V0036_POKEMON_CLEFABLE"
_vc = GMD["VM_MOVE_" + _cid]["moveSettings"]
_pi = GMS_COLS.index("pve_power")
_old_c, _new_c = _close("go_move_stats", GMS_COLS, (_cid,), lambda r: r[:_pi] + [int(_vc["power"])] + r[_pi + 1:],
                        "rééquilibrage entre les photos du GAME_MASTER (2026-11-30 : 160, 2026-12-08 : 192)",
                        {"template": "VM_MOVE_" + _cid, "power": _vc["power"], "energyDelta": _vc["energyDelta"]},
                        {"power": 160})
assert _new_c[_pi] == 192 and _old_c[_pi] == 160

# 4. Winter 2026 costumes -----------------------------------------------------------------------------------------------------------------
_fh = out["form"][0]
_default = {int(f["species_id"]): fid for fid, f in FORMS.items() if str(f["is_default"]) == "1"}
_sort0 = max(int(f["sort_order"]) for f in FORMS.values() if f["introduced_game_id"] == "go") + 1
_used = set(FORMS)
NEWD = {}
for t in ("V0114_POKEMON_TANGELA_WINTER_2026_01", "V0465_POKEMON_TANGROWTH_WINTER_2026_01", "V0194_POKEMON_WOOPER_PALDEA_WINTER_2026_01", "V0980_POKEMON_CLODSIRE_WINTER_2026_01"):
    assert t in GMD and not any(t == r[3] for r in out["go_pokemon"][1])
    m = re.fullmatch(r"V(\d{4})_POKEMON_[A-Z]+_(.+)", t); dex, suf = int(m.group(1)), m.group(2)
    fid = f"{dex}-{re.sub('[^a-z0-9]', '', suf.lower())}"
    slug = f"{SP_SLUG[dex]}-{re.sub('[^a-z0-9]+', '-', suf.lower()).strip('-')}"
    base = f"{dex}-paldea" if suf.startswith("PALDEA") and f"{dex}-paldea" in FORMS else _default[dex]
    assert fid not in _used and slug not in {f["slug"] for f in FORMS.values()}, fid
    _used.add(fid)
    ek = "".join(x.capitalize() for x in re.sub(r"^PALDEA_", "", suf).split("_"))
    NEWD[fid] = {"template": t, "dex": dex, "suffix": suf, "slug": slug, "base": base, "event_key": ek}
for i, (fid, n) in enumerate(sorted(NEWD.items(), key=lambda kv: (kv[1]["dex"], kv[0]))):
    row = [fid, n["dex"], n["slug"], "go-costume", 0, 0, n["base"], "go", _sort0 + i, None, None, None]
    out["form"][1].append(row); FORMS[fid] = dict(zip(_fh, row)); forms_of[n["dex"]].append(fid)
    p4_record("form", row_key(fid), row, "game-data", [("go-gm", d_gmd, {"template": n["template"]}, True)])
    out["external_id"][1].append(["form", fid, "slug", n["slug"]]); out["external_id"][1].append(["form", fid, "go-template", n["template"]])
    P4D["form"]["go-costume"] += 1
for fid, n in sorted(NEWD.items()):
    t = n["template"]; p_ = GMD[t]["pokemonSettings"]; st_ = p_["stats"]
    t1, t2 = _types(p_.get("type"), p_.get("type2")); third, sh_, enc = p_.get("thirdMove", {}), p_.get("shadow", {}), p_.get("encounter", {})
    row = {"form_id": fid, "valid_from": GMD_DATE, "valid_to": None, "template_id": t, "base_atk": st_["baseAttack"], "base_def": st_["baseDefense"],
           "base_sta": st_["baseStamina"], "type1_id": t1, "type2_id": t2, "buddy_km": p_.get("kmBuddyDistance"), "candy_to_evolve": p_.get("candyToEvolve"),
           "third_move_stardust": third.get("stardustToUnlock"), "third_move_candy": third.get("candyToUnlock"),
           "purify_stardust": sh_.get("purificationStardustNeeded"), "purify_candy": sh_.get("purificationCandyNeeded"),
           "base_capture_rate": enc.get("baseCaptureRate"), "base_flee_rate": enc.get("baseFleeRate"), "extra": None,
           "is_tradable": 1 if p_.get("isTradable") else 0, "is_transferable": 1 if p_.get("isTransferable") else 0}
    out["go_pokemon"][1].append([row[c] for c in GP_COLS])
    p4_record("go_pokemon", row_key(fid, GMD_DATE), [row[c] for c in GP_COLS], "game-data",
              [("go-gm", d_gmd, {"atk": row["base_atk"], "def": row["base_def"], "sta": row["base_sta"], "types": [t1, t2], "template": t}, True)])
    P4D["go_pokemon"]["go-costume"] += 1
    gm_ = {}
    for k, st in (("quickMoves", "normal"), ("cinematicMoves", "normal"), ("eliteQuickMove", "elite"), ("eliteCinematicMove", "elite")):
        for mid in p_.get(k, []) or []:
            if mid in GO_MOVES and mid not in gm_: gm_[mid] = st
    for mid, st in sorted(gm_.items()):
        r_ = [fid, mid, st, GMD_DATE, None]; out["go_learnset"][1].append(r_)
        p4_record("go_learnset", row_key(fid, mid, GMD_DATE), r_, "game-data", [("go-gm", d_gmd, {"list": st, "template": t}, True)]); P4D["go_learnset"][st] += 1
    cr = [fid, n["event_key"], None, None]; out["go_costume"][1].append(cr)
    p4_record("go_costume", row_key(fid), cr, "game-data", [("go-gm", d_gmd, {"template": t, "event_key": n["event_key"]}, True)])
    discreps.append(("go_costume", row_key(fid), "first_seen", canon(None), "open", canon([]),
                     "date de sortie et chromatique absents du GAME_MASTER du 2026-12-08 ; en attente de deux wikis (règle du lot 4c)"))
    P4D["go_costume"]["rows"] += 1

# settings: the second photo ------------------------------------------------------------------------------------------------------------
for k, v, u in (("gm.delta_date", GMD_DATE, None), ("gm.delta_upload_ms", _dm["timestamp_ms"], "ms")):
    r_ = [k, GMD_DATE, None, canon(v), u]; out["go_setting"][1].append(r_)
    p4_record("go_setting", row_key(k, GMD_DATE), r_, "game-data", [("go-gm", d_gmd, {"key": k, "value": v}, True)])

P4D["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in discreps[_D4D:])
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P4D.items()}, open(ROOT / "reports/phase4d-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase4d", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P4D.items()}, ensure_ascii=False, default=list))
