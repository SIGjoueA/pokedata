# Phase 7, lot 7a : cartes de Légendes Z-A (schéma 1.11.0, migration 0012 ; plan §53 option A, §54).
# Sources (extractions tierces, rang 2 en pratique, jamais `game-data`) :
#   - Shiny-Stash-Live-Map (Insektaure, GPL-2.0), commit épinglé 548896d0 (version 1.0.5 de l'outil, jeu 1.0.0 à 2.0.2) : points de spawn des quatre cartes
#     (Lumiose, Labos Lysandre, Égouts, Égouts B) avec le nom de la zone et les coordonnées monde (x, y = altitude, z) ; transformations vers les images de l'outil
#     (source/main.cpp, MapTransform) ;
#   - Serebii Pokéarth Lumiose City (Leaflet) : marqueurs « Pokéball » en coordonnées de la carte de 4 096 px de Serebii.
# Méthode : ajustement affine par axe Serebii = a · Shiny-Stash + b (moindres carrés itérés sur les plus proches voisins, départ = transformation de main.cpp).
# (Depuis le lot 7c, règle d'indépendance ci-dessous : « majority » se lit « confirmée par Serebii », publiée `single-source`.)
# Un point est confirmé si un marqueur Serebii est à moins de TOL_POINT unités du jeu après ajustement ; une zone est `majority` si au moins MIN_SHARE de
# ses points sont confirmés et si le centre des marqueurs confirmés (ramenés en unités du jeu) est à moins de TOL_CENTRE du centre Shiny-Stash ;
# sinon `single-source` avec un écart `open`. Les Labos et les Égouts n'ont pas de carte Serebii : `single-source` et écart `open`.
# Publié : des valeurs dérivées seulement (centre moyen arrondi à 0,1, altitude moyenne, enveloppe convexe arrondie marquée {"derived": "convex-hull"}) ;
# aucun fichier source n'est copié. Une zone sans lieu de la base au même nom (anglais ou français, normalisé) est ignorée et notée ; le DLC est hors champ.
import json, re, math, collections, unicodedata

# Règle d'indépendance (lot 7c, §56) : deux sources ne font une majorité que si ce sont deux extractions distinctes. Les marqueurs de Serebii sont les
# points de Shiny-Stash transformés (mêmes valeurs, résidu médian 0,003 u) : une transcription de la même extraction. Leur accord confirme la recopie,
# pas l'extraction : la ligne reste `single-source` (sans écart, puisque rien ne diverge) ; un désaccord reste un écart `open`.
SEREBII_INDEPENDENT = False
INDEP_NOTE = ("règle d'indépendance (§56) : Serebii recopie l'extraction de Shiny-Stash-Live-Map (mêmes points), son accord ne fait pas une majorité : "
              "une seule extraction (single-source)")

P7A = {"lot": "7a", "game": "za", "maps": [], "fit": {}, "zones": {}, "skipped": [], "unpositioned": [], "counts": collections.Counter()}
TOL_POINT, MIN_SHARE, TOL_CENTRE = 0.5, 0.8, 5.0   # centre: 5 u = 0.5 % of the width of Lumiose (~980 u), 2.5 px on Serebii's 512 px picture
_SSC = "548896d0cc3b5fd531bd970f0708ecda13338492"
_rd = lambda k: (ROOT / _MAN[k]["path"]).read_text("utf-8", "replace")
_ssdoc = {i: doc("shinystash", _MAN[f"dis:shinystash-t{i}_point_spawners.txt"]["url"], _SSC, _MAN[f"dis:shinystash-t{i}_point_spawners.txt"]["sha256"]) for i in (1, 2, 3, 4)}
_ssmain = doc("shinystash", _MAN["dis:shinystash-main.cpp"]["url"], _SSC, _MAN["dis:shinystash-main.cpp"]["sha256"])
_SB = _MAN["dis:serebii-lumiosecity.html"]; _sbdoc = doc("serebii", _SB["url"], _SB["revision"], _SB["sha256"])
_pat = re.compile(r'"(.+?) - ([0-9A-F]+) - (\S+) @ V3f\((-?[\d.e+-]+), (-?[\d.e+-]+), (-?[\d.e+-]+)\)')
_PTS = {i: [(m[0], float(m[3]), float(m[4]), float(m[5])) for m in _pat.findall(_rd(f"dis:shinystash-t{i}_point_spawners.txt"))] for i in (1, 2, 3, 4)}
# MapTransform constants of the tool: texW, texH, rangeX, rangeZ, scaleX, scaleZ, dirX, dirZ, offsetX, offsetZ
_mc = _rd("dis:shinystash-main.cpp")
_TR = [[float(eval(v)) for v in row.split(",")] for row in re.findall(r"\{\s*([\d.,/\s+-]+?)\s*\}", _mc[_mc.index("g_transforms[]"):_mc.index("g_mapNames")])]
assert len(_TR) == 4, _TR
_sh = _SB and (ROOT / _SB["path"]).read_text("latin-1")
_i = _sh.index("pmarkers = ["); _j = _sh.index("];", _i)
_SER = [(float(a), float(b), float(c)) for a, b, c, l in re.findall(r"coords:\s*\[\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]\s*,\s*icon:\s*\w+(?:,\s*tableID:\s*\d+)?,\s*layer:\s*(layPokeball)", _sh[_i:_j])]

# --- affine fit Serebii (4096 px grid) = a * Shiny-Stash + b, per axis
_t0 = _TR[0]; _k0 = _t0[6] * _t0[2] / _t0[4]
ax, bx = _k0, _t0[0] / 2 + _k0 * _t0[8]; az, bz = _t0[7] * _t0[3] / _t0[5], _t0[1] / 2 + _t0[7] * _t0[3] / _t0[5] * _t0[9]
_grid = collections.defaultdict(list)
for p in _SER: _grid[(int(p[0] // 8), int(p[2] // 8))].append(p)
def _nn(X, Z):
    best = (1e18, None)
    for gx in range(int(X // 8) - 1, int(X // 8) + 2):
        for gz in range(int(Z // 8) - 1, int(Z // 8) + 2):
            for p in _grid.get((gx, gz), ()):
                d = (p[0] - X) ** 2 + (p[2] - Z) ** 2
                if d < best[0]: best = (d, p)
    return math.sqrt(best[0]), best[1]
def _lsq(xs, ys):
    n = len(xs); sx = sum(xs); sy = sum(ys); sxx = sum(x * x for x in xs); sxy = sum(x * y for x, y in zip(xs, ys))
    a = (n * sxy - sx * sy) / (n * sxx - sx * sx); return a, (sy - a * sx) / n
_start = (round(ax, 4), round(bx, 3), round(az, 4), round(bz, 3))
for _it in range(5):
    pr = [(t, *_nn(ax * t[1] + bx, az * t[3] + bz)) for t in _PTS[1]]
    use = [(t, p) for t, d, p in pr if p is not None and d < 8]
    ax, bx = _lsq([t[1] for t, p in use], [p[0] for t, p in use]); az, bz = _lsq([t[3] for t, p in use], [p[2] for t, p in use])
pr = [(t, *_nn(ax * t[1] + bx, az * t[3] + bz)) for t in _PTS[1]]
_res = sorted(d / abs(ax) for t, d, p in pr if p is not None)   # residuals in game units
_ay, _by = _lsq([t[2] for t, d, p in pr if d / abs(ax) < TOL_POINT], [p[1] for t, d, p in pr if d / abs(ax) < TOL_POINT])
P7A["fit"] = {"start_from_tool_transform": _start, "x": [round(ax, 5), round(bx, 3)], "z": [round(az, 5), round(bz, 3)], "altitude": [round(_ay, 5), round(_by, 3)],
              "shinystash_points": len(_PTS[1]), "serebii_pokeball_markers": len(_SER),
              "points_within_tol": sum(1 for r in _res if r < TOL_POINT),
              "residual_game_units": {"median": round(_res[len(_res) // 2], 4), "p90": round(_res[int(len(_res) * 0.9)], 4), "p99": round(_res[int(len(_res) * 0.99)], 4), "max": round(_res[-1], 2)},
              "tolerances": {"point": TOL_POINT, "min_share": MIN_SHARE, "centre": TOL_CENTRE}}
_match = {id(t): (p if p is not None and d / abs(ax) < TOL_POINT else None) for t, d, p in pr}

# --- locations of Z-A (base game only) by name
_nmz = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())
_za = {r[0] for r in out["location_game"][1] if r[1] == "za"}
_idx = collections.defaultdict(set)
for r in out["translation"][1]:
    if r[0] == "location" and r[1] in _za and r[3] in ("en", "fr"): _idx[_nmz(r[6])].add(r[1])
for l in _za: _idx[_nmz(l)].add(l)
_ar = collections.defaultdict(list)
for r in out["location_area"][1]: _ar[r[1]].append(r[0])

# --- schema 1.11.0 columns on the existing rows
gm_h, gm_rows = out["game_map"][0] + ["parent_map_id", "layer_kind", "layer_order", "origin_x", "origin_z", "units_per_px"], [list(r) + [None] * 6 for r in out["game_map"][1]]
mp_h, mp_rows = out["map_position"][0] + ["z"], [list(r) + [None] for r in out["map_position"][1]]

# --- the four maps
_MAPS = [  # tool index, id, layer, order, parent, url of the reference picture, source
    (1, "serebii-za-lumiose-city", "region", 0, None, _SB["url"], "serebii", "Lumiose City"),
    (2, "shinystash-za-lysandre-labs", "interior", 1, "serebii-za-lumiose-city", f"https://github.com/Insektaure/Shiny-Stash-Live-Map/blob/{_SSC}/romfs/LysandreLabs.png", "shinystash", "Lysandre Labs"),
    (3, "shinystash-za-sewers", "underground", 2, "serebii-za-lumiose-city", f"https://github.com/Insektaure/Shiny-Stash-Live-Map/blob/{_SSC}/romfs/Sewers.png", "shinystash", "The Sewers"),
    (4, "shinystash-za-sewers-b", "underground", 3, "serebii-za-lumiose-city", f"https://github.com/Insektaure/Shiny-Stash-Live-Map/blob/{_SSC}/romfs/SewersB.png", "shinystash", "The Sewers B")]
for ti, mid, kind, order, parent, url, src, label in _MAPS:
    if ti == 1:   # Serebii's 4096 px grid: px = ax * x + bx
        w = h = 4096; ox, oz, upp = -bx / ax, -bz / az, 1 / ax
        note = (f"Lumiose City de Légendes Z-A, repère de la carte Leaflet de Serebii (grille de 4 096 px, affichée au 1/8). Positions en unités du jeu (x = X, y = Z, z = Y = altitude) : "
                f"centres et enveloppes dérivés des points de spawn de Shiny-Stash-Live-Map (commit {_SSC[:8]}, jeu 1.0.0 à 2.0.2), confirmés par les marqueurs de Serebii après "
                f"ajustement affine (px = {ax:.4f}·x + {bx:.2f} ; résidu médian {P7A['fit']['residual_game_units']['median']} u). Extractions tierces, pas des données de jeu. Aucune image copiée. " + INDEP_NOTE[0].upper() + INDEP_NOTE[1:] + ".")
    else:
        t = _TR[ti - 1]; kx = t[6] * t[2] / t[4]; kz = t[7] * t[3] / t[5]
        w, h = int(t[0]), int(t[1]); ox = -t[8] - (t[0] / 2) / kx; oz = -t[9] - (t[1] / 2) / kz; upp = 1 / kx
        assert abs(kx - kz) < 1e-6, (mid, kx, kz)
        note = (f"{label} de Légendes Z-A, repère de l'image de Shiny-Stash-Live-Map (commit {_SSC[:8]}, {w} × {h} px, transformation MapTransform de source/main.cpp). "
                "Positions en unités du jeu (x = X, y = Z, z = Y = altitude), dérivées des points de spawn de l'outil ; Serebii n'a pas cette carte : une seule source "
                "(single-source). Extraction tierce, pas une donnée de jeu. Aucune image copiée.")
    row = [mid, "za", src, url, w, h, "game-units", _SB["retrieved_at"] if ti == 1 else _MAN["dis:shinystash-main.cpp"]["retrieved_at"], note, parent, kind, order,
           round(ox, 3), round(oz, 3), round(upp, 6)]
    gm_rows.append(row)
    obs = [("shinystash", _ssmain, {"map": label, "transform": t if ti > 1 else _TR[0], "file": f"t{ti}_point_spawners.txt"}, True)]
    if ti == 1: obs.append(("serebii", _sbdoc, {"url": _SB["url"], "leaflet": "CRS.Simple", "grid_px": 4096, "fit_x": P7A["fit"]["x"], "fit_z": P7A["fit"]["z"]}, True))
    p4_record("game_map", row_key(mid), row, "majority" if ti == 1 and SEREBII_INDEPENDENT else "single-source", obs)
    P7A["maps"].append({"id": mid, "layer_kind": kind, "layer_order": order, "parent": parent, "origin": [round(ox, 3), round(oz, 3)], "units_per_px": round(upp, 6)})

# --- zones -> positions
def _hull(pts):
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
_r1 = lambda v: round(v + 0.0, 1)
for ti, mid, kind, order, parent, url, src, label in _MAPS:
    zones = collections.defaultdict(list)
    for t in _PTS[ti]: zones[t[0]].append(t)
    for zn in sorted(zones):
        pts = zones[zn]
        cand = _idx.get(_nmz(zn), set())
        if len(cand) != 1:
            P7A["skipped"].append({"map": mid, "zone": zn, "points": len(pts), "why": "aucun lieu de la base à ce nom" if not cand else f"plusieurs lieux : {sorted(cand)}"}); continue
        lid = next(iter(cand))
        if len(_ar[lid]) != 1:
            P7A["skipped"].append({"map": mid, "zone": zn, "points": len(pts), "why": f"{len(_ar[lid])} zones (location_area) pour {lid}"}); continue
        cx, cz, cy = (sum(p[k] for p in pts) / len(pts) for k in (1, 3, 2))
        ring = _hull([(_r1(p[1]), _r1(p[3])) for p in pts])
        shape = {"derived": "convex-hull", "ring": [list(q) for q in ring]} if ring else None
        row = [mid, lid, _ar[lid][0], _r1(cx), _r1(cz), json.dumps(shape, separators=(",", ":")) if shape else None, _r1(cy)]
        mp_rows.append(row)
        obs = [("shinystash", _ssdoc[ti], {"zone": zn, "points": len(pts), "centre": [_r1(cx), _r1(cz)], "altitude": _r1(cy), "derived": "mean of spawner points; convex hull"}, True)]
        status, note_d, confirmed = "single-source", "carte sans équivalent chez Serebii : une seule source (Shiny-Stash-Live-Map)", False
        if ti == 1:
            mt = [_match[id(p)] for p in pts if _match[id(p)] is not None]
            share = len(mt) / len(pts)
            if mt:
                sx = sum((m[0] - bx) / ax for m in mt) / len(mt); sz = sum((m[2] - bz) / az for m in mt) / len(mt)
                dc = math.hypot(sx - cx, sz - cz)
            else:
                dc = None
            ok = share >= MIN_SHARE and dc is not None and dc <= TOL_CENTRE
            obs.append(("serebii", _sbdoc, {"markers_matched": len(mt), "points": len(pts), "share": round(share, 3), "centre_diff": None if dc is None else round(dc, 3),
                                            "tolerance": {"point": TOL_POINT, "min_share": MIN_SHARE, "centre": TOL_CENTRE}, "independent": SEREBII_INDEPENDENT}, ok))
            if ok: confirmed = True; status = "majority" if SEREBII_INDEPENDENT else "single-source"
            else: note_d = f"Serebii ne confirme pas la zone ({len(mt)} marqueurs sur {len(pts)} points à moins de {TOL_POINT} u, écart du centre {None if dc is None else round(dc, 2)} u) : une seule source"
            P7A["zones"][zn] = {"location_id": lid, "points": len(pts), "matched": len(mt), "share": round(share, 3), "centre_diff": None if dc is None else round(dc, 3), "status": status, "serebii_confirms": ok}
        else:
            P7A["zones"][f"{label}: {zn}"] = {"location_id": lid, "points": len(pts), "status": status}
        if confirmed:   # Serebii agrees: majority only if it were an independent extraction
            p4_record("map_position", row_key(mid, lid, _ar[lid][0]), row, status, obs)
        else:
            p4_record("map_position", row_key(mid, lid, _ar[lid][0]), row, "single-source", obs, note=note_d, rule="open")
        P7A["counts"][status] += 1; P7A["counts"]["positions"] += 1
_placed = {r[1] for r in mp_rows if r[0].startswith(("serebii-za-", "shinystash-za-"))}
P7A["unpositioned"] = sorted(_za - _placed)
P7A["counts"]["locations_placed"] = len(_placed); P7A["counts"]["za_locations"] = len(_za); P7A["counts"]["skipped"] = len(P7A["skipped"])
P7A["counts"] = dict(P7A["counts"])
P7A["independence_rule"] = INDEP_NOTE; P7A["counts"]["serebii_confirms"] = sum(1 for v in P7A["zones"].values() if v.get("serebii_confirms"))
P7A["sensitivity_centre_tolerance"] = {str(t_): sum(1 for v in P7A["zones"].values() if "share" in v and v["share"] >= MIN_SHARE and v["centre_diff"] is not None and v["centre_diff"] <= t_) for t_ in (1.0, 2.0, 5.0, 10.0)}
# per-row update_log items for new rows only (a rebuild does not log again)
_pgm = {r["id"] for r in read_csv("game_map")}; _pmp = {(r["map_id"], r["location_id"], r["area_id"]) for r in read_csv("map_position")}
for r in gm_rows:
    if r[1] == "za" and r[0] not in _pgm: EXTRA_UPDATE_ITEMS.append(["game_map", row_key(r[0]), "*", "insert", None, r[3], None])
for r in mp_rows:
    if r[0] in {m[1] for m in _MAPS} and (r[0], r[1], r[2]) not in _pmp: EXTRA_UPDATE_ITEMS.append(["map_position", row_key(r[0], r[1], r[2]), "*", "insert", None, canon([r[3], r[4], r[6]]), None])
out["game_map"] = (gm_h, gm_rows)
out["map_position"] = (mp_h, mp_rows)
json.dump(P7A, open(ROOT / "reports/phase7a-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase7a", json.dumps({k: P7A[k] for k in ("fit", "counts")}, ensure_ascii=False), "skipped", len(P7A["skipped"]), "unpositioned", P7A["unpositioned"])
