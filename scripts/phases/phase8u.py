# Lot 8u — tuteurs PNJ dédiés manquants dans learnset (schéma 1.12.0 inchangé ; plan §80).
# Cause : scripts/fetch/pkhex_dumper/Learn.cs lit les tuteurs PKHeX avec TypeTutor | SpecialTutor, ce qui exclut
# MoveSourceType.EnhancedTutor, où PKHeX range les tuteurs PNJ dédiés. Les dumps learnset_*.json ne contiennent donc pas :
#   - Lame Ointe (548) sur Keldeo 647 / 647-resolute (bw, b2w2, xy, oras, sm, usum) ;
#   - Chant Antique (547) sur Meloetta 648 / 648-pirouette (bw, b2w2, xy, oras, sm, usum) ;
#   - Électacle (344) sur Pikachu 25 et ses formes Casquette (sm : 7 formes ; usum : 8 formes).
# Correctif ciblé (phase dédiée, exécutée après 2b) plutôt que régénération des dumps : seules ces 38 lignes sont ajoutées.
# Hors périmètre : capacités de forme de Motisma (479-*), Zygarde (718*) et Necrozma (800*), également EnhancedTutor ;
# capacités Œuf programmées mais inobtenables (gs 204/142, usum 386), règle actuelle conservée.
# Raichu (26, 26-alola) : PKHeX EnhancedTutor autorise 344 en sm/usum, mais Bulbapedia, Serebii et Poképédia réservent le
# tuteur à Pikachu (et PokeAPI aussi) : non ajouté, écart consigné (sm : aucun ensemble tutor publié, écart noté dans le plan).
# Sources : PKHeX EnhancedTutor (cache/lot8u/enh/enhanced_<jeu>.json, extraction séparée), PokeAPI, Bulbapedia (pages des
# capacités), Serebii (Move Tutors / AttackDex), Poképédia (Donneur de capacités).
# Ensembles touchés : la citation PKHeX du dump learnset (qui omet ces tuteurs) est conservée avec agrees=0 ; l'extraction
# EnhancedTutor, PokeAPI et les trois encyclopédies sont citées. Les écarts PokeAPI « extra » correspondants disparaissent.

P8U = collections.Counter()
_L8U = ROOT / "cache" / "lot8u"
_G6_8U = ["bw", "b2w2", "xy", "oras", "sm", "usum"]
_CAPS_SM_8U = ["25", "25-original-cap", "25-hoenn-cap", "25-sinnoh-cap", "25-unova-cap", "25-kalos-cap", "25-alola-cap"]
_CAPS_USUM_8U = _CAPS_SM_8U + ["25-partner-cap"]

_ADD8U = []   # (form, game, move)
for _g in _G6_8U:
    _ADD8U.append(("647", _g, 548))
    if _g != "bw":
        _ADD8U.append(("647-resolute", _g, 548))
    for _f in ("648", "648-pirouette"):
        _ADD8U.append((_f, _g, 547))
for _f in _CAPS_SM_8U:
    _ADD8U.append((_f, "sm", 344))
for _f in _CAPS_USUM_8U:
    _ADD8U.append((_f, "usum", 344))
assert len(_ADD8U) == 38, len(_ADD8U)

def _wiki8u(fname):
    j = json.loads((_L8U / fname).read_text("utf-8"))
    return j["parse"]["wikitext"], str(j["parse"]["revid"])

def _bp8u(fname, title):
    txt, rev = _wiki8u(fname)
    return txt, doc("bulbapedia", f"https://bulbapedia.bulbagarden.net/wiki/{title} (oldid {rev})", rev, file_sha(_L8U / fname))

def _ser8u(fname, path):
    return (_L8U / fname).read_text("utf-8", errors="replace"), doc("serebii", f"https://www.serebii.net/{path}", "2026-12-25", file_sha(_L8U / fname))

_bp_ss_txt, _D_BP_SS = _bp8u("bp_Secret_Sword__move_.json", "Secret_Sword_%28move%29")
_bp_rs_txt, _D_BP_RS = _bp8u("bp_Relic_Song__move_.json", "Relic_Song_%28move%29")
_bp_vt_txt, _D_BP_VT = _bp8u("bp_Volt_Tackle__move_.json", "Volt_Tackle_%28move%29")
_pp_txt, _pp_rev = _wiki8u("pp_Donneur_de_capacit_C3_A9s.json")
_D_PP_8U = doc("pokepedia", f"https://www.pokepedia.fr/Donneur_de_capacit%C3%A9s (oldid {_pp_rev})", _pp_rev, file_sha(_L8U / "pp_Donneur_de_capacit_C3_A9s.json"))
_SER8U = {
    "bw": _ser8u("ser_blackwhite_movetutor.shtml", "blackwhite/movetutor.shtml"),
    "b2w2": _ser8u("ser_attackdex-bw_secretsword.shtml", "attackdex-bw/secretsword.shtml"),
    "xy": _ser8u("ser_xy_movetutor.shtml", "xy/movetutor.shtml"),
    "oras": _ser8u("ser_omegarubyalphasapphire_movetutor.shtml", "omegarubyalphasapphire/movetutor.shtml"),
    "sm": _ser8u("ser_sunmoon_movetutors.shtml", "sunmoon/movetutors.shtml"),
    "usum": _ser8u("ser_ultrasunultramoon_movetutors.shtml", "ultrasunultramoon/movetutors.shtml"),
}
_SER_VT_SM = _ser8u("ser_attackdex-sm_volttackle.shtml", "attackdex-sm/volttackle.shtml")
_SER_RS_B2 = _ser8u("ser_attackdex-bw_relicsong.shtml", "attackdex-bw/relicsong.shtml")

# --- contrôle des pages sauvegardées (présence des faits attendus) ---
assert "Move Tutors are" in _bp_ss_txt and "{{gameabbrev7|SMUSUM}}: a {{tc|Gentleman}} in [[Hano Grand Resort]]" in _bp_ss_txt
assert "Move Tutors are" in _bp_rs_txt and "{{gameabbrev5|BWB2W2}}" in _bp_rs_txt
assert "Konikoni City" in _bp_vt_txt and "Hano Grand Resort" in _bp_vt_txt
assert "{{Moveentry/2|0026|Raichu|type=Electric|2|Field|Fairy|−|✔" in _bp_vt_txt, "Bulbapedia: Raichu attendu non appris par le tuteur SM/USUM"
for _kw in ("Lame Ointe", "Chant Antique", "Électacle", "|| [[Pikachu]]\n|-"):
    assert _kw in _pp_txt, _kw
assert "Keldeo" in _SER8U["bw"][0] and "Meloetta" in _SER8U["bw"][0]
assert "Keldeo" in _SER8U["b2w2"][0]
assert "Meloetta" in _SER_RS_B2[0]
assert "Keldeo" in _SER8U["xy"][0] and "Meloetta" in _SER8U["xy"][0]
assert "Keldeo" in _SER8U["oras"][0] and "Meloetta" in _SER8U["oras"][0]
for _g in ("sm", "usum"):
    assert "Keldeo" in _SER8U[_g][0] and "Meloetta" in _SER8U[_g][0] and "Volt Tackle" in _SER8U[_g][0] and "Pikachu" in _SER8U[_g][0]
    assert "Raichu" not in _SER8U[_g][0]
assert "That Learn Volt Tackle By Move Tutor" in _SER_VT_SM[0]  # « Pok&eacute;mon » encodé en entité HTML dans la page Serebii

def _ser_doc8u(move, game):
    if move == 344 and game == "sm":
        return _SER_VT_SM[1]
    if move == 547 and game == "b2w2":
        return _SER_RS_B2[1]
    return _SER8U[game][1]

_BP_DOC8U = {548: _D_BP_SS, 547: _D_BP_RS, 344: _D_BP_VT}

# --- PKHeX EnhancedTutor (extraction séparée, cache local) ---
_PKFORM8U = {}   # (form_id) -> (species, form index) via KEYMAP inverse
for _g, _m in KEYMAP.items():
    for (_sp, _fi), _k in _m.items():
        _PKFORM8U.setdefault(_k, set()).add((_sp, _fi))
_ENH8U = {}
_ENH_DOC8U = {}
for _g in _G6_8U:
    _p = _L8U / "enh" / f"enhanced_{_g}.json"
    _ENH8U[_g] = {(sp, fi, mv) for sp, fi, mv, _b in json.load(open(_p, encoding="utf-8"))}
    _ENH_DOC8U[_g] = doc("pkhex", f"PKHeX.Core 26.10.18 · Enhanced tutors {_g.upper()} (enhanced_{_g}.json)", "PKHeX.Core 26.10.18", file_sha(_p))

def _enh_has8u(form, game, move):
    return any((sp, fi, move) in _ENH8U[game] for sp, fi in _PKFORM8U.get(form, ()))

# --- ajout des lignes ---
_ls8u = [list(r) for r in out["learnset"][1]]
_have8u = {(r[0], r[1], r[2], r[3], r[4]) for r in _ls8u}
_fg8u = {(r[0], r[1]) for r in out["form_game"][1]}
_added8u = []
for _f, _g, _mv in _ADD8U:
    assert (_f, _g) in _fg8u, (_f, _g)
    assert _enh_has8u(_f, _g, _mv), ("PKHeX EnhancedTutor", _f, _g, _mv)
    assert (_f, _g, _mv) in {(k, g_, m_) for (k, g_, m_) in pk_ls if _mv in {x[0] for x in pk_ls[(k, g_, m_)]} and m_ == "tutor"} or \
        (_mv, 0) in pk_ls.get((_f, _g, "tutor"), set()), ("PokeAPI", _f, _g, _mv)
    key = (_f, _g, _mv, "tutor", 0)
    if key in _have8u:
        P8U["already_present"] += 1
        continue
    _ls8u.append([_f, _g, _mv, "tutor", 0, None, 0, None])
    _have8u.add(key)
    _added8u.append((_f, _g, _mv))
    P8U[f"added_{_mv}"] += 1
assert P8U["already_present"] == 0, dict(P8U)
assert len(_added8u) == 38, len(_added8u)
out["learnset"] = (out["learnset"][0], _ls8u)

# --- ensembles touchés : revérification ---
_by_set8u = collections.defaultdict(list)
for _f, _g, _mv in _added8u:
    _by_set8u[(_f, _g)].append(_mv)

def _set_rows8u(f, g):
    return sorted([[r[2], r[4], r[5]] for r in _ls8u if r[0] == f and r[1] == g and r[3] == "tutor"], key=lambda x: (x[0], x[1], x[2] or ""))

_touched8u = {row_key(f, g, "tutor") for (f, g) in _by_set8u}
_old_cit8u = [c for c in citations if c[0] == "learnset" and c[1] in _touched8u]
citations = [c for c in citations if not (c[0] == "learnset" and c[1] in _touched8u)]
verifs = [v for v in verifs if not (v[0] == "learnset" and v[1] in _touched8u)]
_old_disc8u = [d for d in discreps if d[0] == "learnset" and d[1] in _touched8u]
discreps = [d for d in discreps if not (d[0] == "learnset" and d[1] in _touched8u)]
P8U["discrepancies_removed"] = len(_old_disc8u)

for (_f, _g), _mvs in sorted(_by_set8u.items()):
    rk = row_key(_f, _g, "tutor")
    chosen = _set_rows8u(_f, _g)
    mine = {(m, l) for m, l, v in chosen}
    vh = sha256_text(canon(chosen))
    added = {(m, 0) for m in _mvs}
    parts, dissent = [], []
    old = [c for c in _old_cit8u if c[1] == rk]
    ghost = oras_pkhex_ghost.get(_f) if _g == "oras" else None
    # PKHeX : dump learnset publié (omet les tuteurs EnhancedTutor)
    for d_ in sorted(ls_docs[_g]):
        if old:
            oc = [c for c in old if c[3] == d_]
            assert len(oc) == 1, (rk, d_, oc)
            pk_obs_val = oc[0][4]
            pk_set_sh = json.loads(pk_obs_val)["sha256"]
            prev_mine = mine - added
            pk_raw = prev_mine | (set(ghost) if ghost else set())
            if ghost:
                # ORAS : citation PKHeX écrite par resolve_set (fantôme 214) au format set_obs (paires [capacité, niveau])
                pk_prev_sh = sha256_text(set_obs(pk_raw))
            else:
                # citation PKHeX « val None » : empreinte des lignes retenues [capacité, niveau, version] avant le lot 8u
                prev_rows = sorted([c for c in chosen if (c[0], c[1]) not in added], key=lambda x: (x[0], x[1], x[2] or ""))
                pk_prev_sh = sha256_text(canon(prev_rows))
            assert pk_prev_sh == pk_set_sh, ("pkhex dump mismatch", rk)
            citations.append(("learnset", rk, "*", d_, pk_obs_val, 0))
            parts.append(f"pkhex:{pk_set_sh}")
            dissent.append({"source": "pkhex", "document_id": d_, "missing": sorted(mine - pk_raw), "extra": sorted(pk_raw - mine)})
        else:
            # aucun ensemble tutor publié auparavant : le dump PKHeX ne contient aucun tuteur pour cette forme
            assert not (mine - added), (rk, mine)
            citations.append(("learnset", rk, "*", d_, canon({"n": 0, "sha256": sha256_text(set_obs(set()))}), 0))
            parts.append(f"pkhex:{sha256_text(set_obs(set()))}")
            dissent.append({"source": "pkhex", "document_id": d_, "missing": sorted(mine), "extra": []})
        P8U["new_sets" if not old else "updated_sets"] += 1
    # PKHeX EnhancedTutor
    enh_set = mine | (set(ghost) if ghost else set())
    enh_ok = all(_enh_has8u(_f, _g, m) for m in _mvs)
    assert enh_ok
    citations.append(("learnset", rk, "*", _ENH_DOC8U[_g], canon({"enhanced_tutor": sorted(_mvs)}), 1))
    parts.append(f"pkhex:{sha256_text(canon({'enhanced_tutor': sorted(_mvs)}))}")
    # PokeAPI
    if (_f, _g) in pk_ls_forms:
        pv = pk_ls.get((_f, _g, "tutor"), set())
        sh = sha256_text(set_obs(pv))
        citations.append(("learnset", rk, "*", d_pkls, canon({"n": len(pv), "sha256": sh}), 1 if pv == mine else 0))
        parts.append(f"pokeapi:{sh}")
        if pv != mine:
            dissent.append({"source": "pokeapi", "document_id": d_pkls, "missing": sorted(mine - pv), "extra": sorted(pv - mine)})
    # encyclopédies
    for _mv in sorted(_mvs):
        for s_, d_ in (("bulbapedia", _BP_DOC8U[_mv]), ("serebii", _ser_doc8u(_mv, _g)), ("pokepedia", _D_PP_8U)):
            ov = canon({"tutor_move": _mv})
            citations.append(("learnset", rk, "*", d_, ov, 1))
            parts.append(f"{s_}:{sha256_text(ov)}")
    if ghost:
        wobs = canon({"excluded_moves": sorted(m for m, _ in ghost)})
        wsh = sha256_text(wobs)
        for ws, wd in ORAS_TUTOR_WIKI_DOCS:
            # Poképédia (Donneur de capacités) et Serebii ORAS sont aussi cités pour le tuteur PNJ dédié : fusion des observations
            same = [i for i, c in enumerate(citations) if c[0] == "learnset" and c[1] == rk and c[2] == "*" and c[3] == wd]
            if same:
                assert len(same) == 1, (rk, wd)
                i = same[0]
                merged = json.loads(citations[i][4])
                merged["excluded_moves"] = sorted(m for m, _ in ghost)
                citations[i] = citations[i][:4] + (canon(merged), citations[i][5])
                P8U["oras_citations_merged"] += 1
            else:
                citations.append(("learnset", rk, "*", wd, wobs, 1))
            parts.append(f"{ws}:{wsh}")
    if ghost:
        note = ("indicateurs TutorMoves résiduels dans PersonalInfo6AO sans Maître des Capacités en jeu (Bulbapedia + Poképédia + Serebii + PokeAPI) ; "
                "lot 8u : tuteur PNJ dédié omis du dump PKHeX (EnhancedTutor), confirmé par PKHeX EnhancedTutor + PokeAPI + Bulbapedia + Serebii + Poképédia")
        rule = status = "majority"
    elif dissent and all(x["source"] == "pkhex" for x in dissent):
        note = "lot 8u : tuteur PNJ dédié omis du dump PKHeX (EnhancedTutor non lu par Learn.cs), confirmé par PKHeX EnhancedTutor + PokeAPI + Bulbapedia + Serebii + Poképédia"
        rule = status = "majority"
    else:
        note, rule, status = None, "game-data", "game-data"
    if dissent:
        discreps.append(("learnset", rk, "*", canon({"n": len(chosen), "sha256": vh}), rule, canon(dissent), note))
        P8U["discrepancies_added"] += 1
    verifs.append(("learnset", rk, "*", status, vh, sha256_text("|".join(sorted(parts)))))

# --- Raichu : PKHeX EnhancedTutor contre les encyclopédies ---
_NOTE_RAICHU_8U = ("lot 8u : PKHeX (EnhancedTutor) autorise Électacle (344) pour Raichu en SM/USUM, mais Bulbapedia, Serebii et Poképédia "
                   "réservent le tuteur PNJ à Pikachu (PokeAPI concordant) : non ajouté, majorité des encyclopédies")
for _f in ("26", "26-alola"):
    for _g in ("sm", "usum"):
        assert _enh_has8u(_f, _g, 344), (_f, _g)
        assert (344, 0) not in pk_ls.get((_f, _g, "tutor"), set())
        assert not any(r[0] == _f and r[1] == _g and r[2] == 344 for r in _ls8u)
    rk = row_key(_f, "usum", "tutor")
    chosen = _set_rows8u(_f, "usum")
    assert chosen
    vh = sha256_text(canon(chosen))
    assert not any(d[0] == "learnset" and d[1] == rk for d in discreps)
    alts = [{"source": "pkhex", "document_id": _ENH_DOC8U["usum"], "missing": [], "extra": [[344, 0]]}]
    discreps.append(("learnset", rk, "*", canon({"n": len(chosen), "sha256": vh}), "majority", canon(alts), _NOTE_RAICHU_8U))
    for s_, d_ in (("bulbapedia", _D_BP_VT), ("serebii", _SER8U["usum"][1]), ("pokepedia", _D_PP_8U)):
        citations.append(("learnset", rk, "*", d_, canon({"tutor_move_excluded": 344}), 1))
    P8U["raichu_discrepancies"] += 1

print("phase8u", json.dumps(dict(P8U), ensure_ascii=False))
