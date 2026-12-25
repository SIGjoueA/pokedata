# Phase 4, lot 4b-2: go_release (sorties, shiny daté si 2 sources concordent, Obscur / Purifié).
# Règle 2 sur 3 (Bulbapedia, Pokémon GO Wiki, Poképédia ; Serebii vote la présence, rarement la date).
# Le GAME_MASTER a des gabarits pour des espèces pas encore sorties : il ne décide pas du release_status.
import importlib.util
_spec = importlib.util.spec_from_file_location("go_release_lib", ROOT / "scripts/phases/go_release_lib.py")
gr = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(gr)

P4B2 = collections.defaultdict(collections.Counter)
_D4B2 = len(discreps)
CAT = gr.catalog_from_out(out, gp_rows)
TODAY = "2026-12-01"

def _page(key):
    t_, d_ = _wdoc(key)
    return (t_ or ""), d_

B_AVAIL, d_bavail = _page("bulbapedia-go:page:List of Pokémon by availability in Pokémon GO")
B_SHINY, d_bshiny = _page("bulbapedia-go:page:List of Shiny Pokémon in Pokémon GO")
B_SHADOW, d_bshad = _page("bulbapedia-go:page:List of Shadow Pokémon in Pokémon GO")
F_SHINY, d_fshiny = _page("pogowiki:page:List of Shiny Pokémon")
F_SHDAT, d_fshdat = _page("pogowiki:page:List of Shiny Pokémon release dates")
F_SHADOW, d_fshadowl = _page("pogowiki:page:List of Shadow Pokémon")
F_SHADAT, d_fshadat = _page("pogowiki:page:List of Shadow Pokémon by release date")
P_NORM, d_pnorm = _page("pokepedia-go:page:Chronologie d'ajout des Pokémon dans Pokémon GO")
P_SHINY, d_pshiny = _page("pokepedia-go:page:Chronologie d'ajout des Pokémon chromatiques dans Pokémon GO")
S_SHINY, d_sshiny = _page("serebii-go:shiny")
S_SHADOW, d_sshadow = _page("serebii-go:shadowpokemon")

# one observation per (form, variant, source): earliest date, available flag, document
Obs = collections.defaultdict(dict)  # (fid, variant) -> source -> {date, available, doc}

RELEASE_ALIAS = {str(dex): target for (dex, suf), target in GM_ALIAS.items() if suf == "" and target and target != str(dex)}

def add(fid, variant, source, doc, date=None, available=True):
    if not fid or doc is None:
        return
    fid = RELEASE_ALIAS.get(fid, fid)
    cur = Obs[(fid, variant)].get(source)
    if cur is None:
        Obs[(fid, variant)][source] = {"date": date, "available": available, "doc": doc}
        return
    # same source, another page: available if any page says so; keep the earliest date
    if available:
        cur["available"] = True
    if date and (not cur["date"] or date < cur["date"]):
        cur["date"] = date
        cur["doc"] = doc  # document that carries the date we keep

# ---------- parse ----------
ba = gr.parse_bulba_availability(B_AVAIL, CAT)
for r in ba["releases"] + ba["megas"]:
    if r.get("form_id"):
        add(r["form_id"], r.get("variant") or "normal", "bulbapedia", d_bavail, r.get("date"), True)
for r in ba["unreleased"]:
    if r.get("form_id"):
        # only mark not-available if we don't already have a release
        if "bulbapedia" not in Obs.get((r["form_id"], "normal"), {}):
            add(r["form_id"], "normal", "bulbapedia", d_bavail, None, False)

for r in gr.flatten_bulba_shiny(gr.parse_bulba_shiny(B_SHINY, CAT), CAT):
    var = "shiny" if r["variant"] != "mega" else "shiny"  # mega shiny still variant=shiny on the mega form
    add(r["form_id"], "shiny", "bulbapedia", d_bshiny, r.get("date"), True)

for r in gr.parse_bulba_shadow(B_SHADOW, CAT):
    if r.get("form_id"):
        add(r["form_id"], "shadow", "bulbapedia", d_bshad, r.get("date"), True)
        if r.get("shiny"):
            add(r["form_id"], "shadow-shiny", "bulbapedia", d_bshad, None, True)  # flag = presence, not the Shadow debut date

for y in range(2016, 2027):
    key = f"pogowiki:page:List of Pokémon forms by release date/{y}"
    txt, doc_ = _page(key)
    if not doc_:
        continue
    for r in gr.parse_fandom_yearly(txt, y, CAT, "Regular"):
        if r.get("form_id"):
            add(r["form_id"], r.get("variant") or "normal", "pogowiki", doc_, r.get("date"), True)
    for r in gr.parse_fandom_yearly(txt, y, CAT, "Shiny"):
        if r.get("form_id"):
            add(r["form_id"], "shiny", "pogowiki", doc_, r.get("date"), True)

for r in gr.parse_fandom_shiny_list(F_SHINY, CAT):
    if r.get("form_id"):
        add(r["form_id"], "shiny", "pogowiki", d_fshiny, None, r.get("available", True))

for r in gr.parse_fandom_shadow_dates(F_SHADAT, CAT):
    if r.get("form_id"):
        add(r["form_id"], r["variant"], "pogowiki", d_fshadat, r.get("date"), True)

for r in gr.parse_pokepedia_chrono(P_NORM, CAT, "== Pokémon et formes ==", "== Méga-Pokémon et Primo-Résurgences ==", "normal"):
    if r.get("form_id"):
        add(r["form_id"], "normal", "pokepedia", d_pnorm, r.get("date"), True)
for r in gr.parse_pokepedia_chrono(P_NORM, CAT, "== Méga-Pokémon et Primo-Résurgences ==", "== Pokémon Dynamax ==", "mega"):
    if r.get("form_id"):
        add(r["form_id"], "mega", "pokepedia", d_pnorm, r.get("date"), True)
for r in gr.parse_pokepedia_chrono(P_NORM, CAT, "== Pokémon Obscurs ==", "== Notes et références ==", "shadow"):
    if r.get("form_id"):
        add(r["form_id"], "shadow", "pokepedia", d_pnorm, r.get("date"), True)
for r in gr.parse_pokepedia_chrono(P_SHINY, CAT, "== Pokémon et formes ==", "== Pokémon Dynamax ==", "shiny"):
    if r.get("form_id"):
        add(r["form_id"], "shiny", "pokepedia", d_pshiny, r.get("date"), True)
for r in gr.parse_pokepedia_chrono(P_SHINY, CAT, "== Pokémon Obscurs ==", "== Notes et références ==", "shadow-shiny"):
    if r.get("form_id"):
        add(r["form_id"], "shadow-shiny", "pokepedia", d_pshiny, r.get("date"), True)

for r in gr.parse_serebii_shiny(S_SHINY, CAT):
    if r.get("form_id"):
        add(r["form_id"], "shiny", "serebii", d_sshiny, None, True)
for r in gr.parse_serebii_shadow(S_SHADOW, CAT):
    if r.get("form_id"):
        add(r["form_id"], "shadow", "serebii", d_sshadow, r.get("date"), True)

# ---------- vote ----------
# A date is published only when at least two sources give the exact same day.
# Presence (released / not-released) also needs two sources, except not-released
# can be 2 "not available" votes, or 1 explicit unreleased + absence from the others
# is not enough (absence is not a vote).
gr_rows = []
# also purified: derived from shadow (every confirmed Shadow can be purified)

def decide(fid, variant, srcmap):
    # srcmap: source -> {date, available, doc}
    yes = [s for s, v in srcmap.items() if v["available"]]
    no = [s for s, v in srcmap.items() if not v["available"]]
    dates = collections.Counter(v["date"] for s, v in srcmap.items() if v["available"] and v["date"])
    best = dates.most_common()
    date, date_n, date_status = None, 0, None
    if best and best[0][1] >= 2 and (len(best) == 1 or best[1][1] < best[0][1]):
        date, date_n = best[0]
        date_status = "unanimous" if date_n >= 3 and len(best) == 1 else "majority"
    status, rel = None, None
    if len(yes) >= 2:
        rel = "released"
        # a future agreed date is still announced, not yet out
        if date and date > TODAY:
            rel = "not-released"
        status = "unanimous" if len(yes) >= 3 and not no else "majority"
    elif len(no) >= 2 and len(yes) == 0:
        rel = "not-released"
        status = "unanimous" if len(no) >= 3 else "majority"
    elif len(no) and len(yes) and len(no) >= len(yes) and len(no) >= 2:
        rel = "not-released"
        status = "majority"
    else:
        return None
    if date and date_status is None and date_n < 2:
        date = None  # published as released, date not verified
    return {"form_id": fid, "variant": variant, "released_on": date, "methods": None,
            "is_regional": 0, "region_note": None, "release_status": rel,
            "verif": status if not (date and date_status and date_status != status) else date_status,
            "srcmap": srcmap, "date_status": date_status, "n_yes": len(yes), "n_no": len(no)}

decided = []
for (fid, variant), srcmap in sorted(Obs.items(), key=lambda kv: (int(str(kv[0][0]).split("-")[0]), kv[0][0], kv[0][1])):
    d = decide(fid, variant, srcmap)
    if d:
        decided.append(d)

# purified: same forms and dates as confirmed shadow
for d in list(decided):
    if d["variant"] == "shadow" and d["release_status"] == "released":
        # don't overwrite a direct observation
        if ("purified" not in [x["variant"] for x in decided if x["form_id"] == d["form_id"]]
                and (d["form_id"], "purified") not in Obs):
            decided.append({**d, "variant": "purified", "verif": "majority",
                            "srcmap": {s: {**v, "derived": "purified-from-shadow"} for s, v in d["srcmap"].items()},
                            "note": "toute forme Obscure confirmée peut être purifiée"})

# shadow-shiny propagation: any confirmed Shadow evolution whose ancestor has confirmed shadow-shiny
_evo_parents_4b2 = collections.defaultdict(set)
for _er in out["evolution"][1]:
    _evo_parents_4b2[_er[2]].add(_er[1])
_ss_confirmed = {d["form_id"]: d for d in decided if d["variant"] == "shadow-shiny" and d["release_status"] == "released"}
_sh_confirmed = {d["form_id"]: d for d in decided if d["variant"] == "shadow" and d["release_status"] == "released"}
def _ss_ancestor(fid):
    seen, st = set(), list(_evo_parents_4b2.get(fid, ()))
    while st:
        x = st.pop()
        if x in seen: continue
        seen.add(x)
        if x in _ss_confirmed: return x
        st.extend(_evo_parents_4b2.get(x, ()))
    return None
for _fid in sorted(_sh_confirmed):
    if _fid not in _ss_confirmed:
        _anc = _ss_ancestor(_fid)
        if _anc:
            _ad = _ss_confirmed[_anc]
            decided.append({"form_id": _fid, "variant": "shadow-shiny", "released_on": None, "methods": None,
                            "is_regional": 0, "region_note": None, "release_status": "released", "verif": "majority",
                            "srcmap": {s: {**v, "date": None, "derived": f"shadow-shiny-from-ancestor:{_anc}"} for s, v in _ad["srcmap"].items()},
                            "date_status": None, "n_yes": _ad["n_yes"], "n_no": 0,
                            "note": f"évolution Obscure d'une forme Obscure chromatique confirmée ({_anc})"})

# 659 (Sapereau) shadow-shiny: Bulbapedia indique shiny=yes, contredit par Fandom et Poképédia (majorité 2/3 : non sorti)
if "bulbapedia" in Obs.get(("659", "shadow-shiny"), {}) and ("659", "shadow-shiny") not in {(d["form_id"], d["variant"]) for d in decided}:
    discreps.append(("go_release", row_key("659", "shadow-shiny"), "release_status", canon("not-released"), "majority",
                     canon([{"source": "bulbapedia", "document_id": d_bshad, "value": "released"}]),
                     "Sapereau Obscur chromatique : Bulbapedia indique shiny=yes, contredit par Pokémon GO Wiki (Fandom) et Poképédia (non sorti en chromatique Obscur)"))

COLS = ["form_id", "variant", "released_on", "methods", "is_regional", "region_note", "release_status"]
for d in decided:
    row = [d[c] for c in COLS]
    rk = row_key(d["form_id"], d["variant"])
    srcmap = d["srcmap"]
    obs = []
    chosen_date = d["released_on"]
    for s_, v in srcmap.items():
        o_ = {"release_status": "released" if v["available"] else "not-released"}
        if v["date"]:
            o_["released_on"] = v["date"]
        agrees = ((v["available"] and d["release_status"] == "released") or
                  ((not v["available"]) and d["release_status"] == "not-released"))
        if chosen_date and v["date"] and v["date"] != chosen_date:
            agrees = False
        obs.append((s_, v["doc"], o_, agrees))
    note = d.get("note")
    if d["release_status"] == "released" and d["released_on"] is None and any(v["date"] for v in srcmap.values()):
        note = (note or "") + (("; " if note else "") + "sorti, date non retenue : les sources ne concordent pas sur le jour")
        alts = [{"source": s_, "document_id": v["doc"], "value": v["date"]} for s_, v in srcmap.items() if v["date"]]
        discreps.append(("go_release", rk, "released_on", canon(None), "open", canon(alts), note))
        P4B2["open"]["released_on"] += 1
    rule = "majority" if any(not a_ for *_, a_ in obs) and d["verif"] != "game-data" else None
    p4_record("go_release", rk, row, d["verif"], obs, note=note, rule=rule)
    gr_rows.append(row)
    P4B2["rows"][d["variant"]] += 1
    P4B2["status"][d["verif"]] += 1
    if d["released_on"]:
        P4B2["dated"][d["variant"]] += 1
    elif d["release_status"] == "released":
        P4B2["undated"][d["variant"]] += 1
    if d["release_status"] == "not-released":
        P4B2["not_released"][d["variant"]] += 1

out["go_release"] = (COLS, gr_rows)

_dd = discreps[_D4B2:]
P4B2["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in _dd)
P4["lot4b2"] = {k: dict(v) for k, v in P4B2.items()}
P4["lot4b2_discrepancies"] = [{"table": d_[0], "row": d_[1], "column": d_[2], "chosen": d_[3],
                                "rule": d_[4], "dissent": json.loads(d_[5]) if d_[5] else [], "note": d_[6]} for d_ in _dd]
P4["counts"]["go_release"] = len(gr_rows)
json.dump(P4, open(ROOT / "reports/phase4-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase4b2", json.dumps(P4["lot4b2"], ensure_ascii=False, default=list))
if os.environ.get("P4B2_DRY"):
    sys.exit(0)
