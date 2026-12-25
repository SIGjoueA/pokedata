# Phase 8, lot 8t : sorties Dynamax et Gigamax Pokémon GO dans go_release (schéma 1.12.0 inchangé ; plan §79).
# Variantes ajoutées sur le form_id de base (cohérent avec go_pokemon, go_max_form, go_max_form_move et go_max_visual) :
#   dynamax, dynamax-shiny, gigantamax, gigantamax-shiny.
# Règle 2 sur 3 parmi Bulbapedia, Pokémon GO Wiki (Fandom), Poképédia et Serebii ; dates retenues uniquement si >= 2 sources concordent.
import collections, json, hashlib, importlib.util

_spec8t = importlib.util.spec_from_file_location("go_release_lib_8t", ROOT / "scripts/phases/go_release_lib.py")
_gr8t = importlib.util.module_from_spec(_spec8t); _spec8t.loader.exec_module(_gr8t)

TODAY_8T = "2026-12-25"
_L8T = ROOT / "cache/lot8t"
_CAT8T = _gr8t.catalog_from_out(out, out["go_pokemon"][1])
_GP8T = {r[0] for r in out["go_pokemon"][1]}
_PRIOR8T = {(r[0], r[1]) for r in out["go_release"][1]}
_ALIAS8T = {str(dex): target for (dex, suf), target in GM_ALIAS.items() if suf == "" and target and target != str(dex)}

def _load_wiki8t(fname, source_id, url):
    raw = (_L8T / fname).read_text("utf-8")
    j = json.loads(raw)
    rev = j["query"]["pages"][0]["revisions"][0]
    txt = rev["slots"]["main"]["content"]
    revid = str(rev["revid"])
    sha = hashlib.sha256(txt.encode("utf-8")).hexdigest()
    return txt, doc(source_id, f"{url} (oldid {revid})", revid, sha)

def _load_html8t(fname, source_id, url):
    txt = (_L8T / fname).read_text("utf-8", errors="replace")
    sha = hashlib.sha256(txt.encode("utf-8")).hexdigest()
    return txt, doc(source_id, url, TODAY_8T, sha)

_b_dyn_t, _d_bdyn = _load_wiki8t("bulba_Dynamax_(GO).json", "bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Dynamax_(GO)")
_b_gmax_t, _d_bgmax = _load_wiki8t("bulba_Gigantamax_(GO).json", "bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Gigantamax_(GO)")
_b_sh_t, _d_bsh = _load_wiki8t("bulba_List_of_Shiny_Pokemon_in_Pokemon_GO.json", "bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/List_of_Shiny_Pok%C3%A9mon_in_Pok%C3%A9mon_GO")
_f_dyn_t, _d_fdyn = _load_wiki8t("fandom_List_of_Dynamax_Pokemon_by_release_date.json", "pogowiki", "https://pokemongo.fandom.com/wiki/List_of_Dynamax_Pok%C3%A9mon_by_release_date")
_f_dlst_t, _d_fdlst = _load_wiki8t("fandom_List_of_Dynamax_Pokemon.json", "pogowiki", "https://pokemongo.fandom.com/wiki/List_of_Dynamax_Pok%C3%A9mon")
_f_gmax_t, _d_fgmax = _load_wiki8t("fandom_Gigantamax.json", "pogowiki", "https://pokemongo.fandom.com/wiki/Gigantamax")
_p_norm_t, _d_pnorm = _load_wiki8t("pokepedia_chrono_normal.json", "pokepedia", "https://www.pokepedia.fr/Chronologie_d%27ajout_des_Pok%C3%A9mon_dans_Pok%C3%A9mon_GO")
_p_sh_t, _d_psh = _load_wiki8t("pokepedia_chrono_shiny.json", "pokepedia", "https://www.pokepedia.fr/Chronologie_d%27ajout_des_Pok%C3%A9mon_chromatiques_dans_Pok%C3%A9mon_GO")
_s_max_t, _d_smax = _load_html8t("serebii_maxbattles.html", "serebii", "https://www.serebii.net/pokemongo/maxbattles.shtml")

# GO evolution graph (evolution_method.game_id == 'go') for Bulbapedia dynamax-shiny propagation
_go_evo_ids = {r[0] for r in out["evolution_method"][1] if r[1] == "go"}
_go_evo_ch = collections.defaultdict(set)
for _er in out["evolution"][1]:
    if _er[0] in _go_evo_ids:
        _go_evo_ch[_er[1]].add(_er[2])

_Obs8t = collections.defaultdict(dict)  # (fid, variant) -> source -> {date, available, doc}

def _add8t(fid, variant, source, doc_id, date=None):
    if not fid or doc_id is None:
        return
    fid = _ALIAS8T.get(fid, fid)
    cur = _Obs8t[(fid, variant)].get(source)
    if cur is None:
        _Obs8t[(fid, variant)][source] = {"date": date, "available": True, "doc": doc_id}
        return
    if date and (not cur["date"] or date < cur["date"]):
        cur["date"] = date
        cur["doc"] = doc_id

# 1. Bulbapedia
_bulba_dyn = _gr8t.parse_bulba_dynamax(_b_dyn_t, _CAT8T)
for _f, _dt in _bulba_dyn.items():
    _add8t(_f, "dynamax", "bulbapedia", _d_bdyn, _dt)
for _f, _dt in _gr8t.parse_bulba_gigantamax(_b_gmax_t, _CAT8T).items():
    _add8t(_f, "gigantamax", "bulbapedia", _d_bgmax, _dt)
_bulba_dsh, _bulba_gsh = _gr8t.parse_bulba_shiny_max(_b_sh_t, _CAT8T, _bulba_dyn, _go_evo_ch)
for _f, _dt in _bulba_dsh.items():
    _add8t(_f, "dynamax-shiny", "bulbapedia", _d_bsh, _dt)
for _f, _dt in _bulba_gsh.items():
    _add8t(_f, "gigantamax-shiny", "bulbapedia", _d_bsh, _dt)

# 2. Pokémon GO Wiki (Fandom)
_fan_dyn, _fan_dsh = _gr8t.parse_fandom_dynamax_dates(_f_dyn_t, _CAT8T)
for _f, _dt in _fan_dyn.items():
    _add8t(_f, "dynamax", "pogowiki", _d_fdyn, _dt)
for _f, _dt in _fan_dsh.items():
    _add8t(_f, "dynamax-shiny", "pogowiki", _d_fdyn, _dt)
for _f in _gr8t.parse_fandom_dynamax_list(_f_dlst_t, _CAT8T):
    _add8t(_f, "dynamax-shiny", "pogowiki", _d_fdlst, None)
_fan_gm_p, _fan_gsh_p = _gr8t.parse_fandom_gigantamax_list(_f_gmax_t, _CAT8T)
for _f in _fan_gm_p:
    _add8t(_f, "gigantamax", "pogowiki", _d_fgmax, None)
for _f in _fan_gsh_p:
    _add8t(_f, "gigantamax-shiny", "pogowiki", _d_fgmax, None)
for _yr in (2024, 2025, 2026):
    _yt, _ydoc = _wdoc(f"pogowiki:page:List of Pokémon forms by release date/{_yr}")
    if not _ydoc:
        continue
    _ygm, _ygsh = _gr8t.parse_fandom_yearly_gigantamax(_yt, _yr, _CAT8T)
    for _f, _dt in _ygm.items():
        _add8t(_f, "gigantamax", "pogowiki", _ydoc, _dt)
    for _f, _dt in _ygsh.items():
        _add8t(_f, "gigantamax-shiny", "pogowiki", _ydoc, _dt)

# 3. Poképédia
for _r in _gr8t.parse_pokepedia_chrono(_p_norm_t, _CAT8T, "== Pokémon Dynamax ==", "== Pokémon Gigamax ==", "dynamax"):
    if _r.get("form_id"):
        _add8t(_r["form_id"], "dynamax", "pokepedia", _d_pnorm, _r.get("date"))
for _r in _gr8t.parse_pokepedia_chrono(_p_sh_t, _CAT8T, "== Pokémon Dynamax ==", "== Formes d'événements ==", "dynamax-shiny"):
    if _r.get("form_id"):
        _add8t(_r["form_id"], "dynamax-shiny", "pokepedia", _d_psh, _r.get("date"))
for _f, _dt in _gr8t.parse_pokepedia_gigamax(_p_norm_t, _CAT8T, "== Pokémon Gigamax ==", "== Formes d'événements ==", r"=== Pokémon Gigamax ajoutés en ").items():
    _add8t(_f, "gigantamax", "pokepedia", _d_pnorm, _dt)
for _f, _dt in _gr8t.parse_pokepedia_gigamax(_p_sh_t, _CAT8T, "== Pokémon et formes ==", "== Pokémon Dynamax ==", r"=== Pokémon et formes chromatiques ajoutés en ").items():
    _add8t(_f, "gigantamax-shiny", "pokepedia", _d_psh, _dt)

# 4. Serebii
_s_dyn, _s_dsh, _s_gmax, _s_gsh = _gr8t.parse_serebii_maxbattles(_s_max_t, _CAT8T)
for _f in _s_dyn: _add8t(_f, "dynamax", "serebii", _d_smax, None)
for _f in _s_dsh: _add8t(_f, "dynamax-shiny", "serebii", _d_smax, None)
for _f in _s_gmax: _add8t(_f, "gigantamax", "serebii", _d_smax, None)
for _f in _s_gsh: _add8t(_f, "gigantamax-shiny", "serebii", _d_smax, None)

# ---------- vote & record ----------
_P8T = collections.defaultdict(collections.Counter)
_D8T = len(discreps)
_COLS8T = out["go_release"][0]
_csv8t = {(r["form_id"], r["variant"]) for r in read_csv("go_release")}

for (_fid, _var), _srcmap in sorted(_Obs8t.items(), key=lambda kv: (int(str(kv[0][0]).split("-")[0]), kv[0][0], kv[0][1])):
    if len(_srcmap) < 2:
        _P8T["skipped_1vote"][_var] += 1
        continue
    assert _fid in _GP8T, f"phase8t: form_id {_fid} not in go_pokemon"
    assert (_fid, _var) not in _PRIOR8T, f"phase8t: duplicate ({_fid}, {_var})"
    _dates = collections.Counter(v["date"] for v in _srcmap.values() if v["date"])
    _best = _dates.most_common()
    _date, _dn, _dstat = None, 0, None
    if _best and _best[0][1] >= 2 and (len(_best) == 1 or _best[1][1] < _best[0][1]):
        _date, _dn = _best[0]
        _dstat = "unanimous" if _dn >= 3 and len(_best) == 1 else "majority"
    _rel = "not-released" if (_date and _date > TODAY_8T) else "released"
    _pstat = "unanimous" if len(_srcmap) >= 3 else "majority"
    _verif = _dstat if (_date and _dstat and _dstat != _pstat) else _pstat
    _row = [_fid, _var, _date, None, 0, None, _rel]
    _rk = row_key(_fid, _var)
    _obs = []
    for _s, _v in _srcmap.items():
        _o = {"release_status": "released"}
        if _v["date"]:
            _o["released_on"] = _v["date"]
        _ag = True
        if _date and _v["date"] and _v["date"] != _date:
            _ag = False
        _obs.append((_s, _v["doc"], _o, _ag))
    _note = "date annoncée future (> 2026-12-25)" if _rel == "not-released" else None
    if _rel == "released" and _date is None and any(v["date"] for v in _srcmap.values()):
        _note = "sorti, date non retenue : les sources ne concordent pas sur le jour"
        _alts = [{"source": _s, "document_id": _v["doc"], "value": _v["date"]} for _s, _v in _srcmap.items() if _v["date"]]
        discreps.append(("go_release", _rk, "released_on", canon(None), "open", canon(_alts), _note))
        _P8T["open"][_var] += 1
    _rule = "majority" if any(not _a for *_, _a in _obs) else None
    p4_record("go_release", _rk, _row, _verif, _obs, note=_note, rule=_rule)
    out["go_release"][1].append(_row)
    if (_fid, _var) not in _csv8t:
        EXTRA_UPDATE_ITEMS.append(["go_release", _rk, "*", "insert", None, canon([_date, _rel]), None])
    _P8T["rows"][_var] += 1
    _P8T["status"][_verif] += 1
    if _date:
        _P8T["dated"][_var] += 1
    if _rel == "not-released":
        _P8T["not_released"][_var] += 1

_P8T["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in discreps[_D8T:])
print("phase8t", json.dumps({k: dict(v) for k, v in _P8T.items()}, ensure_ascii=False))
