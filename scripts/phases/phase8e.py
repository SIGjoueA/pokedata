# Phase 8, lot 8e: Pokémon GO, delta from the 2026-12-19 GAME_MASTER photo (alexelgt mirror, commit 2e812455a415, uploadTime 1797673003063),
# game data only, schema 1.12.0 unchanged. Only official items (go-inbox.md) that fit the current schema are published:
#   1. Mega Froslass (478-mega, V0478_POKEMON_FROSLASS_NORMAL TEMP_EVOLUTION_MEGA): go_pokemon, exclusive charged move
#      TEMP_EVOLUTION_MEGA_V0478_POKEMON_FROSLASS (go_move + go_move_stats, PvE only, same convention as Mega Slowbro in lot 4d),
#      and the 5 go_mega_level rows MEGA_EVOLUTION_LEVEL_0..4_V0478_POKEMON_FROSLASS (lot 4f convention).
#   2. Armor Cannon (V0617_MOVE_ARMOR_CANNON) and Bitter Blade (V0618_MOVE_BITTER_BLADE): go_move + go_move_stats (PvE + PvP + buffs;
#      linked to armor-cannon / bitter-blade in move; no go_learnset for Armarouge/Ceruledge yet as absent from the GM).
#   3. Mega Clefable (V0036_POKEMON_CLEFABLE) fixes in the same photo:
#      - VM_MOVE_TEMP_EVOLUTION_MEGA_V0036_POKEMON_CLEFABLE: PvE power 192 -> 160 (old row closed at 2026-12-18, new opened at 2026-12-19).
#      - MEGA_EVOLUTION_LEVEL_4_V0036_POKEMON_CLEFABLE: self_cp_boost_additional_level 10 -> 2 (old row closed at 2026-12-18, new opened at 2026-12-19).
# Not published here (listed in docs/plan.md §64): Alola Circuit (Silvally, Multi-Attack, Memory Shards), Mega Glalie / Ice Beam+,
# costumes / Dynamax / Gigantamax / Pyukumuku raids / Armarouge & Ceruledge learnsets absent from this GAME_MASTER.
import datetime as _dt

_dm8e = MAN["go-gm:alexelgt:2026-12-19"]
GM8E = {t["templateId"]: t["data"] for t in json.load(open(ROOT / _dm8e["path"], encoding="utf-8"))}
d_gm8e = doc("go-gm", f"{_dm8e['url']} (uploadTime {_dm8e['timestamp_ms']})", _dm8e["revision"], _dm8e["sha256"])
GM8E_DATE = _dt.datetime.fromtimestamp(_dm8e["timestamp_ms"] / 1000, _dt.timezone.utc).strftime("%Y-%m-%d")
GM8E_PREV = (_dt.date.fromisoformat(GM8E_DATE) - _dt.timedelta(days=1)).isoformat()
P8E = collections.defaultdict(collections.Counter)
_D8E = len(discreps)


def _close8e(table, cols, key, new_row_fn, note, obs_new, old_obs_val, old_doc=d_gmd):
    """Close the open row of table matching key at GM8E_PREV; open replacement row at GM8E_DATE."""
    rows = out[table][1]
    i = next(i for i, r in enumerate(rows) if list(r[:len(key)]) == list(key) and r[cols.index("valid_to")] is None)
    old = list(rows[i]); old_rk = row_key(*key, old[cols.index("valid_from")])
    new = new_row_fn(list(old))
    new[cols.index("valid_from")] = GM8E_DATE; new[cols.index("valid_to")] = None
    old[cols.index("valid_to")] = GM8E_PREV
    rows[i] = old; _rehash(table, old_rk, old)
    rows.append(new)
    obs = [("go-gm", d_gm8e, obs_new, True), ("go-gm", old_doc, old_obs_val, False)]
    p4_record(table, row_key(*key, GM8E_DATE), new, "game-data", obs, note=note)
    P8E[table]["closed"] += 1; P8E[table]["opened"] += 1
    return old, new


# 1. Mega Froslass (478-mega) -------------------------------------------------------------------------------------------------------------
assert "478-mega" in FORMS
assert not any(r[0] == "478-mega" for r in out["go_pokemon"][1])
_ftpl = "V0478_POKEMON_FROSLASS_NORMAL"
_fp = GM8E[_ftpl]["pokemonSettings"]
_fov = next(o for o in _fp["tempEvoOverrides"] if o["tempEvoId"] == "TEMP_EVOLUTION_MEGA")
_fbr = next(b for b in _fp["evolutionBranch"] if b.get("temporaryEvolution") == "TEMP_EVOLUTION_MEGA")
_fmid = _fov["specialMove"]
assert _fmid == "TEMP_EVOLUTION_MEGA_V0478_POKEMON_FROSLASS" and _fmid not in GO_MOVES
_ft1, _ft2 = _types(_fov.get("typeOverride1") or _fp.get("type"), _fov.get("typeOverride2") if "typeOverride1" in _fov else _fp.get("type2"))
_fex = {k2: _fbr[k1] for k1, k2 in (("temporaryEvolutionEnergyCost", "mega_energy_cost"),
                                    ("temporaryEvolutionEnergyCostSubsequent", "mega_energy_cost_subsequent")) if k1 in _fbr}
_fex["mega_move"] = _fmid
_fex["temp_evolution"] = "TEMP_EVOLUTION_MEGA"
_fgp = {"form_id": "478-mega", "valid_from": GM8E_DATE, "valid_to": None, "template_id": _ftpl,
        "base_atk": _fov["stats"]["baseAttack"], "base_def": _fov["stats"]["baseDefense"], "base_sta": _fov["stats"]["baseStamina"],
        "type1_id": _ft1, "type2_id": _ft2, "buddy_km": None, "candy_to_evolve": None, "third_move_stardust": None,
        "third_move_candy": None, "purify_stardust": None, "purify_candy": None, "base_capture_rate": None, "base_flee_rate": None,
        "extra": canon(_fex), "is_tradable": None, "is_transferable": None}
_fgpr = [_fgp[c] for c in GP_COLS]
out["go_pokemon"][1].append(_fgpr)
p4_record("go_pokemon", row_key("478-mega", GM8E_DATE), _fgpr, "game-data",
          [("go-gm", d_gm8e, {"atk": _fgp["base_atk"], "def": _fgp["base_def"], "sta": _fgp["base_sta"],
                              "types": [_ft1, _ft2], "template": _ftpl, "mega_move": _fmid}, True)])
P8E["go_pokemon"]["mega_froslass"] += 1

# Mega Froslass exclusive charged move (same convention as Mega Slowbro in lot 4d: move_id from base vfx move, PvE only)
_fvm = GM8E["VM_MOVE_" + _fmid]["moveSettings"]
_fbase = next(r[1] for r in out["go_move"][1] if r[0] == "WEATHER_BALL_ICE")   # same vfxName (weather_ball_ice)
out["go_move"][1].append([_fmid, _fbase, "charged"]); GO_MOVES.add(_fmid)
p4_record("go_move", row_key(_fmid), [_fmid, _fbase, "charged"], "game-data",
          [("go-gm", d_gm8e, {"template": "VM_MOVE_" + _fmid, "vfx": _fvm.get("vfxName"), "kind": "charged"}, True)])
_fms = {"go_move_id": _fmid, "valid_from": GM8E_DATE, "valid_to": None, "type_id": GO_TYPE[_fvm["pokemonType"]],
        "pve_power": int(round(_fvm["power"])), "pve_energy": _fvm["energyDelta"], "pve_duration_ms": _fvm["durationMs"],
        "pve_damage_window_start_ms": _fvm["damageWindowStartMs"], "pve_damage_window_end_ms": _fvm["damageWindowEndMs"],
        "pvp_power": None, "pvp_energy": None, "pvp_turns": None, "pvp_buffs": None}
_fmsr = [_fms[c] for c in GMS_COLS]
out["go_move_stats"][1].append(_fmsr)
p4_record("go_move_stats", row_key(_fmid, GM8E_DATE), _fmsr, "game-data",
          [("go-gm", d_gm8e, {"template": "VM_MOVE_" + _fmid, **_fvm}, True)])
P8E["go_move"]["mega_froslass"] += 1; P8E["go_move_stats"]["mega_froslass"] += 1
_fcm = GM8E["COMBAT_VM_MOVE_" + _fmid]["combatMove"]
P8E["observed"]["froslass_pvp"] = {"power": _fcm["power"], "energy": _fcm["energyDelta"], "buffs": _fcm.get("buffs")}

# Mega Froslass go_mega_level (levels 0..4, lot 4f convention)
for _lvl in range(5):
    _t = f"MEGA_EVOLUTION_LEVEL_{_lvl}_V0478_POKEMON_FROSLASS"
    assert _t in GM8E and not any(r[0] == _t for r in out["go_mega_level"][1]), _t
    _s = GM8E[_t]["megaEvoLevelSettings"]
    assert set(_s) <= _KNOWN and _s.get("level", 0) == _lvl and _s["pokemonId"] == "FROSLASS", _t
    _pr, _cd, _ef = _s["progression"], _s["cooldown"], _s["effects"]
    assert set(_pr) <= {"pointsRequired", "pointsLimitPerPeriod", "pointsPerMegaEvoAction"}
    assert set(_cd) <= {"durationMs", "bypassCostInitial", "bypassCostRoundingValue"}
    assert set(_ef) <= {"differentTypeAttackBoost", "sameTypeAttackBoost", "sameTypeExtraCatchCandy",
                        "sameTypeExtraCatchXp", "sameTypeExtraCatchCandyXlChance", "selfCpBoostAdditionalLevel"}
    _ex = {"ftue_expiration_ms": int(_s["ftueExpirationTimestamp"])} if "ftueExpirationTimestamp" in _s else None
    _ml = {"template_id": _t, "valid_from": GM8E_DATE, "valid_to": None, "species_id": 478, "level": _lvl,
           "points_required": _pr.get("pointsRequired"), "points_per_mega_evolution": _pr.get("pointsPerMegaEvoAction"),
           "points_limit_per_period": _pr.get("pointsLimitPerPeriod"),
           "cooldown_ms": int(_cd["durationMs"]) if "durationMs" in _cd else None,
           "cooldown_bypass_cost": _cd.get("bypassCostInitial"), "cooldown_bypass_rounding": _cd.get("bypassCostRoundingValue"),
           "mega_energy_cost_per_point": _s.get("megaEnergyCostPerPoint"), "mega_energy_cost_to_unlock": _s.get("megaEnergyCostToUnlock"),
           "same_type_attack_boost": _ef.get("sameTypeAttackBoost"), "different_type_attack_boost": _ef.get("differentTypeAttackBoost"),
           "same_type_extra_catch_candy": _ef.get("sameTypeExtraCatchCandy"), "same_type_extra_catch_xp": _ef.get("sameTypeExtraCatchXp"),
           "same_type_extra_catch_xl_chance": _ef.get("sameTypeExtraCatchCandyXlChance"),
           "self_cp_boost_additional_level": _ef.get("selfCpBoostAdditionalLevel"), "extra": canon(_ex) if _ex else None}
    _mlr = [_ml[c] for c in ML_COLS]
    out["go_mega_level"][1].append(_mlr)
    p4_record("go_mega_level", row_key(_t, GM8E_DATE), _mlr, "game-data", [("go-gm", d_gm8e, {"template": _t, **_s}, True)])
    P8E["go_mega_level"]["froslass"] += 1

# 2. Armor Cannon & Bitter Blade (Charcadet Community Day, Jan 16 2027) -------------------------------------------------------------------
for _tid, _mid, _slug in (
    ("V0617_MOVE_ARMOR_CANNON", "ARMOR_CANNON", "armor-cannon"),
    ("V0618_MOVE_BITTER_BLADE", "BITTER_BLADE", "bitter-blade"),
):
    assert _mid not in GO_MOVES and _tid in GM8E and ("COMBAT_" + _tid) in GM8E, _mid
    _ms = GM8E[_tid]["moveSettings"]; _cm = GM8E["COMBAT_" + _tid]["combatMove"]
    _mv = next(int(r[0]) for r in out["move"][1] if r[1] == _slug)
    _num = int(re.match(r"^V(\d{4})_", _tid).group(1))
    _gm_row = [_mid, _mv, "charged"]
    out["go_move"][1].append(_gm_row); GO_MOVES.add(_mid)
    p4_record("go_move", row_key(_mid), _gm_row, "game-data",
              [("go-gm", d_gm8e, {"id": _mid, "number": _num, "kind": "charged", "main_series_move": _slug}, True)])
    _st = {"type_id": GO_TYPE[_ms["pokemonType"]], "pve_power": int(round(_ms["power"])), "pve_energy": _ms["energyDelta"],
           "pve_duration_ms": _ms["durationMs"], "pve_damage_window_start_ms": _ms["damageWindowStartMs"],
           "pve_damage_window_end_ms": _ms["damageWindowEndMs"],
           "pvp_power": int(round(_cm["power"])), "pvp_energy": _cm["energyDelta"], "pvp_turns": None,
           "pvp_buffs": canon(_cm["buffs"]) if _cm.get("buffs") else None}
    _st_row = [dict(_st, go_move_id=_mid, valid_from=GM8E_DATE, valid_to=None)[c] for c in GMS_COLS]
    out["go_move_stats"][1].append(_st_row)
    p4_record("go_move_stats", row_key(_mid, GM8E_DATE), _st_row, "game-data", [("go-gm", d_gm8e, _st, True)])
    P8E["go_move"]["charcadet_cd"] += 1; P8E["go_move_stats"]["charcadet_cd"] += 1

# 3. Mega Clefable fixes (PvE power 192 -> 160; Mega level 4 self_cp_boost_additional_level 10 -> 2) --------------------------------------
_cid8e = "TEMP_EVOLUTION_MEGA_V0036_POKEMON_CLEFABLE"
_vc8e = GM8E["VM_MOVE_" + _cid8e]["moveSettings"]
_pi8e = GMS_COLS.index("pve_power")
_old_c8e, _new_c8e = _close8e(
    "go_move_stats", GMS_COLS, (_cid8e,),
    lambda r: r[:_pi8e] + [int(round(_vc8e["power"]))] + r[_pi8e + 1:],
    "rééquilibrage entre les photos du GAME_MASTER (2026-12-08 : 192, 2026-12-19 : 160)",
    {"template": "VM_MOVE_" + _cid8e, "power": _vc8e["power"], "energyDelta": _vc8e["energyDelta"]},
    {"power": 192},
)
assert _old_c8e[_pi8e] == 192 and _new_c8e[_pi8e] == 160

_cl4 = "MEGA_EVOLUTION_LEVEL_4_V0036_POKEMON_CLEFABLE"
_cs4 = GM8E[_cl4]["megaEvoLevelSettings"]
_ci8e = ML_COLS.index("self_cp_boost_additional_level")
_new_cp_boost = _cs4["effects"]["selfCpBoostAdditionalLevel"]
_old_ml4, _new_ml4 = _close8e(
    "go_mega_level", ML_COLS, (_cl4,),
    lambda r: r[:_ci8e] + [_new_cp_boost] + r[_ci8e + 1:],
    "rééquilibrage entre les photos du GAME_MASTER (2026-12-08 : +10 niveaux, 2026-12-19 : +2 niveaux)",
    {"template": _cl4, "selfCpBoostAdditionalLevel": _new_cp_boost},
    {"selfCpBoostAdditionalLevel": 10},
)
assert _old_ml4[_ci8e] == 10 and _new_ml4[_ci8e] == 2

# 4. Update gm.delta_date and gm.delta_upload_ms settings ---------------------------------------------------------------------------------
_GS_COLS = out["go_setting"][0]
_vi8e = _GS_COLS.index("value")
for _k, _v, _old_v in (
    ("gm.delta_date", GM8E_DATE, GMD_DATE),
    ("gm.delta_upload_ms", _dm8e["timestamp_ms"], _dm["timestamp_ms"]),
):
    _close8e(
        "go_setting", _GS_COLS, (_k,),
        lambda r, _val=canon(_v): r[:_vi8e] + [_val] + r[_vi8e + 1:],
        f"mise à jour de la photo delta du GAME_MASTER ({GMD_DATE} -> {GM8E_DATE})",
        {"key": _k, "value": _v},
        {"key": _k, "value": _old_v},
    )

P8E["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in discreps[_D8E:])
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8E.items()},
          open(ROOT / "reports/phase8e-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase8e", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8E.items()}, ensure_ascii=False, default=list))
