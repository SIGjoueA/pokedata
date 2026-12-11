# Phase 7, lot 7d : cartes d'Épée / Bouclier (Zone Sauvage, Île Solitaire de l'Armure, Couronneige) (schéma 1.11.0 inchangé ; plan §53 option A, §57).
# Sources (extractions tierces, rang 2 en pratique, jamais `game-data`) :
#   - RaidFinder (Admiral-Fish, GPL-3.0), commit épinglé : table denInfo de Core/Loader/DenLoader.cpp (identifiant de lieu, mapX, mapY) des 190 antres de la
#     Zone Sauvage et de l'Île de l'Armure, sur les images de l'outil (pixels) ;
#   - pkTeraRaid (Insektaure, GPL-2.0), commit épinglé : include/swsh/den_locations.h : les mêmes 190 antres (valeurs identiques) et les 86 antres de la Couronneige,
#     noms des lieux, tailles des images.
# Règle d'indépendance (§56) : pkTeraRaid reprend les valeurs de RaidFinder (190 sur 190 identiques) : une copie, pas une seconde extraction ; la Couronneige n'a
# qu'une source. Serebii n'a aucune coordonnée pour Galar. Tout est donc `single-source`, sans écart (rien ne diverge).
# Un lieu dont un antre sort de l'image de l'outil (16 antres de la Couronneige : Mer Glaciale, Col des Trois Pointes) est ignoré et noté.
# Repère : pixels des images des outils (`pixel-top-left`), pas des unités du jeu ; pas d'altitude (z nul). Aucune image copiée : l'URL de la carte est le fichier
# de pkTeraRaid au commit épinglé. Publié : centre moyen arrondi à 0,1 et enveloppe convexe marquée {"derived": "convex-hull"} par lieu.
import json, re, collections, unicodedata

P7D = {"lot": "7d", "maps": [], "zones": {}, "skipped": [], "unpositioned": {}, "counts": collections.Counter()}
_m7d = lambda f: _MAN[f"sw7d:{f}"]
_rd7d = lambda f: (ROOT / _m7d(f)["path"]).read_text("utf-8", "replace")
_d7d = lambda f: doc(_m7d(f)["source_id"], _m7d(f)["url"], _m7d(f)["revision"], _m7d(f)["sha256"])
_PKC = _m7d("pkteraraid-den_locations.h")["revision"]; _RFC = _m7d("raidfinder-DenLoader.cpp")["revision"]
_pk = _rd7d("pkteraraid-den_locations.h"); _rf = _rd7d("raidfinder-DenLoader.cpp")
_names = re.findall(r'"([^"]+)",\s*// \d+', _pk[_pk.index("LOCATION_NAMES"):])
_dens = [(int(a), int(b), int(c), t) for a, b, c, t in re.findall(r"\{\s*(\d+),\s*(\d+),\s*(\d+)\},\s*// Den\s+\d+ \((\w+)\)", _pk)]
_rfrows = [(int(r[3]), int(r[4]), int(r[2])) for r in re.findall(r"\{\s*(0x[0-9a-fA-F]+)\s*,\s*(0x[0-9a-fA-F]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\}", _rf)]
assert len(_names) == 44 and len(_dens) == 276 and len(_rfrows) == 276, (len(_names), len(_dens), len(_rfrows))
_same = [i for i in range(276) if _rfrows[i] == _dens[i][:3]]
assert all(_dens[i][3] in ("WA", "IoA") for i in _same) and len(_same) == 190
_W = {"WA": (458, 1064), "IoA": (1183, 1183), "CT": (1920, 2060)}
_MAPS7D = [  # key, id, game, kind, order, image, label
    ("WA", "pkteraraid-sw-wild-area", "sw", "region", 0, "wild_area.png", "Zone Sauvage (Wild Area)"),
    ("IoA", "pkteraraid-swisle-isle-of-armor", "swisle", "dlc", 1, "isle_of_armor.png", "Île Solitaire de l'Armure (Isle of Armor)"),
    ("CT", "pkteraraid-swcrown-crown-tundra", "swcrown", "dlc", 2, "crown_tundra.png", "Couronneige (Crown Tundra)")]
_nm = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", (s or "").replace("’", "'")).encode("ascii", "ignore").decode().lower())
_lg = collections.defaultdict(set)
for r in out["location_game"][1]: _lg[r[1]].add(r[0])
_idx = collections.defaultdict(lambda: collections.defaultdict(set))
for r in out["translation"][1]:
    if r[0] == "location" and r[3] in ("en", "fr"):
        for g in ("sw", "swisle", "swcrown"):
            if r[1] in _lg[g]: _idx[g][_nm(r[6])].add(r[1])
for g in ("sw", "swisle", "swcrown"):
    for l in _lg[g]: _idx[g][_nm(l)].add(l)
_ar = collections.defaultdict(list)
for r in out["location_area"][1]: _ar[r[1]].append(r[0])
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
_pkdoc, _rfdoc = _d7d("pkteraraid-den_locations.h"), _d7d("raidfinder-DenLoader.cpp")
_ids7d = set()
for key, mid, gid, kind, order, img, label in _MAPS7D:
    _ids7d.add(mid); w, h = _W[key]
    dens = [(i, d) for i, d in enumerate(_dens) if d[3] == key]
    indep = "RaidFinder et pkTeraRaid donnent les mêmes valeurs (copie)" if key != "CT" else "une seule source (pkTeraRaid)"
    note = (f"{label} de Épée / Bouclier, repère de l'image de pkTeraRaid ({w} × {h} px, origine en haut à gauche, coordonnées en pixels de l'image, sans altitude). "
            f"Positions dérivées des antres de raid Max (centre et enveloppe convexe par lieu) de pkTeraRaid (commit {_PKC[:8]})"
            + (f" et de RaidFinder (commit {_RFC[:8]})" if key != "CT" else "") + ". Extractions tierces, pas des données de jeu. Aucune image copiée. "
            f"Règle d'indépendance (§56) : {indep} : single-source ; Serebii n'a pas de coordonnées pour Galar.")
    url = f"https://github.com/Insektaure/pkTeraRaid/blob/{_PKC}/romfs/maps/{img}"
    row = [mid, gid, "pkteraraid", url, w, h, "pixel-top-left", _m7d("pkteraraid-den_locations.h")["retrieved_at"], note, None, kind, order, None, None, None]
    out["game_map"][1].append(row)
    obs = [("pkteraraid", _pkdoc, {"map": img, "dens": len(dens), "image_px": [w, h]}, True)]
    if key != "CT": obs.append(("raidfinder", _rfdoc, {"dens": len(dens), "identical_values": True, "independent": False}, True))
    p4_record("game_map", row_key(mid), row, "single-source", obs)
    P7D["maps"].append({"id": mid, "game_id": gid, "dens": len(dens), "image_px": [w, h]})
    zones = collections.defaultdict(list)
    for i, d in dens: zones[_names[d[2]]].append((i, d))
    for zn in sorted(zones):
        zp = zones[zn]; cand = _idx[gid].get(_nm(zn), set())
        _out = [d for i, d in zp if not (0 <= d[0] <= w and 0 <= d[1] <= h)]
        if _out:   # source defect: dens outside the tool's own image -> no position, nothing guessed
            P7D["skipped"].append({"map": mid, "zone": zn, "dens": len(zp), "why": f"{len(_out)} antres hors de l'image ({w} × {h}) : x jusqu'à {max(d[0] for d in _out)}"}); continue
        if len(cand) != 1:
            P7D["skipped"].append({"map": mid, "zone": zn, "dens": len(zp), "why": "aucun lieu du jeu à ce nom" if not cand else f"plusieurs lieux : {sorted(cand)}"}); continue
        lid = next(iter(cand))
        if len(_ar[lid]) != 1:
            P7D["skipped"].append({"map": mid, "zone": zn, "dens": len(zp), "why": f"{len(_ar[lid])} zones pour {lid}"}); continue
        cx = sum(d[0] for i, d in zp) / len(zp); cy = sum(d[1] for i, d in zp) / len(zp)
        ring = _hull([(d[0], d[1]) for i, d in zp])
        shape = {"derived": "convex-hull", "ring": [list(q) for q in ring]} if ring else None
        prow = [mid, lid, _ar[lid][0], _r1(cx), _r1(cy), json.dumps(shape, separators=(",", ":")) if shape else None, None]
        out["map_position"][1].append(prow)
        o = [("pkteraraid", _pkdoc, {"location": zn, "dens": len(zp), "centre": [_r1(cx), _r1(cy)], "derived": "mean of den points; convex hull"}, True)]
        if key != "CT": o.append(("raidfinder", _rfdoc, {"location": zn, "dens": len(zp), "identical_values": True, "independent": False}, True))
        p4_record("map_position", row_key(mid, lid, _ar[lid][0]), prow, "single-source", o)
        P7D["zones"][f"{label}: {zn}"] = {"location_id": lid, "dens": len(zp)}
        P7D["counts"]["positions"] += 1; P7D["counts"]["single-source"] += 1
    placed = {r[1] for r in out["map_position"][1] if r[0] == mid}
    P7D["unpositioned"][gid] = sorted(_lg[gid] - {r[1] for r in out["map_position"][1] if r[0] in _ids7d and r[0].startswith(f"pkteraraid-{gid}-")})
P7D["counts"] = dict(P7D["counts"]); P7D["counts"]["skipped"] = len(P7D["skipped"]); P7D["counts"]["identical_rows_rf_pk"] = len(_same)
_pgm = {r["id"] for r in read_csv("game_map")}; _pmp = {(r["map_id"], r["location_id"], r["area_id"]) for r in read_csv("map_position")}
for r in out["game_map"][1]:
    if r[0] in _ids7d and r[0] not in _pgm: EXTRA_UPDATE_ITEMS.append(["game_map", row_key(r[0]), "*", "insert", None, r[3], None])
for r in out["map_position"][1]:
    if r[0] in _ids7d and (r[0], r[1], r[2]) not in _pmp: EXTRA_UPDATE_ITEMS.append(["map_position", row_key(r[0], r[1], r[2]), "*", "insert", None, canon([r[3], r[4]]), None])
json.dump(P7D, open(ROOT / "reports/phase7d-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase7d", json.dumps(P7D["counts"]), "skipped", P7D["skipped"], "unpositioned", {k: len(v) for k, v in P7D["unpositioned"].items()})
