# Phase 7, lot 7e : les 43 sous-lieux de Légendes Arceus écartés au lot 7c (schéma 1.11.0 inchangé ; plan §58).
# Ils sont ajoutés comme lieux du jeu `la`, selon la convention des lieux « créés depuis la liste du jeu » (phase 3) :
#   - identifiant : celui de PokeAPI (lieu de Hisui sans rencontre, donc non créé par la phase 3 ; trouvé par son nom anglais), avec son id PokeAPI ; à défaut, la règle
#     des lieux créés (nom du jeu en minuscules, préfixé `hisui-` s'il est déjà un identifiant) ;
#   - lieu [id, hisui, id PokeAPI], zone [id, id, NULL], location_game (id, la) ; vérifiés `game-data` (texte de jeu de PKHeX, rang 1) ;
#   - noms : le texte du jeu dans les langues de `la`, avec le jeu (`la`) et sans jeu, comme les lieux existants, confrontés aux noms de PokeAPI (es-419 : pas dans game_language, donc non publié) ;
#   - liens : Bulbapedia, Serebii (Pokéarth Hisui) et Poképédia, page à HTTP 200 sans redirection, titre = nom du lieu, deux sources au moins qui concordent
#     (même nom, ou lien interlangue de Poképédia) ; une page de Poképédia qui redirige vers la page de la zone n'est pas retenue (écart `open`).
# Zone mère : la carte de la zone de Hisui où JS-Finder nomme le lieu (« Containing Locations ») ; le schéma n'a pas de colonne « zone mère » : elle est citée
# sur le lieu (document JS-Finder) et la position (lot 7c, qui s'exécute ensuite) est dans l'enveloppe des points de cette zone.
# Les positions ne sont pas écrites ici : la phase 7c les calcule pour tout lieu `la` qui porte le nom d'un point (centre, altitude, enveloppe, `single-source`).
import json, re, html, collections

P7E = {"lot": "7e", "game": "la", "added": [], "names": collections.Counter(), "links": {}, "not_published": [], "unplaced_check": {}, "counts": collections.Counter()}
_ZONES7E = {"Aspiration Hill": "obsidian-fieldlands", "Deertrack Heights": "obsidian-fieldlands", "Deertrack Path": "obsidian-fieldlands", "Heartwood": "obsidian-fieldlands",
            "Oreburrow Tunnel": "obsidian-fieldlands", "Sandgem Flats": "obsidian-fieldlands", "Windswept Run": "obsidian-fieldlands", "Worn Bridge": "obsidian-fieldlands",
            "Cloudpool Ridge": "crimson-mirelands", "Cottonsedge Prairie": "crimson-mirelands", "Diamond Heath": "crimson-mirelands", "Droning Meadow": "crimson-mirelands",
            "Golden Lowlands": "crimson-mirelands", "Holm of Trials": "crimson-mirelands", "Lake Valor": "crimson-mirelands", "Solaceon Ruins": "crimson-mirelands",
            "Ursa’s Ring": "crimson-mirelands", "Aipom Hill": "cobalt-coastlands", "Bathers’ Lagoon": "cobalt-coastlands", "Castaway Shore": "cobalt-coastlands",
            "Crossing Slope": "cobalt-coastlands", "Ginkgo Landing": "cobalt-coastlands", "Hideaway Bay": "cobalt-coastlands", "Seagrass Haven": "cobalt-coastlands",
            "Tombolo Walk": "cobalt-coastlands", "Tranquility Cove": "cobalt-coastlands", "Veilstone Cape": "cobalt-coastlands", "Windbreak Stand": "cobalt-coastlands",
            "Bolderoll Ravine": "coronet-highlands", "Celestica Trail": "coronet-highlands", "Clamberclaw Cliffs": "coronet-highlands", "Cloudcap Pass": "coronet-highlands",
            "Heavenward Lookout": "coronet-highlands", "Primeval Grotto": "coronet-highlands", "Sacred Plaza": "coronet-highlands", "Sonorous Path": "coronet-highlands",
            "Stonetooth Rows": "coronet-highlands", "Wayward Wood": "coronet-highlands", "Avalanche Slopes": "alabaster-icelands", "Crevasse Passage": "alabaster-icelands",
            "Glacier Terrace": "alabaster-icelands", "Icepeak Cavern": "alabaster-icelands", "Lake Acuity": "alabaster-icelands"}
assert len(_ZONES7E) == 43
_AREA_FILE7E = {"obsidian-fieldlands": 1, "crimson-mirelands": 2, "cobalt-coastlands": 3, "coronet-highlands": 4, "alabaster-icelands": 5}
_n7e = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", (s or "").replace("’", "'")).encode("ascii", "ignore").decode().lower())
_nt7e = lambda s: re.sub(r"^the", "", _n7e(s))   # « The Heartwood » (jeu) = « Heartwood » (Serebii)
_SP7E = re.compile(r'V3f\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\), V3f\(0, 0, 0\), V3f\(1, 1, 1\)\).*?// Containing Locations: (.*)$', re.M)
_pl7e = lambda s: re.sub(r"^(in|on|at|upon|along)\s+(the\s+)?", "", s.strip())

_LA_TXT = PKX_LOCN["la"]
_by_en = {_n7e(strip_name(t)): m for m, t in _LA_TXT["en"].items()}
_by_en.update({_nt7e(strip_name(t)): m for m, t in _LA_TXT["en"].items() if _nt7e(strip_name(t)) not in _by_en})
_existing_ids = {r[0] for r in out["location"][1]}
_la_before = {r[0] for r in out["location_game"][1] if r[1] == "la"}
_known7e = {}
_jf7e = {}
for area, ai in _AREA_FILE7E.items():
    f = f"jsfinder-Spawner_ha_area0{ai}.txt"
    m_ = _MAN[f"la7c:{f}"]
    _jf7e[area] = (doc(m_["source_id"], m_["url"], m_["revision"], m_["sha256"]),
                   [[_pl7e(p) for p in loc.split(",")] for x, y, z, loc in _SP7E.findall((ROOT / m_["path"]).read_text("utf-8", "replace"))])

_ids7e = {}
for zone in sorted(_ZONES7E):
    mid = _by_en.get(_n7e(zone)) or _by_en.get(_nt7e(zone))
    assert mid is not None, zone
    area = _ZONES7E[zone]
    pts = sum(1 for pl in _jf7e[area][1] if any(_n7e(p) == _n7e(zone) for p in pl))
    assert pts > 0, (zone, area)
    gname = strip_name(_LA_TXT["en"][mid])
    # the place is PokeAPI's too (Hisui location without encounter, so not created by phase 3): its identifier and id, as for the other `la` places
    cands = sorted(i for i in pk_by_name.get(p3_norm(gname), set()) if pk_reg(i) == "hisui")
    if len(cands) == 1:
        lid = cands[0]; pk_id = int(pk_loc_by_ident[lid]["id"]); how = "pokeapi-name"
    else:   # convention of phase 3 for a place created from the game's own list
        s = slugify(gname)
        if s in pk_loc_by_ident or s in MLOC_NEW or s in _existing_ids: s = f"hisui-{s}"
        while s in pk_loc_by_ident or s in MLOC_NEW or s in _existing_ids or s in _ids7e.values(): s += "-x"
        lid = s; pk_id = None; how = "created"
    assert lid not in _existing_ids and lid not in _ids7e.values(), lid
    _ids7e[zone] = lid
    rk = row_key(lid)
    out["location"][1].append([lid, "hisui", pk_id]); out["location_area"][1].append([lid, lid, None]); out["location_game"][1].append([lid, "la"])
    val = canon({"id": lid, "region": "hisui"}); obs_parts = [f"pkhex:la:{mid}"] + ([f"pokeapi:{lid}"] if pk_id else []); obs_h = sha256_text("|".join(sorted(obs_parts)))
    citations.append(("location", rk, "*", d_pkxloc, canon({"met": [["la", int(mid), _LA_TXT["en"][mid], how]]}), 1))
    if pk_id: citations.append(("location", rk, "*", d_pkloc, canon({"identifier": lid, "region": "hisui"}), 1))
    citations.append(("location", rk, "*", _jf7e[area][0], canon({"parent_area": area, "containing_locations_note": f"in the {zone}", "spawner_points": pts}), 1))
    verifs.append(("location", rk, "*", "game-data", sha256_text(val), obs_h))
    verifs.append(("location_area", rk, "*", "game-data", sha256_text(canon({"id": lid, "location": lid})), obs_h))
    citations.append(("location_area", rk, "*", d_pkloc if pk_id else d_pkxloc, canon({"location": lid}), 1))
    rkg = row_key(lid, "la")
    verifs.append(("location_game", rkg, "*", "game-data", sha256_text(canon([lid, "la"])), sha256_text(f"pkhex:la:{mid}")))
    citations.append(("location_game", rkg, "*", d_pkxloc, canon({"location": lid, "game": "la"}), 1))
    langs, missing = [], []
    for lang in sorted(GL["la"]):
        t = strip_name(_LA_TXT.get(lang, {}).get(mid))
        if not t: missing.append(lang); continue
        for g_ in ("la", None):
            rkt = row_key("location", lid, "name", lang, g_, None)
            extra = [("pokeapi", d_pkln, pk_locnames[lid][lang])] if lang in pk_locnames.get(lid, {}) else []
            v_, st = resolve("translation", rkt, "text", [("pkhex", d_pkxloc, t)] + extra, lambda x: canon(p3_norm(x)))
            if v_ and st in PUBLISHED:
                out["translation"][1].append(["location", lid, "name", lang, g_, None, v_, 1]); P7E["names"][st] += 1
        langs.append(lang)
    P7E["added"].append({"id": lid, "zone": zone, "name_en": gname, "parent_area": area, "met_id": int(mid), "jsfinder_points": pts, "languages": langs,
                         "missing_languages": missing, "id_from": how, "pokeapi_id": pk_id, "names": {l_: strip_name(_LA_TXT[l_][mid]) for l_ in langs}})
P7E["counts"]["locations_added"] = len(P7E["added"]); P7E["counts"]["names"] = dict(P7E["names"])
P7E["names"] = dict(P7E["names"])

# --- links
_L7E = json.loads((CACHE / "maps" / "la7e" / "links.json").read_text("utf-8")); _SITES7E = ("bulbapedia", "serebii", "pokepedia")
_LANG7E = {"bulbapedia": "en", "serebii": "en", "pokepedia": "fr"}
_ll_hdr = out["location_link"][0]
_prev_ll7 = {(r["location_id"], r["source_id"], r["kind"], r["language_id"]): int(r["id"]) for r in read_csv("location_link") if not r["game_id"]}
_all_ids7 = [int(r["id"]) for r in read_csv("location_link")] + [int(r[0]) for r in out["location_link"][1]]
_next7 = max(_all_ids7) + 1
_ldoc = lambda e: doc(e["site"], e["url"], (e["checked_at"] or "")[:10], sha256_text(f"{e['url']}|{e['status']}|{e['title']}|{e['checked_at']}"))
_new_ll = []
for a in sorted(P7E["added"], key=lambda a: a["id"]):
    zone, lid = a["zone"], a["id"]; mid = str(a["met_id"]); fr = strip_name(_LA_TXT["fr"][mid]); gname = a["name_en"]
    E = {s: _L7E[f"{zone}|{s}"] for s in _SITES7E}
    ttl = {s: html.unescape((E[s]["title"] or "")).split(" - ")[0].split(" — ")[0].strip() for s in _SITES7E}
    ok = {s: E[s]["status"] == 200 and not E[s].get("location") for s in _SITES7E}
    why = {}
    if ok["bulbapedia"] and _nt7e(ttl["bulbapedia"]) != _nt7e(gname): ok["bulbapedia"] = False; why["bulbapedia"] = f"titre « {ttl['bulbapedia']} »"
    if ok["serebii"] and _nt7e(ttl["serebii"]) != _nt7e(gname): ok["serebii"] = False; why["serebii"] = f"titre « {ttl['serebii']} »"
    if ok["pokepedia"] and _n7e(ttl["pokepedia"]) != _n7e(fr):
        ok["pokepedia"] = False; why["pokepedia"] = f"redirection vers la page de la zone « {ttl['pokepedia']} » (le lieu n'a pas de page propre)"
    for s in _SITES7E:
        if not ok[s] and s not in why: why[s] = f"HTTP {E[s]['status']}" if E[s]["status"] != 200 else "page non valide"
    agree = set()
    if ok["bulbapedia"] and ok["serebii"]: agree.add(frozenset(("bulbapedia", "serebii")))
    ll_en = E["pokepedia"].get("langlink_en")
    if ok["pokepedia"] and ll_en:
        if ok["bulbapedia"] and _nt7e(ll_en) == _nt7e(ttl["bulbapedia"]): agree.add(frozenset(("bulbapedia", "pokepedia")))
        if ok["serebii"] and _nt7e(ll_en) == _nt7e(ttl["serebii"]): agree.add(frozenset(("pokepedia", "serebii")))
    conf = {s: sorted(next(iter(p - {s})) for p in agree if s in p) for s in _SITES7E}
    pub = [s for s in _SITES7E if ok[s] and conf[s]]
    for s in _SITES7E:
        if s in pub:
            _new_ll.append([None, lid, s, "page", _LANG7E[s], E[s]["url"], None, ttl[s] if s != "pokepedia" else ttl[s], E[s]["checked_at"]]); continue
        if ok[s]: why[s] = "page valide mais non confirmée par une autre source"
        alts = [{"source": s, "document_id": _ldoc(E[s]), "value": {"url": E[s]["url"], "status": E[s]["status"], "title": E[s]["title"]}}]
        discreps.append(("location_link", row_key("location", lid, s), "url", canon(None), "open", canon(alts), why[s]))
        P7E["not_published"].append({"id": lid, "site": s, "why": why[s]})
    P7E["links"][lid] = {"published": pub, "status": "unanimous" if len(pub) == 3 else "majority" if len(pub) == 2 else "none"}
    if len(pub) < 2:
        P7E["links"][lid]["status"] = "none"
    P7E["counts"]["links_" + P7E["links"][lid]["status"]] += 1
_new_ll.sort(key=lambda r: (r[1], _SITES7E.index(r[2])))
for r in _new_ll:
    k_ = (r[1], r[2], r[3], r[4])
    if k_ in _prev_ll7: r[0] = _prev_ll7[k_]
    else: r[0] = _next7; _next7 += 1
_by7 = {(r[1], r[2]): r for r in _new_ll}
for lid, info in P7E["links"].items():
    pub = info["published"]
    if len(pub) < 2: continue
    zone = next(a["zone"] for a in P7E["added"] if a["id"] == lid)
    for s in pub:
        r = _by7[(lid, s)]; e = _L7E[f"{zone}|{s}"]
        obs = [(s, _ldoc(e), {"url": r[5], "title": r[7], "status": 200}, True)]
        for o in pub:
            if o != s: obs.append((o, _ldoc(_L7E[f"{zone}|{o}"]), {"confirms": r[7], "via": "langlink" if "pokepedia" in (s, o) else "same name and region"}, True))
        p4_record("location_link", row_key(r[0]), r, info["status"], obs)
out["location_link"] = (_ll_hdr, out["location_link"][1] + _new_ll)
P7E["counts"]["links_rows"] = len(_new_ll)

# --- the 14 unplaced places of lot 7c: linked or duplicated?
_UNPLACED7E = ["acuity-cavern", "diamond-settlement", "grandtree-arena", "hisui-snowpoint-temple", "hisui-turnback-cave", "hisui-wayward-cave", "icepeak-arena",
               "jubilife-village", "lava-dome-sanctum", "seaside-hollow", "sludge-mound", "temple-of-sinnoh", "valor-cavern", "verity-cavern"]
_en_of = {r[1]: r[6] for r in out["translation"][1] if r[0] == "location" and r[3] == "en" and r[4] is None}
_reg_of = {r[0]: r[1] for r in out["location"][1]}
_tok = lambda s: {w for w in re.findall(r"[a-z]+", unicodedata.normalize("NFKD", s.replace("’", "'")).encode("ascii", "ignore").decode().lower()) if w not in ("the", "of", "hisui", "lake", "cavern", "cave", "ruins", "arena", "temple", "settlement", "village", "mound", "hollow", "dome", "sanctum")}
for u in _UNPLACED7E:
    nm = _en_of.get(u)
    rel = sorted(a["id"] for a in P7E["added"] if nm and _tok(nm) & _tok(a["name_en"]))
    P7E["unplaced_check"][u] = {"name_en": nm, "region": _reg_of.get(u), "same_name_as_new_place": [a["id"] for a in P7E["added"] if nm and _n7e(a["name_en"]) == _n7e(nm)],
                                "related_new_places": rel, "decision": "distinct place in the game text (own met-location id): kept apart, not linked, not merged"}
# the 7c unpositioned list is recomputed by phase 7c itself; here only the added rows and the update log
_pl7e_csv = {r["id"] for r in read_csv("location")}; _pll = {int(r["id"]) for r in read_csv("location_link")}
for a in P7E["added"]:
    if a["id"] not in _pl7e_csv: EXTRA_UPDATE_ITEMS.append(["location", row_key(a["id"]), "*", "insert", None, canon({"region": "hisui", "game": "la", "parent_area": a["parent_area"]}), None])
for r in _new_ll:
    if r[0] not in _pll: EXTRA_UPDATE_ITEMS.append(["location_link", row_key(r[0]), "*", "insert", None, r[5], None])
P7E["counts"] = dict(P7E["counts"])
json.dump(P7E, open(ROOT / "reports/phase7e-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase7e", json.dumps(P7E["counts"], ensure_ascii=False))
