# Phase 8, lot 8f: Pokémon GO, delta from the 2026-12-22 GAME_MASTER photo (alexelgt mirror, commit dee4cb6c27fe, uploadTime 1797938546673),
# game data only, schema 1.12.0 unchanged. Only the Mega Glalie items (go-inbox.md, Winter Holidays 2026) that fit the current schema are published:
#   1. Mega Glalie exclusive charged move TEMP_EVOLUTION_MEGA_V0362_POKEMON_GLALIE (go_move + go_move_stats, PvE only, same convention as
#      Mega Slowbro in lot 4d and Mega Froslass in lot 8e; move_id from the base vfx move ice_beam).
#   2. go_pokemon 362-mega: row of 2026-11-30 closed at 2026-12-21, new row opened at 2026-12-22 with extra.mega_move (lot 4d convention).
#   3. go_mega_level MEGA_EVOLUTION_LEVEL_4_V0362_POKEMON_GLALIE (the only Glalie mega level template in the GM; lot 4f convention).
#   4. gm.delta_date / gm.delta_upload_ms settings.
# Not published here (docs/plan.md §65): Silvally learnset changes (Alola Circuit), costumes / Dynamax / Gigantamax / Pyukumuku raids
# absent from this GAME_MASTER, event pass / shop / settings templates outside the schema.
_dm8f = MAN["go-gm:alexelgt:2026-12-22"]
GM8F = {t["templateId"]: t["data"] for t in json.load(open(ROOT / _dm8f["path"], encoding="utf-8"))}
d_gm8f = doc("go-gm", f"{_dm8f['url']} (uploadTime {_dm8f['timestamp_ms']})", _dm8f["revision"], _dm8f["sha256"])
GM8F_DATE = _dt.datetime.fromtimestamp(_dm8f["timestamp_ms"] / 1000, _dt.timezone.utc).strftime("%Y-%m-%d")
GM8F_PREV = (_dt.date.fromisoformat(GM8F_DATE) - _dt.timedelta(days=1)).isoformat()
assert GM8F_DATE == "2026-12-22"
P8F = collections.defaultdict(collections.Counter)
_D8F = len(discreps)


def _close8f(table, cols, key, new_row_fn, note, obs_new, old_obs_val, old_doc):
    """Close the open row of table matching key at GM8F_PREV; open replacement row at GM8F_DATE."""
    rows = out[table][1]
    i = next(i for i, r in enumerate(rows) if list(r[:len(key)]) == list(key) and r[cols.index("valid_to")] is None)
    old = list(rows[i]); old_rk = row_key(*key, old[cols.index("valid_from")])
    new = new_row_fn(list(old))
    new[cols.index("valid_from")] = GM8F_DATE; new[cols.index("valid_to")] = None
    old[cols.index("valid_to")] = GM8F_PREV
    rows[i] = old; _rehash(table, old_rk, old)
    rows.append(new)
    obs = [("go-gm", d_gm8f, obs_new, True), ("go-gm", old_doc, old_obs_val, False)]
    p4_record(table, row_key(*key, GM8F_DATE), new, "game-data", obs, note=note)
    P8F[table]["closed"] += 1; P8F[table]["opened"] += 1
    return old, new


# 1. Mega Glalie exclusive move -----------------------------------------------------------------------------------------------------------
_gtpl = "V0362_POKEMON_GLALIE_NORMAL"
_gp8f = GM8F[_gtpl]["pokemonSettings"]
_gov = next(o for o in _gp8f["tempEvoOverrides"] if o["tempEvoId"] == "TEMP_EVOLUTION_MEGA")
_gmid = _gov["specialMove"]
assert _gmid == "TEMP_EVOLUTION_MEGA_V0362_POKEMON_GLALIE" and _gmid not in GO_MOVES
assert GM8F["V0362_POKEMON_GLALIE"]["pokemonSettings"]["tempEvoOverrides"][0].get("specialMove") == _gmid
_gvm = GM8F["VM_MOVE_" + _gmid]["moveSettings"]
assert _gvm.get("vfxName") == "ice_beam"
_gbase = next(r[1] for r in out["go_move"][1] if r[0] == "ICE_BEAM")   # same vfxName (ice_beam)
out["go_move"][1].append([_gmid, _gbase, "charged"]); GO_MOVES.add(_gmid)
p4_record("go_move", row_key(_gmid), [_gmid, _gbase, "charged"], "game-data",
          [("go-gm", d_gm8f, {"template": "VM_MOVE_" + _gmid, "vfx": _gvm.get("vfxName"), "kind": "charged"}, True)])
_gms = {"go_move_id": _gmid, "valid_from": GM8F_DATE, "valid_to": None, "type_id": GO_TYPE[_gvm["pokemonType"]],
        "pve_power": int(round(_gvm["power"])), "pve_energy": _gvm["energyDelta"], "pve_duration_ms": _gvm["durationMs"],
        "pve_damage_window_start_ms": _gvm["damageWindowStartMs"], "pve_damage_window_end_ms": _gvm["damageWindowEndMs"],
        "pvp_power": None, "pvp_energy": None, "pvp_turns": None, "pvp_buffs": None}
_gmsr = [_gms[c] for c in GMS_COLS]
out["go_move_stats"][1].append(_gmsr)
p4_record("go_move_stats", row_key(_gmid, GM8F_DATE), _gmsr, "game-data",
          [("go-gm", d_gm8f, {"template": "VM_MOVE_" + _gmid, **_gvm}, True)])
P8F["go_move"]["mega_glalie"] += 1; P8F["go_move_stats"]["mega_glalie"] += 1
_gcm = GM8F["COMBAT_VM_MOVE_" + _gmid]["combatMove"]
P8F["observed"]["glalie_pvp"] = {"power": _gcm["power"], "energy": _gcm["energyDelta"], "buffs": _gcm.get("buffs")}

# 2. go_pokemon 362-mega: extra.mega_move ---------------------------------------------------------------------------------------------------
_gei = GP_COLS.index("extra")
def _add_mm(r):
    e = json.loads(r[_gei]); assert "mega_move" not in e; e["mega_move"] = _gmid
    return r[:_gei] + [canon(e)] + r[_gei + 1:]
_old_g8f, _new_g8f = _close8f("go_pokemon", GP_COLS, ("362-mega",), _add_mm,
                              "attaque exclusive de Méga ajoutée dans la photo du GAME_MASTER du 2026-12-22",
                              {"template": _gtpl, "mega_move": _gmid}, {"template": _gtpl, "mega_move": None}, d_gm)

# 3. go_mega_level level 4 ------------------------------------------------------------------------------------------------------------------
_glv = [k for k in GM8F if k.startswith("MEGA_EVOLUTION_LEVEL_") and k.endswith("_V0362_POKEMON_GLALIE")]
assert _glv == ["MEGA_EVOLUTION_LEVEL_4_V0362_POKEMON_GLALIE"], _glv
for _t in _glv:
    assert not any(r[0] == _t for r in out["go_mega_level"][1]), _t
    _s = GM8F[_t]["megaEvoLevelSettings"]
    assert set(_s) <= _KNOWN and _s["level"] == 4 and _s["pokemonId"] == "GLALIE", _t
    _pr, _cd, _ef = _s["progression"], _s["cooldown"], _s["effects"]
    _ex = {"ftue_expiration_ms": int(_s["ftueExpirationTimestamp"])} if "ftueExpirationTimestamp" in _s else None
    _ml = {"template_id": _t, "valid_from": GM8F_DATE, "valid_to": None, "species_id": 362, "level": _s["level"],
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
    p4_record("go_mega_level", row_key(_t, GM8F_DATE), _mlr, "game-data", [("go-gm", d_gm8f, {"template": _t, **_s}, True)])
    P8F["go_mega_level"]["glalie"] += 1

# 4. gm.delta_date / gm.delta_upload_ms -----------------------------------------------------------------------------------------------------
_GS8F = out["go_setting"][0]
_vi8f = _GS8F.index("value")
for _k, _v, _old_v in (("gm.delta_date", GM8F_DATE, GM8E_DATE), ("gm.delta_upload_ms", _dm8f["timestamp_ms"], _dm8e["timestamp_ms"])):
    _close8f("go_setting", _GS8F, (_k,), lambda r, _val=canon(_v): r[:_vi8f] + [_val] + r[_vi8f + 1:],
             f"mise à jour de la photo delta du GAME_MASTER ({GM8E_DATE} -> {GM8F_DATE})",
             {"key": _k, "value": _v}, {"key": _k, "value": _old_v}, d_gm8e)

P8F["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in discreps[_D8F:])
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8F.items()},
          open(ROOT / "reports/phase8f-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase8f", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8F.items()}, ensure_ascii=False, default=list))
