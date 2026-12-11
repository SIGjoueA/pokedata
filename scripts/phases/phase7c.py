# Phase 7, lot 7c : cartes de Légendes Arceus (Hisui) (schéma 1.11.0 inchangé ; plan §53 option A, §56).
# Sources (extractions tierces, rang 2 en pratique, jamais `game-data`) :
#   - JS-Finder (Lincoln-LM, GPL-3.0), commit épinglé cc805e43 : dumps des points de spawn des cinq zones de Hisui (Spawner_ha_area01…05.txt), position
#     monde V3f(x, y = altitude, z) et commentaire « Containing Locations: in the <lieu> » ;
#   - Serebii Pokéarth Hisui (une page Leaflet par zone) : marqueurs de spawn (couches layPokeball, layAlpha, laySwarm, layDist, layEvent).
# Règle d'indépendance (§56) : les marqueurs de Serebii sont les points de JS-Finder (mêmes valeurs) : une transcription, pas une seconde extraction.
# Tout est donc `single-source` ; l'accord de Serebii est cité (« confirmé », sans écart) ; un désaccord donne un écart `open`.
# Méthode : ajustement affine par axe Serebii = a · JS-Finder + b ; un point est confirmé si un marqueur Serebii est à moins de TOL_POINT ; une zone est
# confirmée si au moins MIN_SHARE de ses points le sont et si les centres diffèrent de moins de TOL_CENTRE.
# Publié : valeurs dérivées (centre moyen arrondi à 0,1, altitude moyenne, enveloppe convexe arrondie marquée {"derived": "convex-hull"}).
# Lieu de zone (obsidian-fieldlands…) : tous les points de la zone ; sous-lieu : les points dont le commentaire le nomme (un point peut en nommer deux).
# Un nom sans lieu de la base est ignoré et noté (aucune supposition).
import json, re, math, collections, unicodedata

P7C = {"lot": "7c", "game": "la", "maps": [], "fit": {}, "zones": {}, "skipped": [], "unpositioned": [], "counts": collections.Counter()}
TOL_POINT, MIN_SHARE, TOL_CENTRE = 0.5, 0.8, 5.0
SEREBII_INDEPENDENT_7C = False
INDEP_NOTE7C = ("règle d'indépendance (§56) : Serebii recopie l'extraction de JS-Finder (mêmes points), son accord ne fait pas une majorité : "
                "une seule extraction (single-source)")
_JSC = "cc805e43aad370fb15993ed4ec385db4d86f1d27"
_m7c = lambda f: _MAN[f"la7c:{f}"]
_rd7c = lambda f, enc="utf-8": (ROOT / _m7c(f)["path"]).read_text(enc, "replace")
_d7c = lambda f: doc(_m7c(f)["source_id"], _m7c(f)["url"], _m7c(f)["revision"], _m7c(f)["sha256"])
_AREAS7C = [(1, "obsidianfieldlands", "obsidian-fieldlands", "Obsidian Fieldlands"), (2, "crimsonmirelands", "crimson-mirelands", "Crimson Mirelands"),
            (3, "cobaltcoastlands", "cobalt-coastlands", "Cobalt Coastlands"), (4, "coronethighlands", "coronet-highlands", "Coronet Highlands"),
            (5, "alabastericelands", "alabaster-icelands", "Alabaster Icelands")]
_SPAWN = re.compile(r'V3f\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\), V3f\(0, 0, 0\), V3f\(1, 1, 1\)\).*?// Containing Locations: (.*)$', re.M)
_MK = re.compile(r"coords:\s*\[\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]\s*,\s*icon:\s*\w+(?:,\s*tableID:\s*\d+)?,\s*layer:\s*(layPokeball|layAlpha|laySwarm|layDist|layEvent)\b")
_nm7c = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", (s or "").replace("’", "'")).encode("ascii", "ignore").decode().lower())
_la = {r[0] for r in out["location_game"][1] if r[1] == "la"}
_idx7c = collections.defaultdict(set)
for r in out["translation"][1]:
    if r[0] == "location" and r[1] in _la and r[3] in ("en", "fr"): (_idx7c[_nm7c(r[6])].add(r[1]), _idx7c[_nm7c(re.sub(r"^the\s+", "", r[6], flags=re.I))].add(r[1]))
for l in _la:
    _idx7c[_nm7c(l)].add(l)
    if l.startswith("hisui-"): _idx7c[_nm7c(l[6:])].add(l)
_ar7c = collections.defaultdict(list)
for r in out["location_area"][1]: _ar7c[r[1]].append(r[0])
_place = lambda s: re.sub(r"^(in|on|at|upon|along)\s+(the\s+)?", "", s.strip())
def _hull7c(pts):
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
def _lsq7c(xs, ys):
    n = len(xs); sx = sum(xs); sy = sum(ys); sxx = sum(x * x for x in xs); sxy = sum(x * y for x, y in zip(xs, ys))
    a = (n * sxy - sx * sy) / (n * sxx - sx * sx); return a, (sy - a * sx) / n
_r1c = lambda v: round(v + 0.0, 1)
_mapids7c = set()
for ai, slug, rloc, label in _AREAS7C:
    jf, sf = f"jsfinder-Spawner_ha_area0{ai}.txt", f"serebii-{slug}.html"
    jdoc, sdoc, SB = _d7c(jf), _d7c(sf), _m7c(sf)
    pts = [(i, float(x), float(y), float(z), [_place(p) for p in loc.split(",")]) for i, (x, y, z, loc) in enumerate(_SPAWN.findall(_rd7c(jf)))]
    ser = [(float(a), float(b), float(c)) for a, b, c, l in _MK.findall(_rd7c(sf, "latin-1"))]
    grid = collections.defaultdict(list)
    for p in ser: grid[(int(p[0] // 4), int(p[2] // 4))].append(p)
    def nn(X, Z):
        best = (1e18, None)
        for gx in range(int(X // 4) - 2, int(X // 4) + 3):
            for gz in range(int(Z // 4) - 2, int(Z // 4) + 3):
                for p in grid.get((gx, gz), ()):
                    d = (p[0] - X) ** 2 + (p[2] - Z) ** 2
                    if d < best[0]: best = (d, p)
        return math.sqrt(best[0]), best[1]
    ax, bx, az, bz = 1.0, 0.0, 1.0, 0.0
    for _it in range(3):
        pr = [(t, *nn(ax * t[1] + bx, az * t[3] + bz)) for t in pts]
        use = [(t, p) for t, d, p in pr if p is not None and d < 2]
        ax, bx = _lsq7c([t[1] for t, p in use], [p[0] for t, p in use]); az, bz = _lsq7c([t[3] for t, p in use], [p[2] for t, p in use])
    pr = [(t, *nn(ax * t[1] + bx, az * t[3] + bz)) for t in pts]
    res = sorted(d / abs(ax) for t, d, p in pr if p is not None)
    match = {t[0]: (p if p is not None and d / abs(ax) < TOL_POINT else None) for t, d, p in pr}
    alt = sorted(abs(p[1] - t[2]) for t, d, p in pr if match[t[0]] is not None)
    P7C["fit"][slug] = {"x": [round(ax, 6), round(bx, 3)], "z": [round(az, 6), round(bz, 3)], "jsfinder_points": len(pts), "serebii_markers": len(ser),
                        "points_within_tol": sum(1 for r in res if r < TOL_POINT),
                        "residual_game_units": {"median": round(res[len(res) // 2], 4), "p90": round(res[int(len(res) * 0.9)], 4), "max": round(res[-1], 2)},
                        "altitude_diff": {"median": round(alt[len(alt) // 2], 4), "max": round(alt[-1], 2)} if alt else None,
                        "exact_same_xz": sum(1 for t in pts if match[t[0]] is not None and abs(match[t[0]][0] - t[1]) < 0.005 and abs(match[t[0]][2] - t[3]) < 0.005)}
    # map: Serebii's 2048 px grid (unproject([2048, 0], 2)), cvert = 0.5 · world at zoom 0 -> px = 2 · (ax · x + bx)
    mid = f"serebii-la-{rloc}"; _mapids7c.add(mid)
    ox, oz, upp = -bx / ax, -bz / az, 1 / (2 * ax)
    order = ai - 1
    note = (f"{label} (Hisui) de Légendes Arceus, repère de la carte Leaflet de Serebii (grille de 2 048 px, 1 024 unités pour 512 px). Positions en unités du jeu "
            f"(x = X, y = Z, z = Y = altitude) : centres et enveloppes dérivés des points de spawn de JS-Finder (commit {_JSC[:8]}) et de leurs lieux, comparés aux "
            f"marqueurs de Serebii (résidu médian {P7C['fit'][slug]['residual_game_units']['median']} u). Extraction tierce, pas une donnée de jeu. Aucune image copiée. "
            + INDEP_NOTE7C[0].upper() + INDEP_NOTE7C[1:] + ".")
    row = [mid, "la", "serebii", SB["url"], 2048, 2048, "game-units", SB["retrieved_at"], note, None, "region", order, round(ox, 3), round(oz, 3), round(upp, 6)]
    out["game_map"][1].append(row)
    p4_record("game_map", row_key(mid), row, "single-source",
              [("jsfinder", jdoc, {"area": f"ha_area0{ai}", "spawners": len(pts)}, True),
               ("serebii", sdoc, {"url": SB["url"], "leaflet": "CRS.Simple", "grid_px": 2048, "fit_x": P7C["fit"][slug]["x"], "fit_z": P7C["fit"][slug]["z"], "independent": False}, True)])
    P7C["maps"].append({"id": mid, "layer_kind": "region", "layer_order": order, "origin": [round(ox, 3), round(oz, 3)], "units_per_px": round(upp, 6)})
    zones = collections.defaultdict(list)
    zones[label] = list(pts)   # the area location: every spawner of the area
    for t in pts:
        for pl in t[4]:
            if _nm7c(pl) != _nm7c(label): zones[pl].append(t)
    for zn in sorted(zones):
        zp = zones[zn]
        cand = _idx7c.get(_nm7c(zn), set())
        if len(cand) != 1:
            P7C["skipped"].append({"map": mid, "zone": zn, "points": len(zp), "why": "aucun lieu de la base à ce nom" if not cand else f"plusieurs lieux : {sorted(cand)}"}); continue
        lid = next(iter(cand))
        if len(_ar7c[lid]) != 1:
            P7C["skipped"].append({"map": mid, "zone": zn, "points": len(zp), "why": f"{len(_ar7c[lid])} zones (location_area) pour {lid}"}); continue
        cx, cz, cy = (sum(p[k] for p in zp) / len(zp) for k in (1, 3, 2))
        ring = _hull7c([(_r1c(p[1]), _r1c(p[3])) for p in zp])
        shape = {"derived": "convex-hull", "ring": [list(q) for q in ring]} if ring else None
        prow = [mid, lid, _ar7c[lid][0], _r1c(cx), _r1c(cz), json.dumps(shape, separators=(",", ":")) if shape else None, _r1c(cy)]
        out["map_position"][1].append(prow)
        mt = [match[p[0]] for p in zp if match[p[0]] is not None]
        share = len(mt) / len(zp)
        dc = math.hypot(sum((m[0] - bx) / ax for m in mt) / len(mt) - cx, sum((m[2] - bz) / az for m in mt) / len(mt) - cz) if mt else None
        ok = share >= MIN_SHARE and dc is not None and dc <= TOL_CENTRE
        obs = [("jsfinder", jdoc, {"zone": zn, "points": len(zp), "centre": [_r1c(cx), _r1c(cz)], "altitude": _r1c(cy), "derived": "mean of spawner points; convex hull"}, True),
               ("serebii", sdoc, {"markers_matched": len(mt), "points": len(zp), "share": round(share, 3), "centre_diff": None if dc is None else round(dc, 3),
                                  "tolerance": {"point": TOL_POINT, "min_share": MIN_SHARE, "centre": TOL_CENTRE}, "independent": False}, ok)]
        P7C["zones"][f"{label}: {zn}"] = {"location_id": lid, "points": len(zp), "matched": len(mt), "share": round(share, 3), "centre_diff": None if dc is None else round(dc, 3),
                                          "serebii_confirms": ok, "status": "single-source"}
        if ok:
            p4_record("map_position", row_key(mid, lid, _ar7c[lid][0]), prow, "single-source", obs)
        else:
            p4_record("map_position", row_key(mid, lid, _ar7c[lid][0]), prow, "single-source", obs, rule="open",
                      note=f"Serebii ne confirme pas le lieu ({len(mt)} marqueurs sur {len(zp)} points à moins de {TOL_POINT} u, écart du centre {None if dc is None else round(dc, 2)} u) : une seule source")
        P7C["counts"]["single-source"] += 1; P7C["counts"]["positions"] += 1; P7C["counts"]["serebii_confirms" if ok else "serebii_disagrees"] += 1
_placed7c = {r[1] for r in out["map_position"][1] if r[0] in _mapids7c}
P7C["unpositioned"] = sorted(_la - _placed7c)
P7C["counts"]["locations_placed"] = len(_placed7c); P7C["counts"]["la_locations"] = len(_la); P7C["counts"]["skipped"] = len(P7C["skipped"])
P7C["counts"] = dict(P7C["counts"]); P7C["independence_rule"] = INDEP_NOTE7C
P7C["sensitivity_centre_tolerance"] = {str(t_): sum(1 for v in P7C["zones"].values() if v["share"] >= MIN_SHARE and v["centre_diff"] is not None and v["centre_diff"] <= t_) for t_ in (1.0, 2.0, 5.0, 10.0)}
_pgm7c = {r["id"] for r in read_csv("game_map")}; _pmp7c = {(r["map_id"], r["location_id"], r["area_id"]) for r in read_csv("map_position")}
for r in out["game_map"][1]:
    if r[0] in _mapids7c and r[0] not in _pgm7c: EXTRA_UPDATE_ITEMS.append(["game_map", row_key(r[0]), "*", "insert", None, r[3], None])
for r in out["map_position"][1]:
    if r[0] in _mapids7c and (r[0], r[1], r[2]) not in _pmp7c: EXTRA_UPDATE_ITEMS.append(["map_position", row_key(r[0], r[1], r[2]), "*", "insert", None, canon([r[3], r[4], r[6]]), None])
json.dump(P7C, open(ROOT / "reports/phase7c-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase7c", json.dumps({"counts": P7C["counts"]}, ensure_ascii=False), "skipped", len(P7C["skipped"]), "unpositioned", P7C["unpositioned"])
