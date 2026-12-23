# Phase 8, lot 8i: Silvally (773*) movepool update from the 2026-12-22 GAME_MASTER photo (already loaded as GM8F / d_gm8f in phase8f.py),
# game data only, schema 1.12.0 unchanged.
# For all 18 forms of Silvally (773 and the 17 type forms 773-<type>):
#   - TACKLE_FAST is no longer in quickMoves -> open row closed at GM8F_PREV (2026-12-21).
#   - 18 new normal moves added at GM8F_DATE (2026-12-22): 7 fast moves, 10 shared charged moves, and the form's MULTI_ATTACK_<TYPE>.
#   - Base form 773 has two identical templates (V0773_POKEMON_SILVALLY and V0773_POKEMON_SILVALLY_NORMAL); both are checked for equality.
P8I = collections.defaultdict(collections.Counter)
_GL_COLS = out["go_learnset"][0]
_gl_rows = out["go_learnset"][1]

# Verify V0773_POKEMON_SILVALLY and V0773_POKEMON_SILVALLY_NORMAL have identical movepools
_s_base = GM8F["V0773_POKEMON_SILVALLY"]["pokemonSettings"]
_s_norm = GM8F["V0773_POKEMON_SILVALLY_NORMAL"]["pokemonSettings"]
for _k in ("quickMoves", "cinematicMoves", "eliteQuickMove", "eliteCinematicMove"):
    assert (_s_base.get(_k) or []) == (_s_norm.get(_k) or []), (_k, _s_base.get(_k), _s_norm.get(_k))

# Index open go_learnset rows for 773*
_open773 = {}
for _idx, _r in enumerate(_gl_rows):
    if _r[0].startswith("773") and _r[4] is None:
        _open773[(_r[0], _r[1])] = _idx

_silv_forms = sorted(
    (r[GP_COLS.index("form_id")], r[GP_COLS.index("template_id")])
    for r in out["go_pokemon"][1]
    if r[GP_COLS.index("form_id")].startswith("773") and r[GP_COLS.index("valid_to")] is None
)
assert len(_silv_forms) == 18, len(_silv_forms)

P8I["closed_moves"] = {}
P8I["added_moves"] = {}

for _fid, _tpl in _silv_forms:
    assert _tpl in GM8F, _tpl
    _ps = GM8F[_tpl]["pokemonSettings"]
    _gm_moves = {}
    for _k, _st in (("quickMoves", "normal"), ("cinematicMoves", "normal"), ("eliteQuickMove", "elite"), ("eliteCinematicMove", "elite")):
        for _mid in _ps.get(_k, []) or []:
            assert _mid in GO_MOVES, (_fid, _mid)
            if _mid not in _gm_moves:
                _gm_moves[_mid] = _st
    _cur_moves = {m for (f, m) in _open773 if f == _fid}
    # Close removed moves at GM8F_PREV (2026-12-21)
    for _mid in sorted(_cur_moves - set(_gm_moves)):
        _i = _open773[(_fid, _mid)]
        _old = list(_gl_rows[_i])
        _old_rk = row_key(_fid, _mid, _old[3])
        _old[4] = GM8F_PREV
        _gl_rows[_i] = _old
        _rehash("go_learnset", _old_rk, _old)
        citations.append(("go_learnset", _old_rk, "*", d_gm8f, canon({"removed_from": _tpl, "valid_to": GM8F_PREV}), 1))
        P8I["go_learnset"]["closed"] += 1
        P8I["closed_moves"].setdefault(_fid, []).append(_mid)
    # Open new moves at GM8F_DATE (2026-12-22)
    for _mid, _st in sorted(_gm_moves.items()):
        if _mid in _cur_moves:
            continue
        _nr = [_fid, _mid, _st, GM8F_DATE, None]
        _gl_rows.append(_nr)
        p4_record("go_learnset", row_key(_fid, _mid, GM8F_DATE), _nr, "game-data",
                  [("go-gm", d_gm8f, {"list": _st, "template": _tpl}, True)])
        P8I["go_learnset"][f"added_{_st}"] += 1
        P8I["added_moves"].setdefault(_fid, []).append(f"{_mid}:{_st}")

json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8I.items()},
          open(ROOT / "reports/phase8i-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase8i", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8I.items() if k not in ("closed_moves", "added_moves")}, ensure_ascii=False, default=list))
