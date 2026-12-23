# Phase 8, lot 8g: Pokémon GO fixes (POK-24), schema 1.12.0 unchanged.
#   1. Shiny release parsers fixed in go_release_lib.py (Fandom {{#if:}} skipped, Poképédia _poke_table cut at |}).
#   2. Gimmighoul alias 999 -> 999-roaming applied in phase4b2.py (via GM_ALIAS).
#   3. 10 signature moves linked in go_learnset with existing status 'elite':
#      - 8 explicit GAME_MASTER links: DRAGON_ASCENT (384, nonTmCinematicMoves), plus 7 formChange.moveReassignment
#        links (FREEZE_SHOCK 646-black, ICE_BURN 646-white, SECRET_SWORD 647-resolute, SUNSTEEL_STRIKE 800-dusk,
#        MOONGEIST_BEAM 800-dawn, BEHEMOTH_BLADE 888-crowned, BEHEMOTH_BASH 889-crowned).
#      - 2 event-exclusive moves absent from the GAME_MASTER, confirmed by Bulbapedia + Pokémon GO Wiki (2/3):
#        ROAR_OF_TIME (483-origin), SPACIAL_REND (484-origin).
P8G = collections.defaultdict(collections.Counter)
_D8G = len(discreps)
_existing_gl = {(r[0], r[1]) for r in out["go_learnset"][1] if r[4] is None}

# 3a. GAME_MASTER signature moves (nonTmCinematicMoves + formChange.moveReassignment)
_gm_sig = {}   # (fid, mid) -> {"kind": ..., "template": ...}
for fid in sorted(FORM_TPL):
    if fid not in GO_FORMS:
        continue
    t_ = FORM_TPL[fid]
    p_ = gm_tpl[t_][2]
    for mid in p_.get("nonTmCinematicMoves") or []:
        if mid in GO_MOVES and (fid, mid) not in _existing_gl:
            _gm_sig.setdefault((fid, mid), {"kind": "nonTmCinematicMoves", "template": t_})
    for fc in p_.get("formChange") or []:
        mr = fc.get("moveReassignment") or {}
        reps = [m for cm in mr.get("cinematicMoves") or [] for m in cm.get("replacementMoves") or []]
        if not reps:
            continue
        for av in fc.get("availableForm") or []:
            tfid = tpl_for_target(p_["pokemonId"], av)
            if not tfid or tfid not in GO_FORMS:
                continue
            for mid in reps:
                if mid in GO_MOVES and (tfid, mid) not in _existing_gl:
                    _gm_sig.setdefault((tfid, mid), {"kind": "formChange.moveReassignment", "template": t_, "target_form": av})

_EXPECTED_GM_SIG = {
    ("384", "DRAGON_ASCENT"),
    ("646-black", "FREEZE_SHOCK"),
    ("646-white", "ICE_BURN"),
    ("647-resolute", "SECRET_SWORD"),
    ("800-dusk", "SUNSTEEL_STRIKE"),
    ("800-dawn", "MOONGEIST_BEAM"),
    ("888-crowned", "BEHEMOTH_BLADE"),
    ("889-crowned", "BEHEMOTH_BASH"),
}
assert set(_gm_sig) == _EXPECTED_GM_SIG, f"unexpected GM signature moves: {sorted(_gm_sig)}"

for (fid, mid), meta in sorted(_gm_sig.items()):
    row = [fid, mid, "elite", GM_DATE, None]
    rk = row_key(fid, mid, GM_DATE)
    obs = [("go-gm", d_gm, {"list": "elite", **meta}, True)]
    wb, wf = WIKI_B.get(fid), WIKI_F.get(fid)
    if wb:
        bfl = wb[1].get(mid)
        obs.append(("bulbapedia", wb[0], {"move": mid, "flag": bfl or "absent"}, bfl is not None))
    if wf:
        ffl = wf[1].get(mid)
        obs.append(("pogowiki", wf[0], {"move": mid, "flag": ffl or "absent"}, ffl is not None))
    p4_record("go_learnset", rk, row, "game-data", obs,
              note=f"attaque signature liée via {meta['kind']} dans le GAME_MASTER")
    out["go_learnset"][1].append(row)
    _existing_gl.add((fid, mid))
    P8G["go_learnset"]["gm_signature"] += 1

# 3b. Event-exclusive signature moves absent from the GAME_MASTER (Bulbapedia + Pokémon GO Wiki)
for fid, mid in (("483-origin", "ROAR_OF_TIME"), ("484-origin", "SPACIAL_REND")):
    assert fid in GO_FORMS and mid in GO_MOVES and (fid, mid) not in _existing_gl
    wb, wf = WIKI_B.get(fid), WIKI_F.get(fid)
    assert wb and wf, f"missing wiki docs for {fid}"
    bfl, ffl = wb[1].get(mid), wf[1].get(mid)
    assert bfl and ffl, f"missing {mid} on wikis for {fid}: b={bfl}, f={ffl}"
    row = [fid, mid, "elite", GM_DATE, None]
    rk = row_key(fid, mid, GM_DATE)
    obs = [
        ("go-gm", d_gm, {"list": "absent"}, False),
        ("bulbapedia", wb[0], {"move": mid, "flag": bfl}, True),
        ("pogowiki", wf[0], {"move": mid, "flag": ffl}, True),
    ]
    p4_record("go_learnset", rk, row, "majority", obs,
              note="attaque signature exclusive d'événements, absente du GAME_MASTER (Bulbapedia + Pokémon GO Wiki)",
              rule="majority")
    out["go_learnset"][1].append(row)
    _existing_gl.add((fid, mid))
    P8G["go_learnset"]["wiki_signature"] += 1

P8G["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in discreps[_D8G:])
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8G.items()},
          open(ROOT / "reports/phase8g-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase8g", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8G.items()}, ensure_ascii=False, default=list))
