# Phase 4, lot 4e: Pokémon GO, catch-up against the GAME_MASTER photo of 2026-12-08 (alexelgt mirror, commit a25e2d4f, the photo of lot 4d), game data only,
# schema 1.8.0 unchanged. No newer photo exists (the mirror's newest commit is still a25e2d4f): the gap closed here is what lot 4d left out of that same file.
# A row that changes is closed (valid_to = the day before the photo) and a new row opens at the photo's date; a new row only opens one.
#   1. Moves present in the GAME_MASTER and absent from go_move: the 18 type variants of Multi-Attack (Silvally's move, move 718 of the main series, so the
#      ten language names come from `move`); PvE and PvP stats from the photo. No Pokémon of the GAME_MASTER lists them (Silvally's own template has none).
#   2. PvE / PvP rebalancings: every move whose open go_move_stats row differs from the photo (13 moves, all on the PvP side).
#   3. Movepool additions: moves of the photo missing from the learnset of a form that already has one (go_learnset).
# Not applied (listed in docs/plan.md §48): Dynamax / Gigantamax, move scaling with the Mega level, Mega levels (need new tables), Mega forms' learnsets (a Mega
# has no movepool of its own in the db), Smeargle (no learnset modeled), the Mega Glalie move (not in the photo).
_PVE_D = {d_["moveSettings"]["movementId"]: d_["moveSettings"] for tid, d_ in GMD.items() if re.match(r"^V\d{4}_MOVE_", tid) and "moveSettings" in d_}
_PVP_D = {d_["combatMove"]["uniqueId"]: d_["combatMove"] for tid, d_ in GMD.items() if re.match(r"^COMBAT_V\d{4}_MOVE_", tid) and "combatMove" in d_}
_NUM_D = {d_["moveSettings"]["movementId"]: int(re.match(r"^V(\d{4})_", tid).group(1)) for tid, d_ in GMD.items() if re.match(r"^V\d{4}_MOVE_", tid) and "moveSettings" in d_}
P4E = collections.defaultdict(collections.Counter)
_D4E = len(discreps)

# 1. missing moves --------------------------------------------------------------------------------------------------------------------------
_new = sorted(m for m in _PVE_D if m not in GO_MOVES)
assert _new and all(m.startswith("MULTI_ATTACK_") for m in _new), _new
assert next(r[0] for r in out["move"][1] if r[1] == "multi-attack") in (718, "718")
P4E["observed"]["missing_moves"] = _new
for mid in _new:
    kind = "fast" if mid.endswith("_FAST") else "charged"
    assert kind == "charged"
    _r = [mid, 718, kind]
    out["go_move"][1].append(_r); GO_MOVES.add(mid)
    p4_record("go_move", row_key(mid), _r, "game-data", [("go-gm", d_gmd, {"id": mid, "number": _NUM_D[mid], "kind": kind, "main_series_move": "multi-attack"}, True)])
    _s = _mstats(_PVE_D[mid], _PVP_D.get(mid)); assert _s["pvp_power"] is not None
    _row = dict(_s, go_move_id=mid, valid_from=GMD_DATE, valid_to=None)
    out["go_move_stats"][1].append([_row[c] for c in GMS_COLS])
    p4_record("go_move_stats", row_key(mid, GMD_DATE), [_row[c] for c in GMS_COLS], "game-data", [("go-gm", d_gmd, _s, True)])
    P4E["go_move"][kind] += 1; P4E["go_move_stats"]["new"] += 1
    P4E["new_moves"][mid] = {"type": _s["type_id"], "pve": [_s["pve_power"], _s["pve_energy"], _s["pve_duration_ms"]], "pvp": [_s["pvp_power"], _s["pvp_energy"]]}

# 2. rebalancings -------------------------------------------------------------------------------------------------------------------------
_open = {r[0]: r for r in out["go_move_stats"][1] if r[GMS_COLS.index("valid_to")] is None and r[GMS_COLS.index("valid_from")] != GMD_DATE}
P4E["rebalanced"] = {}
for mid in sorted(_open):
    if mid not in _PVE_D: continue                           # the Mega moves (VM_MOVE_*) are handled by lot 4d
    _n = _mstats(_PVE_D[mid], _PVP_D.get(mid)); _o = dict(zip(GMS_COLS, _open[mid]))
    _ch = {}
    for c, v in _n.items():
        ov = _o[c]
        same = (ov is None and v is None) or (ov is not None and v is not None and (json.loads(ov) == json.loads(v) if c == "pvp_buffs" else ov == v))
        if not same: _ch[c] = (ov, v)
    if not _ch: continue
    def _fn(r, _ch=_ch):
        for c, (_, v) in _ch.items(): r[GMS_COLS.index(c)] = v
        return r
    _close("go_move_stats", GMS_COLS, (mid,), _fn, "rééquilibrage entre les photos du GAME_MASTER (2026-11-30 -> 2026-12-08), côté " + ("PvP" if all(c.startswith("pvp") for c in _ch) else "PvE et PvP"),
           {"template": f"COMBAT_V{_NUM_D[mid]:04d}_MOVE_{mid}", **{c: v for c, (_, v) in _ch.items()}}, {**{c: o for c, (o, _) in _ch.items()}, "snapshot": GM_DATE})
    P4E["rebalanced"][mid] = {c: {"old": o, "new": v} for c, (o, v) in _ch.items()}
    P4E["go_move_stats"]["rebalanced"] += 1
    for c in _ch: P4E["rebalanced_fields"][c] += 1

# 3. movepool additions ---------------------------------------------------------------------------------------------------------------------
_have = collections.defaultdict(set)
for r in out["go_learnset"][1]: _have[r[0]].add(r[1])
P4E["learnset_added"] = {}
for r in sorted(out["go_pokemon"][1], key=lambda r: r[0]):
    fid, vto, tpl = r[GP_COLS.index("form_id")], r[GP_COLS.index("valid_to")], r[GP_COLS.index("template_id")]
    if vto is not None or fid not in _have or tpl not in GMD: continue   # a form without a learnset (Megas, Smeargle) is not modeled
    p_ = GMD[tpl]["pokemonSettings"]
    gm_ = {}
    for k, st in (("quickMoves", "normal"), ("cinematicMoves", "normal"), ("eliteQuickMove", "elite"), ("eliteCinematicMove", "elite")):
        for mid in p_.get(k, []) or []:
            if mid in GO_MOVES and mid not in gm_: gm_[mid] = st
    for mid, st in sorted(gm_.items()):
        if mid in _have[fid]: continue
        r_ = [fid, mid, st, GMD_DATE, None]; out["go_learnset"][1].append(r_); _have[fid].add(mid)
        p4_record("go_learnset", row_key(fid, mid, GMD_DATE), r_, "game-data", [("go-gm", d_gmd, {"list": st, "template": tpl}, True)])
        P4E["go_learnset"][st] += 1; P4E["learnset_added"].setdefault(fid, []).append(f"{mid}:{st}")

P4E["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in discreps[_D4E:])
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P4E.items()}, open(ROOT / "reports/phase4e-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase4e", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P4E.items() if k not in ("learnset_added", "rebalanced", "new_moves")}, ensure_ascii=False, default=list))
