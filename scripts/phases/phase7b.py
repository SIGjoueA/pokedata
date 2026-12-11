# Phase 7, lot 7b : cartes d'Écarlate / Violet, du Masque Turquoise (Septentria) et du Disque Indigo (Terarium) (schéma 1.11.0 inchangé ; plan §53 option A, §55).
# Sources (extractions tierces, rang 2 en pratique, jamais `game-data`) :
#   - RaidCrawler (LegoFigure11, GPL-3.0), commit épinglé 6beb6601 : positions des antres de raid Téra (« zone-groupe-antre » : [x, y = altitude, z]) de Paldea,
#     Septentria et Myrtille (Terarium) et noms des zones de raid (Structures/Areas.cs, indice = zone − 1) ;
#   - sv-live-map (Lincoln-LM, GPL-3.0), commit épinglé 8f32fbe5 : antres de Paldea (« zone-antre ») ; contrôle du numéro de zone de chaque antre ;
#   - Serebii Pokéarth Paldea, Kitakami et Terarium (Leaflet) : marqueurs de la couche layRaid (antres, sans nom de zone).
# Méthode : ajustement affine par axe Serebii = a · RaidCrawler + b (moindres carrés sur les plus proches voisins, départ = décalage de MapMagic.cs).
# Un antre est confirmé si un marqueur Serebii est à moins de TOL_POINT unités après ajustement ; à Paldea, il faut aussi un antre sv-live-map à moins de
# TOL_LM (3 u : l'outil ancre l'antre à environ 1,5 u) portant le même numéro de zone. Une zone est `majority` si au moins MIN_SHARE de ses antres sont confirmés et si le centre des marqueurs
# confirmés est à moins de TOL_CENTRE du centre RaidCrawler ; sinon `single-source` et un écart `open`.
# Publié : valeurs dérivées seulement (centre moyen arrondi à 0,1, altitude moyenne, enveloppe convexe arrondie marquée {"derived": "convex-hull"}).
# Seuls les lieux ayant des antres de raid sont placés ; les autres sont notés sans position (aucune supposition).
import json, re, math, collections, unicodedata

# Règle d'indépendance (lot 7c, §56) : deux sources ne font une majorité que si ce sont deux extractions distinctes. Les marqueurs d'antres de Serebii
# sont ceux de RaidCrawler décalés d'une constante (résidus ≤ 0,001 u) : une transcription. sv-live-map est une autre extraction (écarts d'environ
# 1,5 u par antre) : seule Paldea a deux extractions. Septentria et Terarium restent `single-source` (sans écart : rien ne diverge).
INDEP7B = {"paldea": True, "kitakami": False, "terarium": False}
INDEP_NOTE7B = ("règle d'indépendance (§56) : Serebii recopie l'extraction de RaidCrawler (mêmes antres), son accord ne fait pas une majorité ; "
                "seule une seconde extraction (sv-live-map, à Paldea) le peut")

P7B = {"lot": "7b", "games": ["sv", "svmask", "svdisk"], "maps": [], "fit": {}, "zones": {}, "skipped": [], "unpositioned": {}, "counts": collections.Counter()}
TOL_POINT, MIN_SHARE, TOL_CENTRE = 0.5, 0.8, 5.0
TOL_LM = 3.0   # sv-live-map anchors each den about 1.5 u away from RaidCrawler (median 1.49 u, 297 of 300 dens within 2 u): a separate extraction, not a copy
_RCC, _LMC = "6beb6601e95fcd220807eb2bb9b0698dc20d2226", "8f32fbe5f92a62a4b9a277cd9f48d0b2498ae045"
_m7 = lambda f: _MAN[f"sv7b:{f}"]
_rd7 = lambda f: (ROOT / _m7(f)["path"]).read_text("utf-8", "replace")
_d7 = lambda f: doc(_m7(f)["source_id"], _m7(f)["url"], _m7(f)["revision"], _m7(f)["sha256"])
_areas_cs = _rd7("raidcrawler-Areas.cs"); _areas_doc = _d7("raidcrawler-Areas.cs")
def _arr(name):
    i = _areas_cs.index(f"string[] {name} ="); j = _areas_cs.index("];", i)
    return re.findall(r'"([^"]*)"', _areas_cs[i:j])
_mm = _rd7("raidcrawler-MapMagic.cs")
def _off(name):   # OffsetZ of the display transform (start of the fit)
    i = _mm.index(f"MapMagic {name} = new()"); return float(re.search(r"OffsetZ\s*=\s*([\d.]+)", _mm[i:]).group(1))
_RAIDPAT = re.compile(r"coords:\s*\[\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]\s*,\s*icon:\s*\w+(?:,\s*tableID:\s*\d+)?,\s*layer:\s*layRaid\b")
_MAPS7 = [  # key, map id, game, layer, order, RaidCrawler file, area list, MapMagic name, Serebii file, Serebii scale (world units per 512 px), label
    ("paldea", "serebii-sv-paldea", "sv", "region", 0, "raidcrawler-den_locations_base.json", "AreaList", "Base", "serebii-paldea.html", 5000, "Paldea"),
    ("kitakami", "serebii-svmask-kitakami", "svmask", "dlc", 1, "raidcrawler-den_locations_kitakami.json", "AreaListKitakami", "Kitakami", "serebii-kitakami.html", 2000, "Septentria (Kitakami)"),
    ("terarium", "serebii-svdisk-terarium", "svdisk", "dlc", 2, "raidcrawler-den_locations_blueberry.json", "AreaListBlueberry", "Blueberry", "serebii-terarium.html", 2000, "Terarium (Myrtille)")]
_nm7 = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())
_W = {str(i): w for i, w in enumerate(["zero", "one", "two", "three", "four", "five", "six"])}
def _slug(s):   # "South Province (Area 1)" -> "south-province-area-one"
    s = re.sub(r"\(area (\d)\)", lambda m: "area " + _W[m.group(1)], s.lower()).replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
_ar7 = collections.defaultdict(list)
for r in out["location_area"][1]: _ar7[r[1]].append(r[0])
_lg7 = collections.defaultdict(set)
for r in out["location_game"][1]: _lg7[r[1]].add(r[0])
_en7 = collections.defaultdict(lambda: collections.defaultdict(set))   # game -> normalized english/french name -> locations
for r in out["translation"][1]:
    if r[0] == "location" and r[3] in ("en", "fr"):
        for g in ("sv", "svmask", "svdisk"):
            if r[1] in _lg7[g]: _en7[g][_nm7(r[6])].add(r[1])
def _hull7(pts):
    pts = sorted(set(pts))
    if len(pts) < 3: return None
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    ring = lo[:-1] + up[:-1]
    return ring if len(ring) >= 3 else None
def _lsq7(xs, ys):
    n = len(xs); sx = sum(xs); sy = sum(ys); sxx = sum(x * x for x in xs); sxy = sum(x * y for x, y in zip(xs, ys))
    a = (n * sxy - sx * sy) / (n * sxx - sx * sx); return a, (sy - a * sx) / n
_r17 = lambda v: round(v + 0.0, 1)
_LM = {k: v for k, v in json.loads(_rd7("svlivemap-den_locations.json")).items()}; _lmdoc = _d7("svlivemap-den_locations.json")
_mapids7 = {m[1] for m in _MAPS7}
for key, mid, gid, kind, order, rcf, aname, mmname, sbf, scale, label in _MAPS7:
    names = _arr(aname); rcdoc = _d7(rcf); sbdoc = _d7(sbf); SB = _m7(sbf)
    dens = [(k, int(k.split("-")[0]), v) for k, v in json.loads(_rd7(rcf)).items()]
    ser = [(float(a), float(b), float(c)) for a, b, c in _RAIDPAT.findall(_rd7(sbf))]
    def nn(X, Z, pts):
        best = min(pts, key=lambda p: (p[0] - X) ** 2 + (p[2] - Z) ** 2); return math.hypot(best[0] - X, best[2] - Z), best
    ax, bx, az, bz = 1.0, 0.0, 1.0, _off(mmname); start = (ax, bx, az, bz)
    for _it in range(4):
        pr = [(d, *nn(ax * d[2][0] + bx, az * d[2][2] + bz, ser)) for d in dens]
        use = [(d, p) for d, dd, p in pr if dd < 8]
        ax, bx = _lsq7([d[2][0] for d, p in use], [p[0] for d, p in use]); az, bz = _lsq7([d[2][2] for d, p in use], [p[2] for d, p in use])
    pr = [(d, *nn(ax * d[2][0] + bx, az * d[2][2] + bz, ser)) for d in dens]
    res = sorted(dd / abs(ax) for d, dd, p in pr)
    sbm = {d[0]: (p if dd / abs(ax) < TOL_POINT else None) for d, dd, p in pr}
    alt_cmp = None
    if len({p[1] for p in ser}) > 1:   # Serebii carries the altitude only on the Terarium (elsewhere a constant placeholder)
        diffs = sorted(abs(p[1] - d[2][1]) for d, dd, p in pr if sbm[d[0]] is not None); alt_cmp = {"median": round(diffs[len(diffs) // 2], 4), "max": round(diffs[-1], 3)}
    fit = {"start_from_tool_transform": start, "x": [round(ax, 6), round(bx, 3)], "z": [round(az, 6), round(bz, 3)], "raidcrawler_dens": len(dens), "serebii_raid_markers": len(ser),
           "dens_within_tol": sum(1 for r in res if r < TOL_POINT),
           "residual_game_units": {"median": round(res[len(res) // 2], 4), "p90": round(res[int(len(res) * 0.9)], 4), "max": round(res[-1], 3)},
           "serebii_altitude": alt_cmp or "constante (127) : non comparée", "tolerances": {"point": TOL_POINT, "min_share": MIN_SHARE, "centre": TOL_CENTRE}}
    lmm = {}
    if key == "paldea":   # sv-live-map: same den, same area number?
        lpts = [(k, int(k.split("-")[0]), v) for k, v in _LM.items()]
        for d in dens:
            best = min(lpts, key=lambda q: (q[2][0] - d[2][0]) ** 2 + (q[2][2] - d[2][2]) ** 2)
            dd = math.hypot(best[2][0] - d[2][0], best[2][2] - d[2][2])
            lmm[d[0]] = (dd < TOL_LM, best[1] == d[1], best[0], dd)
        _lmd = sorted(v[3] for v in lmm.values())
        fit["svlivemap"] = {"dens": len(lpts), "tolerance": TOL_LM, "same_position": sum(1 for v in lmm.values() if v[0]), "same_position_and_area": sum(1 for v in lmm.values() if v[0] and v[1]),
                            "distance_game_units": {"median": round(_lmd[len(_lmd) // 2], 3), "p90": round(_lmd[int(len(_lmd) * 0.9)], 3), "max": round(_lmd[-1], 2)},
                            "unmatched_dens": sorted(k for k, v in lmm.items() if not (v[0] and v[1]))}
    P7B["fit"][mid] = fit
    # Serebii's 4096 px grid (unproject([4096, 0], 3)): px = (ax * x + bx) * 4096 / scale
    k = 4096 / scale; ox, oz, upp = -bx / ax, -bz / az, 1 / (ax * k)
    note = (f"Carte de {label}, repère de la carte Leaflet de Serebii (grille de 4 096 px, affichée au 1/8 ; {scale} unités pour 512 px). Positions en unités du jeu "
            f"(x = X, y = Z, z = Y = altitude) : centres et enveloppes dérivés des antres de raid Téra de RaidCrawler (commit {_RCC[:8]}), noms des zones de raid de RaidCrawler, "
            f"confirmés par les marqueurs d'antres de Serebii après ajustement affine (résidu médian {fit['residual_game_units']['median']} u)"
            + (f" et par les antres de sv-live-map (commit {_LMC[:8]}, même numéro de zone)" if key == "paldea" else "")
            + ". Extractions tierces, pas des données de jeu. Aucune image copiée. " + INDEP_NOTE7B[0].upper() + INDEP_NOTE7B[1:]
            + (" : deux extractions, majority." if INDEP7B[key] else " : une seule extraction ici, single-source."))
    row = [mid, gid, "serebii", SB["url"], 4096, 4096, "game-units", SB["retrieved_at"], note, None, kind, order, round(ox, 3), round(oz, 3), round(upp, 6)]
    out["game_map"][1].append(row)
    obs = [("raidcrawler", rcdoc, {"map": label, "dens": len(dens), "file": rcf.split("-", 1)[1]}, True),
           ("serebii", sbdoc, {"url": SB["url"], "leaflet": "CRS.Simple", "grid_px": 4096, "fit_x": fit["x"], "fit_z": fit["z"]}, True)]
    obs[1][2]["independent"] = False
    if key == "paldea": obs.append(("svlivemap", _lmdoc, {"dens": len(_LM), "independent": True, "fit": fit["svlivemap"]["distance_game_units"]}, True))
    p4_record("game_map", row_key(mid), row, "majority" if INDEP7B[key] else "single-source", obs)
    P7B["maps"].append({"id": mid, "game_id": gid, "layer_kind": kind, "layer_order": order, "origin": [round(ox, 3), round(oz, 3)], "units_per_px": round(upp, 6)})
    zones = collections.defaultdict(list)
    for d in dens:
        nm = names[d[1] - 1] if 0 < d[1] <= len(names) else ""
        zones[nm or f"#{d[1]}"].append(d)
    for zn in sorted(zones):
        pts = zones[zn]
        cand = {c for c in (_slug(zn), "paldea-" + _slug(zn)) if c in _lg7[gid]} | _en7[gid].get(_nm7(zn), set())
        if len(cand) != 1:
            P7B["skipped"].append({"map": mid, "zone": zn, "dens": len(pts), "why": "aucun lieu du jeu à ce nom" if not cand else f"plusieurs lieux : {sorted(cand)}"}); continue
        lid = next(iter(cand))
        if len(_ar7[lid]) != 1:
            P7B["skipped"].append({"map": mid, "zone": zn, "dens": len(pts), "why": f"{len(_ar7[lid])} zones (location_area) pour {lid}"}); continue
        cx, cz, cy = (sum(p[2][i] for p in pts) / len(pts) for i in (0, 2, 1))
        ring = _hull7([(_r17(p[2][0]), _r17(p[2][2])) for p in pts])
        shape = {"derived": "convex-hull", "ring": [list(q) for q in ring]} if ring else None
        prow = [mid, lid, _ar7[lid][0], _r17(cx), _r17(cz), json.dumps(shape, separators=(",", ":")) if shape else None, _r17(cy)]
        out["map_position"][1].append(prow)
        areas = sorted({p[1] for p in pts})
        obs = [("raidcrawler", rcdoc, {"zone": zn, "areas": areas, "dens": len(pts), "centre": [_r17(cx), _r17(cz)], "altitude": _r17(cy), "derived": "mean of den points; convex hull"}, True),
               ("raidcrawler", _areas_doc, {"array": aname, "areas": areas, "name": zn}, True)]
        mt = [sbm[p[0]] for p in pts if sbm[p[0]] is not None]
        share = len(mt) / len(pts)
        dc = math.hypot(sum((m[0] - bx) / ax for m in mt) / len(mt) - cx, sum((m[2] - bz) / az for m in mt) / len(mt) - cz) if mt else None
        ok_sb = share >= MIN_SHARE and dc is not None and dc <= TOL_CENTRE
        obs.append(("serebii", sbdoc, {"markers_matched": len(mt), "dens": len(pts), "share": round(share, 3), "centre_diff": None if dc is None else round(dc, 3),
                                       "tolerance": {"point": TOL_POINT, "min_share": MIN_SHARE, "centre": TOL_CENTRE}, "confirms": "positions only (no area name on Serebii)", "independent": False}, ok_sb))
        why = [] if ok_sb else [f"Serebii : {len(mt)} marqueurs sur {len(pts)} antres à moins de {TOL_POINT} u, écart du centre {None if dc is None else round(dc, 2)} u"]
        zinfo = {"map": mid, "location_id": lid, "areas": areas, "dens": len(pts), "serebii_matched": len(mt), "share": round(share, 3), "centre_diff": None if dc is None else round(dc, 3)}
        if key == "paldea":
            lm_ok = sum(1 for p in pts if lmm[p[0]][0] and lmm[p[0]][1]); lshare = lm_ok / len(pts)
            ok_lm = lshare >= MIN_SHARE
            obs.append(("svlivemap", _lmdoc, {"dens_same_position_and_area": lm_ok, "dens": len(pts), "share": round(lshare, 3), "tolerance": TOL_LM}, ok_lm))
            zinfo["svlivemap_same_area"] = lm_ok
            if not ok_lm: why.append(f"sv-live-map : {lm_ok} antres sur {len(pts)} à moins de {TOL_LM} u avec le même numéro de zone")
        status = "majority" if not why and INDEP7B[key] else "single-source"
        zinfo["confirmed"] = not why
        zinfo["status"] = status; P7B["zones"][f"{label}: {zn}"] = zinfo
        _odd = [f"{p[0]} (sv-live-map {lmm[p[0]][2]} à {round(lmm[p[0]][3], 1)} u" + ("" if lmm[p[0]][1] else ", autre zone") + ")" for p in pts if key == "paldea" and not (lmm[p[0]][0] and lmm[p[0]][1])]
        if _odd: zinfo["svlivemap_unmatched"] = _odd
        if status == "majority" and _odd:   # den-level disagreements are logged; the zone stands by majority
            p4_record("map_position", row_key(mid, lid, _ar7[lid][0]), prow, "majority", obs, rule="majority",
                      note=f"antres RaidCrawler sans équivalent sv-live-map à moins de {TOL_LM} u dans la même zone : " + ", ".join(_odd) + " ; zone retenue (Serebii et la majorité des antres concordent)")
        elif not why:   # confirmed: majority with two extractions, single-source when Serebii only copies RaidCrawler
            p4_record("map_position", row_key(mid, lid, _ar7[lid][0]), prow, status, obs)
        else:
            p4_record("map_position", row_key(mid, lid, _ar7[lid][0]), prow, "single-source", obs, note=" ; ".join(why) + " : une seule source", rule="open")
        P7B["counts"][status] += 1; P7B["counts"]["positions"] += 1
for key, mid, gid, *_ in _MAPS7:
    placed = {r[1] for r in out["map_position"][1] if r[0] == mid}
    P7B["unpositioned"][gid] = sorted(_lg7[gid] - placed)
    P7B["counts"][f"placed_{gid}"] = len(placed); P7B["counts"][f"locations_{gid}"] = len(_lg7[gid])
P7B["counts"]["skipped"] = len(P7B["skipped"]); P7B["counts"] = dict(P7B["counts"])
P7B["independence_rule"] = INDEP_NOTE7B
P7B["sensitivity_centre_tolerance"] = {str(t_): sum(1 for v in P7B["zones"].values() if v["share"] >= MIN_SHARE and v["centre_diff"] is not None and v["centre_diff"] <= t_
                                                     and v.get("svlivemap_same_area", v["dens"]) >= MIN_SHARE * v["dens"]) for t_ in (1.0, 2.0, 5.0, 10.0)}
_pgm7 = {r["id"] for r in read_csv("game_map")}; _pmp7 = {(r["map_id"], r["location_id"], r["area_id"]) for r in read_csv("map_position")}
for r in out["game_map"][1]:
    if r[0] in _mapids7 and r[0] not in _pgm7: EXTRA_UPDATE_ITEMS.append(["game_map", row_key(r[0]), "*", "insert", None, r[3], None])
for r in out["map_position"][1]:
    if r[0] in _mapids7 and (r[0], r[1], r[2]) not in _pmp7: EXTRA_UPDATE_ITEMS.append(["map_position", row_key(r[0], r[1], r[2]), "*", "insert", None, canon([r[3], r[4], r[6]]), None])
json.dump(P7B, open(ROOT / "reports/phase7b-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase7b", json.dumps({"fit": {k: {kk: v[kk] for kk in ("x", "z", "residual_game_units", "dens_within_tol")} for k, v in P7B["fit"].items()}, "counts": P7B["counts"]}, ensure_ascii=False),
      "skipped", P7B["skipped"])
