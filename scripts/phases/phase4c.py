# Phase 4, lot 4c: GO event forms (costumes), Apex Shadow Lugia / Ho-Oh and Armored Mewtwo.
#   form (category 'go-costume' for the 111 costume templates, 'event' for 249-apex, 250-apex, 150-armored; introduced_game_id 'go';
#   no form_game), go_pokemon, go_learnset, go_costume, go_release (normal / shiny; shadow / purified for Apex), form names.
# Validated by the owner on 2026-12-02 ("ajoute les 114 formes GO"). Schema 1.4.0 unchanged.
# Rule 2 of 3 as before: first appearance and shiny dates only when two wikis give the same day; a form name only when two wikis give
# the same text. GAME_MASTER templates that no wiki entry can be tied to unambiguously keep their row but no date, shiny flag or name.
# Pokédex costumes (costumes.json) without a template in the current GAME_MASTER are listed in `discrepancy`, not added as rows.
import importlib.util, pathlib
_spec = importlib.util.spec_from_file_location("costume_lib", ROOT / "scripts/phases/costume_lib.py")
cl = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(cl)

P4C = collections.defaultdict(collections.Counter)
_D4C = len(discreps)
TODAY = os.environ.get("DATA_VERSION", "2026.12.02")[:10].replace(".", "-")   # the vote refuses future dates (used by decide())

# ----------------------------------------------------------------------------- sources
E_TXT, d_bevt = _wdoc("bulbapedia-go:page:Event Pokémon (GO)")
FR_TXT, d_fre = _wdoc("pogowiki:page:List of Event Pokémon by release date")
FL_TXT, d_fle = _wdoc("pogowiki:page:Event Pokémon")
PN_TXT, d_pn = _wdoc("pokepedia-go:page:Chronologie d'ajout des Pokémon dans Pokémon GO")
PS_TXT, d_ps = _wdoc("pokepedia-go:page:Chronologie d'ajout des Pokémon chromatiques dans Pokémon GO")
SH_B, d_bsh = _wdoc("bulbapedia-go:page:List of Shadow Pokémon in Pokémon GO")
SH_F, d_fsh = _wdoc("pogowiki:page:List of Shadow Pokémon by release date")

_tr = [dict(zip(out["translation"][0], r)) for r in out["translation"][1]]
SPM = cl.species_maps(_tr)
EV = cl.parse_bulba_events(E_TXT)
WIN = cl.build_windows(EV)
BCODES = collections.defaultdict(list)           # (dex, code) -> entries
for e in EV: BCODES[(e["dex"], e["code"])].append(e)
def _clean(s):
    s = re.sub(r"\{\{anchor\|[^}]*\}\}", "", s or "")
    s = re.sub(r"\{\{[a-z]+\|([^}|]+)(?:\|[^}]*)?\}\}", r"\1", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()
BLABEL = {}
for e in EV: BLABEL.setdefault((e["dex"], e["code"]), _clean(e["label"]))
F_REL = cl.parse_fandom_release(FR_TXT, SPM["en"])
F_LAB = cl.parse_fandom_labels(FL_TXT, SPM["en"])
PP_N = cl.parse_pokepedia_events(PN_TXT, "== Formes d'événements ==", "== Pokémon Obscurs ==")
PP_S = cl.parse_pokepedia_events(PS_TXT, "== Formes d'événements ==", "== Pokémon Obscurs ==")
F_LINK, F_LINK_WHY = cl.link_fandom_codes(F_REL, F_LAB, WIN, BLABEL)            # (dex, fandom code) -> Bulbapedia code
PN_LINK = {(e["dex"], e["date"], e["label_fr"]): c for e, c, r in cl.link_by_window(PP_N, WIN) if c}
PS_LINK = {(e["dex"], e["date"], e["label_fr"]): c for e, c, r in cl.link_by_window(PP_S, WIN, shiny_windows=True) if c}

# ----------------------------------------------------------------------------- the 114 forms
CLS = {}
for item in P4["skipped_templates"]:
    t, _, kind = item.partition(":")
    dex, suf, p_ = gm_tpl[t]
    if dex in (774, 999) or "SPINDA_" in t: continue
    if suf == "A" and dex == 150: CLS[t] = "armored"
    elif suf == "S" and dex in (249, 250): CLS[t] = "apex"
    elif suf == "S": continue                      # Raikou / Entei / Suicune / Latias / Latios: not in this lot
    elif kind == "costume": CLS[t] = "costume"
assert collections.Counter(CLS.values()) == {"costume": 111, "apex": 2, "armored": 1}, collections.Counter(CLS.values())

PXC = {}                                           # Pokédex costume ids (compared, and reused as ids when the match is unique)
_pxfile = pathlib.Path("/workspace/pokedex/docs/data/costumes.json")
if _pxfile.exists():
    for lst_ in json.load(open(_pxfile, encoding="utf-8"))["s"].values():
        for c_ in lst_: PXC[c_["id"]] = c_
_cnn = cl._nn
def _kebab(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def _event_key(suf):
    def tok(x):
        return {"GOFEST": "GOFest", "GOTOUR": "GoTour", "WCS": "WCS"}.get(x, x.capitalize())
    return "".join(tok(x) for x in suf.split("_"))

costumes = sorted(t for t, k in CLS.items() if k == "costume")
LINK, USED = cl.link_gm([{"dex": gm_tpl[t][0], "suffix": gm_tpl[t][1], "template": t} for t in costumes], WIN, BLABEL)
LINK["V0150_POKEMON_MEWTWO_A"] = ("A", "exact")        # same MSP code as the Bulbapedia event list

NEWF = {}                                                  # form id -> dict
def _slug_for(dex, suf):
    return f"{SP_SLUG[dex]}-{_kebab(suf)}"
used_ids, used_slugs = set(FORMS), {f["slug"] for f in FORMS.values()}
for t in costumes:
    dex, suf, p_ = gm_tpl[t]
    code = LINK.get(t, (None, None))[0]
    cand = [f"{dex}-{code.lower()}" if code else None, f"{dex}-{_cnn(suf)}"]
    pid = next((c for c in cand if c and c in PXC), None)           # id of the Pokédex when it matches
    fid = pid or f"{dex}-{_cnn(suf)}"
    how = ("pokedex" if pid else "gm-suffix")
    assert fid not in used_ids and _slug_for(dex, suf) not in used_slugs, (fid, t)
    used_ids.add(fid); used_slugs.add(_slug_for(dex, suf))
    NEWF[fid] = {"template": t, "dex": dex, "suffix": suf, "category": "go-costume", "code": code, "link": LINK.get(t, (None, None))[1],
                 "id_from": how, "event_key": (PXC[fid]["x"] if pid else _event_key(suf)), "slug": _slug_for(dex, suf)}
for t, fid, suf in (("V0249_POKEMON_LUGIA_S", "249-apex", "apex"), ("V0250_POKEMON_HO_OH_S", "250-apex", "apex"),
                    ("V0150_POKEMON_MEWTWO_A", "150-armored", "armored")):
    dex = gm_tpl[t][0]
    assert fid not in used_ids
    NEWF[fid] = {"template": t, "dex": dex, "suffix": gm_tpl[t][1], "category": "event", "code": LINK.get(t, (None, None))[0],
                 "link": LINK.get(t, (None, None))[1], "id_from": "plan", "event_key": None, "slug": f"{SP_SLUG[dex]}-{suf}"}
    assert NEWF[fid]["slug"] not in used_slugs

_fh = out["form"][0]
default_of = {int(f["species_id"]): fid for fid, f in FORMS.items() if str(f["is_default"]) == "1"}
fo_rows = []
for i, (fid, n) in enumerate(sorted(NEWF.items(), key=lambda kv: (kv[1]["dex"], kv[0]))):
    row = [fid, n["dex"], n["slug"], n["category"], 0, 0, default_of[n["dex"]], "go", 10000 + i, None, None, None]
    out["form"][1].append(row)
    FORMS[fid] = dict(zip(_fh, row)); forms_of[n["dex"]].append(fid)
    obs = [("go-gm", d_gm, {"template": n["template"]}, True)]
    if n["code"]: obs.append(("bulbapedia", d_bevt, {"msp": f"{n['dex']:04d}{n['code']}"}, True))
    p4_record("form", row_key(fid), row, "game-data", obs)
    out["external_id"][1].append(["form", fid, "slug", n["slug"]])
    out["external_id"][1].append(["form", fid, "go-template", n["template"]])
    P4C["form"][n["category"]] += 1
    P4C["id_from"][n["id_from"]] += 1

# ----------------------------------------------------------------------------- go_pokemon (same fields as lot 4a) + learnsets
gp_new = []
for fid, n in sorted(NEWF.items()):
    t = n["template"]; p_ = gm_tpl[t][2]; st_ = p_["stats"]
    t1, t2 = _types(p_.get("type"), p_.get("type2"))
    third, sh_ = p_.get("thirdMove", {}), p_.get("shadow", {})
    enc = p_.get("encounter", {})
    row = {"form_id": fid, "valid_from": GM_DATE, "valid_to": None, "template_id": t, "base_atk": st_["baseAttack"], "base_def": st_["baseDefense"],
           "base_sta": st_["baseStamina"], "type1_id": t1, "type2_id": t2, "buddy_km": p_.get("kmBuddyDistance"), "candy_to_evolve": p_.get("candyToEvolve"),
           "third_move_stardust": third.get("stardustToUnlock"), "third_move_candy": third.get("candyToUnlock"),
           "purify_stardust": sh_.get("purificationStardustNeeded"), "purify_candy": sh_.get("purificationCandyNeeded"),
           "base_capture_rate": enc.get("baseCaptureRate"), "base_flee_rate": enc.get("baseFleeRate"), "extra": None,
           "is_tradable": 1 if p_.get("isTradable") else 0, "is_transferable": 1 if p_.get("isTransferable") else 0}
    gp_new.append(row)
    stats = {"atk": row["base_atk"], "def": row["base_def"], "sta": row["base_sta"], "types": [t1, t2]}
    obs = [("go-gm", d_gm, dict(stats, template=t), True)]
    po = GMO.get(t, {}).get("pokemonSettings")
    if po and po.get("stats"):
        ov = {"atk": po["stats"].get("baseAttack"), "def": po["stats"].get("baseDefense"), "sta": po["stats"].get("baseStamina")}
        ok = ov == {k: stats[k] for k in ("atk", "def", "sta")}
        obs.append(("go-gm", d_gmo, dict(ov, snapshot=GMO_DATE), ok)); P4C["stats_cross"]["pokeminers:" + ("ok" if ok else "diff")] += 1
    else:
        P4C["stats_cross"]["pokeminers:absent"] += 1
    p4_record("go_pokemon", row_key(fid, GM_DATE), [row[c] for c in GP_COLS], "game-data", obs)
    P4C["go_pokemon"][n["category"]] += 1
gp_rows.extend(gp_new)
out["go_pokemon"][1].extend([[r[c] for c in GP_COLS] for r in gp_new])
GO_FORMS.update(NEWF)
BASE_STATS = {}
for fid, n in NEWF.items():
    bt = next((tt for tt, (d_, s_, p0) in gm_tpl.items() if d_ == n["dex"] and s_ == "" and tt in TPL_FORM), None)
    if bt:
        b_ = gm_tpl[bt][2]["stats"]; v_ = gm_tpl[n["template"]][2]["stats"]
        if b_ != v_: P4C["stats_differ_from_base"][fid] += 1

gl_new = []; _ls = {(r[0], r[1]) for r in out["go_learnset"][1]}
for fid, n in sorted(NEWF.items()):
    t = n["template"]; p_ = gm_tpl[t][2]
    gmset = {}
    for k, st_ in (("quickMoves", "normal"), ("cinematicMoves", "normal"), ("eliteQuickMove", "elite"), ("eliteCinematicMove", "elite")):
        for mid in p_.get(k, []) or []:
            if mid in GO_MOVES and mid not in gmset: gmset[mid] = st_
    for mid, st_ in sorted(gmset.items()):
        gl_new.append([fid, mid, st_, GM_DATE, None]); _ls.add((fid, mid)); P4C["learnset"][st_] += 1
        p4_record("go_learnset", row_key(fid, mid, GM_DATE), gl_new[-1], "game-data", [("go-gm", d_gm, {"list": st_, "template": t}, True)])
    if CLS[t] == "apex":                      # AEROBLAST_PLUS / SACRED_FIRE_PLUS (shadow), …_PLUS_PLUS (purified)
        sh_ = p_["shadow"]
        for mv_, st_ in ((sh_.get("shadowChargeMove"), "shadow-only"), (sh_.get("purifiedChargeMove"), "purified-only")):
            assert mv_ in GO_MOVES, mv_
            gl_new.append([fid, mv_, st_, GM_DATE, None]); P4C["learnset"][st_ + ":" + mv_] += 1
            p4_record("go_learnset", row_key(fid, mv_, GM_DATE), gl_new[-1], "game-data", [("go-gm", d_gm, {"template": t, "shadow": sh_}, True)])
out["go_learnset"][1].extend(gl_new)

# ----------------------------------------------------------------------------- observations per form (one per wiki)
# srcmap[(fid, variant)][source] = {date, available, doc}; same shape as lot 4b-2 so decide() can be reused
OBS = collections.defaultdict(dict)
FRDATE = {"normal": collections.defaultdict(list), "shiny": collections.defaultdict(list)}
for e in F_REL:
    c = F_LINK.get((e["dex"], e["fcode"]))
    if c: FRDATE["shiny" if e["shiny"] else "normal"][(e["dex"], c)].append(e["date"])
PPDATE = {"normal": collections.defaultdict(list), "shiny": collections.defaultdict(list)}
for (d_, date_, lab_), c in PN_LINK.items(): PPDATE["normal"][(d_, c)].append(date_)
for (d_, date_, lab_), c in PS_LINK.items(): PPDATE["shiny"][(d_, c)].append(date_)

for fid, n in NEWF.items():
    code, dex = n["code"], n["dex"]
    if not code or (dex, code) not in BCODES: continue
    es = BCODES[(dex, code)]
    dated = sorted(e["start"] for e in es if e["start"])
    shiny_dated = sorted(e["start"] for e in es if e["start"] and e["shiny"])
    OBS[(fid, "normal")]["bulbapedia"] = {"date": dated[0] if dated else None, "available": True, "doc": d_bevt}
    OBS[(fid, "shiny")]["bulbapedia"] = {"date": shiny_dated[0] if shiny_dated else None, "available": bool(shiny_dated or any(e["shiny"] for e in es)), "doc": d_bevt}
    for var in ("normal", "shiny"):
        fd = sorted(FRDATE[var].get((dex, code), []))
        if fd: OBS[(fid, var)]["pogowiki"] = {"date": fd[0], "available": True, "doc": d_fre}
        pd_ = sorted(PPDATE[var].get((dex, code), []))
        if pd_: OBS[(fid, var)]["pokepedia"] = {"date": pd_[0], "available": True, "doc": d_pn if var == "normal" else d_ps}

# Apex Shadow: Bulbapedia (lop/shadow/GO 0249A / 0250A), Pokémon GO Wiki (release-date list), Poképédia (Pokémon Obscurs)
AP_B = cl.parse_bulba_apex(SH_B)
AP_F = cl.parse_fandom_apex(SH_F)
AP_P = cl.parse_pokepedia_apex(PN_TXT)
_en = {v: k for k, v in SPM["en"].items()}
_fr = {v: k for k, v in SPM["fr"].items()}
for fid, dex, nm_en, nm_fr in (("249-apex", 249, "Lugia", "Lugia"), ("250-apex", 250, "Ho-Oh", "Ho-Oh")):
    if AP_B.get(dex): OBS[(fid, "shadow")]["bulbapedia"] = {"date": AP_B[dex], "available": True, "doc": d_bsh}
    if AP_F.get(nm_en): OBS[(fid, "shadow")]["pogowiki"] = {"date": AP_F[nm_en], "available": True, "doc": d_fsh}
    if AP_P.get(nm_fr): OBS[(fid, "shadow")]["pokepedia"] = {"date": AP_P[nm_fr], "available": True, "doc": d_pn}

# ----------------------------------------------------------------------------- vote → go_release (same recording as 4b2)
def _emit_release(d, note0=None):
    row = [d[c] for c in COLS]
    rk = row_key(d["form_id"], d["variant"])
    srcmap = d["srcmap"]
    obs, chosen_date = [], d["released_on"]
    for s_, v in srcmap.items():
        o_ = {"release_status": "released" if v["available"] else "not-released"}
        if v["date"]: o_["released_on"] = v["date"]
        agrees = ((v["available"] and d["release_status"] == "released") or ((not v["available"]) and d["release_status"] == "not-released"))
        if chosen_date and v["date"] and v["date"] != chosen_date: agrees = False
        obs.append((s_, v["doc"], o_, agrees))
    note = d.get("note") or note0
    if d["release_status"] == "released" and d["released_on"] is None and any(v["date"] for v in srcmap.values()):
        note = (note + "; " if note else "") + "sorti, date non retenue : les sources ne concordent pas sur le jour"
        alts = [{"source": s_, "document_id": v["doc"], "value": v["date"]} for s_, v in srcmap.items() if v["date"]]
        discreps.append(("go_release", rk, "released_on", canon(None), "open", canon(alts), note)); P4C["open"]["released_on"] += 1
    rule = "majority" if any(not a_ for *_, a_ in obs) and d["verif"] != "game-data" else None
    p4_record("go_release", rk, row, d["verif"], obs, note=note, rule=rule)
    out["go_release"][1].append(row)
    P4C["rows"][d["variant"] + ":" + NEWF[d["form_id"]]["category"]] += 1
    P4C["status"][d["verif"]] += 1
    if d["released_on"]: P4C["dated"][d["variant"] + ":" + NEWF[d["form_id"]]["category"]] += 1
    elif d["release_status"] == "released": P4C["undated"][d["variant"] + ":" + NEWF[d["form_id"]]["category"]] += 1

DEC = {}
for (fid, var), srcmap in sorted(OBS.items()):
    d = decide(fid, var, srcmap)
    if not d: P4C["no_decision"][var] += 1; continue
    DEC[(fid, var)] = d
    _emit_release(d)
    if fid in ("249-apex", "250-apex") and d["release_status"] == "released":
        pur = {**d, "variant": "purified", "verif": "majority", "srcmap": {s: {**v, "derived": "purified-from-shadow"} for s, v in d["srcmap"].items()},
               "note": "toute forme Obscure confirmée peut être purifiée"}
        DEC[(fid, "purified")] = pur; _emit_release(pur)

# ----------------------------------------------------------------------------- go_costume
gc_rows = []
for fid, n in sorted(NEWF.items()):
    if n["category"] != "go-costume": continue
    dn, ds = DEC.get((fid, "normal")), DEC.get((fid, "shiny"))
    first_seen = dn["released_on"] if dn and dn["release_status"] == "released" else None
    shiny = 1 if (ds and ds["release_status"] == "released") else None
    row = [fid, n["event_key"], first_seen, shiny]
    obs = [("go-gm", d_gm, {"template": n["template"], "event_key": n["event_key"]}, True)]
    st = "game-data"
    if first_seen or shiny:
        st = "majority"
        for var, d in (("normal", dn), ("shiny", ds)):
            if d:
                for s_, v in d["srcmap"].items():
                    if v["available"]: obs.append((s_, v["doc"], {var: v["date"]}, d["release_status"] == "released" and (not d["released_on"] or v["date"] == d["released_on"])))
    p4_record("go_costume", row_key(fid), row, st, obs)
    gc_rows.append(row)
    P4C["go_costume"]["rows"] += 1
    if first_seen: P4C["go_costume"]["first_seen"] += 1
    if shiny: P4C["go_costume"]["shiny_1"] += 1
out["go_costume"] = (["form_id", "event_key", "first_seen", "shiny"], gc_rows)

# ----------------------------------------------------------------------------- names: two wikis, same text (Bulbapedia / Pokémon GO Wiki labels)
_F_BY_CODE = collections.defaultdict(list)
for (d_, fc), c in F_LINK.items(): _F_BY_CODE[(d_, c)].append(F_LAB.get((d_, fc)))
d_names = collections.Counter()
for fid, n in sorted(NEWF.items()):
    code, dex = n["code"], n["dex"]
    if not code: d_names["no-link"] += 1; continue
    b = BLABEL.get((dex, code)); f = next((x for x in _F_BY_CODE.get((dex, code), []) if x), None)
    if not b or not f: d_names["one-source"] += 1; continue
    rk = row_key("form", fid, "form_name", "en", None, None)
    same = _cnn(b) == _cnn(f)
    n0 = len(citations)
    for s_, dd_, v_, ag_ in (("bulbapedia", d_bevt, b, True), ("pogowiki", d_fle, f, same)):
        citations.append(("translation", rk, "text", dd_, canon(v_), 1 if ag_ else 0))
    if same:
        out["translation"][1].append(["form", fid, "form_name", "en", None, None, b, 0]); d_names["en:published"] += 1
        verifs.append(("translation", rk, "text", "unanimous", sha256_text(canon(b)),
                       sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(v_))}" for s_, v_ in (("bulbapedia", b), ("pogowiki", f)))))))
    else:
        d_names["en:disagree"] += 1
        del citations[n0:]              # not stored (as for the form names of lot 1b); the disagreement is listed as a discrepancy
        discreps.append(("translation", rk, "text", canon(None), "open",
                         canon([{"source": "bulbapedia", "document_id": d_bevt, "value": b}, {"source": "pogowiki", "document_id": d_fle, "value": f}]),
                         "deux wikis, deux libellés : non publié"))
d_names["fr:single-source (Poképédia)"] = len({(d_, c) for (d_, _dt, _l), c in PN_LINK.items() if any(n_["dex"] == d_ and n_["code"] == c for n_ in NEWF.values())})
P4C["names"] = d_names

# ----------------------------------------------------------------------------- Pokédex costumes without a GAME_MASTER template → discrepancy (no row)
OURS = set(NEWF)
px_only = sorted((i for i in PXC if i not in OURS), key=lambda i: (int(i.split("-")[0]), i))
for i in px_only:
    dex = int(i.split("-")[0]); code = i.split("-", 1)[1]
    cc = next((c for (d_, c) in BCODES if d_ == dex and c.lower() == code), None)
    alt = [{"source": "bulbapedia", "document_id": d_bevt, "value": f"{dex:04d}{cc}"}] if cc else []
    discreps.append(("go_costume", row_key(i), "*", canon(None), "open", canon(alt),
                     "costume du Pokédex sans gabarit dans le GAME_MASTER actuel" + (" ; présent dans la liste Bulbapedia" if cc else " ; absent aussi de la liste Bulbapedia")))
    P4C["pokedex_without_template"]["in_bulbapedia" if cc else "pokedex_only"] += 1
P4C["pokedex_without_template"]["total"] = len(px_only)

# Pokédex costumes that we did load: shiny=1 in costumes.json but not confirmed by two wikis
_sh_by = {r[0]: r[3] for r in gc_rows}
for fid, n in NEWF.items():
    if n["category"] != "go-costume" or fid not in PXC: continue
    pxsh = 1 if PXC[fid].get("sh") else 0
    ours = _sh_by.get(fid)
    if pxsh == 1 and ours != 1:
        discreps.append(("go_costume", row_key(fid), "shiny", canon(ours), "open",
                         canon([{"source": "pokedex", "value": 1}]),
                         "Pokédex marque shiny=1 ; non retenu : deux sources ne s'accordent pas"))
        P4C["pokedex_shiny"]["unconfirmed"] += 1
    elif pxsh == 0 and ours == 1:
        discreps.append(("go_costume", row_key(fid), "shiny", canon(1), "open",
                         canon([{"source": "pokedex", "value": 0}]),
                         "deux wikis confirment le chromatique ; le Pokédex le laisse à 0"))
        P4C["pokedex_shiny"]["pokedex_missing"] += 1

# ----------------------------------------------------------------------------- stats and details file
_dd = discreps[_D4C:]
P4C["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in _dd)
LOT4C = {k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P4C.items()}
LOT4C["links"] = {"rules": dict(collections.Counter(r for _, r in LINK.values())), "gm_costumes": len(costumes), "linked": sum(1 for t in costumes if t in LINK),
                  "fandom_codes_linked": len(F_LINK), "pokepedia_normal_linked": len(PN_LINK), "pokepedia_shiny_linked": len(PS_LINK)}
LOT4C["forms"] = {fid: {k: n[k] for k in ("template", "category", "code", "link", "id_from", "event_key")} for fid, n in sorted(NEWF.items())}
LOT4C["pokedex_without_template_ids"] = px_only
LOT4C["apex"] = {"bulbapedia": AP_B and {k: AP_B[k] for k in (249, 250) if k in AP_B}, "pogowiki": AP_F, "pokepedia": AP_P}
LOT4C["discrepancy_items"] = [{"table": d_[0], "row": d_[1], "column": d_[2], "rule": d_[4], "note": d_[6]} for d_ in _dd if d_[0] != "go_costume"]
P4["lot4c"] = LOT4C
P4["counts"].update({t: len(out[t][1]) for t in ("go_pokemon", "go_learnset", "go_release", "go_costume")})
P4["counts"]["form_go"] = len(NEWF)
json.dump(P4, open(ROOT / "reports/phase4-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase4c", json.dumps({k: LOT4C[k] for k in ("form", "go_pokemon", "learnset", "rows", "dated", "undated", "go_costume", "names", "links", "pokedex_without_template", "discrepancies")
                              if k in LOT4C}, ensure_ascii=False, default=list))
