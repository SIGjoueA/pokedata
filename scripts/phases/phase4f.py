# Phase 4, lot 4f: Pokémon GO, Mega levels and Max battles (Dynamax / Gigantamax) from the GAME_MASTER photo of 2026-12-08 (alexelgt mirror,
# commit a25e2d4f, the photo of lots 4d and 4e; no newer commit). Schema 1.9.0 (migration 0010). Game data only: one game-data verification and
# one citation (the photo) per row; rows open at the photo's date. What the file does not say is not modeled (listed in docs/plan.md §49):
# Max move power (no power field in VN_BM_###), Mega move power by Mega level (go_move_scaling: no such data), a Dynamax / Gigantamax capability
# flag (none in the file), the per-template visual overrides of EXTENDED_* (414, also on Mega and costume forms).
#   1. go_mega_level: the 159 MEGA_EVOLUTION_LEVEL_* templates (4 generic, 155 for 34 species).
#   2. Max moves: the 62 VN_BM_### templates in go_move (kind 'max') and go_move_stats (type, duration, damage window; no power).
#      move_id: the main-series move whose slug is the template's vfxName (hyphen-insensitive, "gmax_" = "g-max-", else without "max_");
#      names then come from `move` like every GO move. No match (max_shield, max_heal): move_id NULL, names empty, an open discrepancy.
#   3. go_max_type_move (BREAD_MOVE_MAPPING_SETTINGS), go_max_form_move (SOURDOUGH_MOVE_MAPPING_SETTINGS), go_max_move_level
#      (BREAD_MOVE_LEVEL_SETTINGS_GROUP_*), go_max_form (breadTierGroup), go_max_visual (BREAD_POKEMON_SCALING_SETTINGS).
P4F = collections.defaultdict(collections.Counter)
_D4F = len(discreps)


def _rec(table, rk, row, obs_val):
    p4_record(table, rk, row, "game-data", [("go-gm", d_gmd, obs_val, True)])
    P4F[table]["rows"] += 1


# GAME_MASTER pokemonId -> dex; (pokemonId, form) -> db form via go_pokemon.template_id ----------------------------------------------------
_DEX = {}
for _t, _d in GMD.items():
    _m = re.match(r"^V(\d{4})_POKEMON_", _t)
    if _m and "pokemonSettings" in _d: _DEX[_d["pokemonSettings"]["pokemonId"]] = int(_m.group(1))
def _is_temp(r):   # Mega / Primal rows share their base form's template_id: they carry no Max data of their own
    x = r[GP_COLS.index("extra")]
    return bool(x and json.loads(x).get("temp_evolution"))
_TPL_FORM = {}
for r in out["go_pokemon"][1]:
    if r[GP_COLS.index("valid_to")] is None and not _is_temp(r):
        assert r[GP_COLS.index("template_id")] not in _TPL_FORM, r[0]
        _TPL_FORM[r[GP_COLS.index("template_id")]] = r[0]
def _form_of(pid, form=None):
    dex = _DEX[pid]
    cands = [f"V{dex:04d}_POKEMON_{form}"] if form else [f"V{dex:04d}_POKEMON_{pid}_NORMAL", f"V{dex:04d}_POKEMON_{pid}"]
    return next((_TPL_FORM[c] for c in cands if c in _TPL_FORM), None)

# 1. go_mega_level ------------------------------------------------------------------------------------------------------------------------
ML_COLS = ["template_id", "valid_from", "valid_to", "species_id", "level", "points_required", "points_per_mega_evolution", "points_limit_per_period",
           "cooldown_ms", "cooldown_bypass_cost", "cooldown_bypass_rounding", "mega_energy_cost_per_point", "mega_energy_cost_to_unlock",
           "same_type_attack_boost", "different_type_attack_boost", "same_type_extra_catch_candy", "same_type_extra_catch_xp",
           "same_type_extra_catch_xl_chance", "self_cp_boost_additional_level", "extra"]
_KNOWN = {"level", "pokemonId", "progression", "cooldown", "effects", "megaEnergyCostPerPoint", "megaEnergyCostToUnlock", "ftueExpirationTimestamp"}
_mega_sp = {int(FORMS[r[0]]["species_id"]) for r in out["go_pokemon"][1] if r[GP_COLS.index("valid_to")] is None and r[GP_COLS.index("extra")]
            and json.loads(r[GP_COLS.index("extra")]).get("temp_evolution")}
ml_rows = []
for t in sorted(t for t in GMD if t.startswith("MEGA_EVOLUTION_LEVEL_")):
    m = re.fullmatch(r"MEGA_EVOLUTION_LEVEL_(\d)(?:_V(\d{4})_POKEMON_[A-Z0-9_]+)?", t); assert m, t
    s = GMD[t]["megaEvoLevelSettings"]
    assert set(s) <= _KNOWN, (t, set(s) - _KNOWN)
    lvl = int(m.group(1)); assert s.get("level", 0) == lvl, t
    sp = int(m.group(2)) if m.group(2) else None
    if sp is not None:
        assert _DEX[s["pokemonId"]] == sp and sp in _mega_sp, t       # every species template belongs to a modeled Mega / Primal
    pr, cd, ef = s["progression"], s["cooldown"], s["effects"]
    assert set(pr) <= {"pointsRequired", "pointsLimitPerPeriod", "pointsPerMegaEvoAction"} and set(cd) <= {"durationMs", "bypassCostInitial", "bypassCostRoundingValue"}
    assert set(ef) <= {"differentTypeAttackBoost", "sameTypeAttackBoost", "sameTypeExtraCatchCandy", "sameTypeExtraCatchXp", "sameTypeExtraCatchCandyXlChance", "selfCpBoostAdditionalLevel"}, t
    extra = {"ftue_expiration_ms": int(s["ftueExpirationTimestamp"])} if "ftueExpirationTimestamp" in s else None
    row = {"template_id": t, "valid_from": GMD_DATE, "valid_to": None, "species_id": sp, "level": lvl, "points_required": pr.get("pointsRequired"),
           "points_per_mega_evolution": pr.get("pointsPerMegaEvoAction"), "points_limit_per_period": pr.get("pointsLimitPerPeriod"),
           "cooldown_ms": int(cd["durationMs"]) if "durationMs" in cd else None, "cooldown_bypass_cost": cd.get("bypassCostInitial"),
           "cooldown_bypass_rounding": cd.get("bypassCostRoundingValue"), "mega_energy_cost_per_point": s.get("megaEnergyCostPerPoint"),
           "mega_energy_cost_to_unlock": s.get("megaEnergyCostToUnlock"), "same_type_attack_boost": ef.get("sameTypeAttackBoost"),
           "different_type_attack_boost": ef.get("differentTypeAttackBoost"), "same_type_extra_catch_candy": ef.get("sameTypeExtraCatchCandy"),
           "same_type_extra_catch_xp": ef.get("sameTypeExtraCatchXp"), "same_type_extra_catch_xl_chance": ef.get("sameTypeExtraCatchCandyXlChance"),
           "self_cp_boost_additional_level": ef.get("selfCpBoostAdditionalLevel"), "extra": canon(extra) if extra else None}
    r_ = [row[c] for c in ML_COLS]; ml_rows.append(r_)
    _rec("go_mega_level", row_key(t, GMD_DATE), r_, {"template": t, **s})
    P4F["go_mega_level"]["species" if sp else "generic"] += 1
out["go_mega_level"] = (ML_COLS, ml_rows)

# 2. Max moves ------------------------------------------------------------------------------------------------------------------------------
_MV_NOHY = {r[1].replace("-", ""): int(r[0]) for r in out["move"][1]}
def _max_mid(vfx):
    s = vfx.lower().replace("_", "")
    s = ("gmax" + s[4:]) if s.startswith("gmax") else s
    return _MV_NOHY.get(s) or (_MV_NOHY.get(s[3:]) if s.startswith("max") else None)
_BM = sorted(t for t in GMD if re.fullmatch(r"VN_BM_\d{3}", t))
_tr = collections.defaultdict(set)
for r in out["translation"][1]:
    if r[0] == "move" and r[2] == "name": _tr[int(r[1])].add(r[3])
MAXMOVES = {}
for t in _BM:
    ms = GMD[t]["moveSettings"]; assert ms["movementId"] == t and "power" not in ms and "energyDelta" not in ms, t
    mv = _max_mid(ms["vfxName"])
    r_ = [t, mv, "max"]; out["go_move"][1].append(r_); GO_MOVES.add(t)
    _rec("go_move", row_key(t), r_, {"template": t, "vfx": ms["vfxName"], "kind": "max", "main_series_move": mv})
    st = {"go_move_id": t, "valid_from": GMD_DATE, "valid_to": None, "type_id": GO_TYPE[ms["pokemonType"]], "pve_power": None, "pve_energy": None,
          "pve_duration_ms": ms.get("durationMs"), "pve_damage_window_start_ms": ms.get("damageWindowStartMs"), "pve_damage_window_end_ms": ms.get("damageWindowEndMs"),
          "pvp_power": None, "pvp_energy": None, "pvp_turns": None, "pvp_buffs": None}
    sr = [st[c] for c in GMS_COLS]; out["go_move_stats"][1].append(sr)
    _rec("go_move_stats", row_key(t, GMD_DATE), sr, {"template": t, **ms})
    MAXMOVES[t] = {"vfx": ms["vfxName"], "move_id": mv}
    if mv is None:
        discreps.append(("go_move", row_key(t), "move_id", canon(None), "open", canon([]),
                         f"vfxName {ms['vfxName']} : aucune capacité de la série principale de même slug ; move_id et noms laissés vides"))
        P4F["go_move"]["max_unmapped"] += 1
    else:
        miss = [l for l in LANGS if l not in _tr[mv]]
        if miss:
            discreps.append(("go_move", row_key(t), "names", canon(sorted(_tr[mv])), "open", canon([]),
                             f"noms de la capacité {mv} : {len(_tr[mv])} langues sur 10 ; manquent {', '.join(miss)} (ni texte du jeu ni majorité 2 sur 3 dans les sources)"))
            P4F["go_move"]["max_partial_names"] += 1
    P4F["go_move"]["max"] += 1

# 3a. type -> Max move ----------------------------------------------------------------------------------------------------------------------
tm_rows = []
for e in GMD["BREAD_MOVE_MAPPING_SETTINGS"]["breadMoveMappings"]["mappings"]:
    r_ = [GO_TYPE[e["type"]], GMD_DATE, None, e["move"]]; assert e["move"] in MAXMOVES
    tm_rows.append(r_); _rec("go_max_type_move", row_key(r_[0], GMD_DATE), r_, {"template": "BREAD_MOVE_MAPPING_SETTINGS", **e})
assert len({r[0] for r in tm_rows}) == len(tm_rows) == 18
out["go_max_type_move"] = (["type_id", "valid_from", "valid_to", "go_move_id"], tm_rows)

# 3b. form -> special Max moves (slot a = move, b / c = optional overrides) ------------------------------------------------------------------
fm = {}
P4F["form_move_unmatched"] = []
for e in GMD["SOURDOUGH_MOVE_MAPPING_SETTINGS"]["sourdoughMoveMappingSettings"]["mappings"]:
    fid = _form_of(e["pokemonId"], e.get("form"))
    if fid is None: P4F["form_move_unmatched"].append(e); continue
    for slot, mv in (("a", e["move"]), ("b", (e.get("optionalBMoveOverride") or {}).get("move")), ("c", (e.get("optionalCMoveOverride") or {}).get("move"))):
        if not mv: continue
        assert mv in MAXMOVES
        if slot != "a": assert e[f"optional{slot.upper()}MoveOverride"].get("override") is True
        if (fid, slot) in fm: assert fm[(fid, slot)][0] == mv, (fid, slot); fm[(fid, slot)][1].append(e); continue
        fm[(fid, slot)] = (mv, [e])
fmr = []
for (fid, slot), (mv, es) in sorted(fm.items()):
    r_ = [fid, slot, GMD_DATE, None, mv]; fmr.append(r_)
    _rec("go_max_form_move", row_key(fid, slot, GMD_DATE), r_, {"template": "SOURDOUGH_MOVE_MAPPING_SETTINGS", "entries": es})
out["go_max_form_move"] = (["form_id", "slot", "valid_from", "valid_to", "go_move_id"], fmr)

# 3c. Max move level costs ----------------------------------------------------------------------------------------------------------------
lv_rows = []
P4F["group_field"] = {}
for t in sorted(t for t in GMD if t.startswith("BREAD_MOVE_LEVEL_SETTINGS_GROUP_")):
    g = t.rsplit("_", 1)[1]; s = GMD[t]["breadMoveLevelSettings"]
    P4F["group_field"][g] = s.get("group")
    for slot in "abc":
        lst = s[f"{slot}Settings"]; assert len(lst) == 3, t
        for i, c in enumerate(lst, 1):
            assert set(c) <= {"mpCost", "candyCost", "xlCandyCost", "stardustCost", "xpRewards"}, (t, c)
            r_ = [g, slot, i, GMD_DATE, None, c.get("mpCost"), c.get("candyCost"), c.get("xlCandyCost"), c.get("stardustCost"), c.get("xpRewards")]
            lv_rows.append(r_); _rec("go_max_move_level", row_key(g, slot, i, GMD_DATE), r_, {"template": t, "slot": f"{slot}Settings", "index": i - 1, **c})
out["go_max_move_level"] = (["tier_group", "slot", "level", "valid_from", "valid_to", "max_particles", "candy", "xl_candy", "stardust", "xp_reward"], lv_rows)
_GROUPS = {r[0] for r in lv_rows}

# 3d. form tier group -----------------------------------------------------------------------------------------------------------------------
mf_rows = []
for r in sorted(out["go_pokemon"][1], key=lambda r: r[0]):
    if r[GP_COLS.index("valid_to")] is not None: continue
    if _is_temp(r): P4F["go_max_form"]["mega_skipped"] += 1; continue
    tpl = r[GP_COLS.index("template_id")]; g = (GMD.get(tpl, {}).get("pokemonSettings") or {}).get("breadTierGroup")
    if not g: P4F["go_max_form"]["no_group"] += 1; continue
    g = g.replace("GROUP_", ""); assert g in _GROUPS, (tpl, g)
    r_ = [r[0], GMD_DATE, None, g]; mf_rows.append(r_)
    _rec("go_max_form", row_key(r[0], GMD_DATE), r_, {"template": tpl, "breadTierGroup": "GROUP_" + g})
    P4F["go_max_form_groups"][g] += 1
out["go_max_form"] = (["form_id", "valid_from", "valid_to", "tier_group"], mf_rows)

# 3e. visual settings ---------------------------------------------------------------------------------------------------------------------
vis = {}
P4F["visual_unmatched"] = []
for p in GMD["BREAD_POKEMON_SCALING_SETTINGS"]["breadPokemonScalingSettings"]["visualSettings"]:
    for fd in p["pokemonFormData"]:
        fid = _form_of(p["pokemonId"], fd.get("pokemonForm"))
        for v in fd["visualData"]:
            if fid is None: P4F["visual_unmatched"].append([p["pokemonId"], fd.get("pokemonForm"), v.get("breadMode")]); continue
            k = (fid, v["breadMode"]); body = {k_: v_ for k_, v_ in v.items() if k_ != "breadMode"}
            assert k not in vis, k
            vis[k] = (body, {"pokemonId": p["pokemonId"], "pokemonForm": fd.get("pokemonForm"), **v})
vr = []
for (fid, mode), (body, obs) in sorted(vis.items()):
    r_ = [fid, mode, GMD_DATE, None, canon(body)]; vr.append(r_)
    _rec("go_max_visual", row_key(fid, mode, GMD_DATE), r_, {"template": "BREAD_POKEMON_SCALING_SETTINGS", **obs})
    P4F["go_max_visual_modes"][mode] += 1
out["go_max_visual"] = (["form_id", "mode", "valid_from", "valid_to", "visual"], vr)

P4F["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[2]}:{d_[4]}" for d_ in discreps[_D4F:])
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P4F.items()}, open(ROOT / "reports/phase4f-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase4f", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P4F.items()}, ensure_ascii=False, default=list))
