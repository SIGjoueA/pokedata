# Phase 6, lot 6e-4 : cartes de région et positions de la génération 4 : Diamant/Perle (dp), Platine (pt), HeartGold/SoulSilver (hgss).
# Même méthode que 6e et 6e-2 (plans §41 à §43), avec une règle de repli pour les jeux sans donnée de jeu exploitable :
#  - pt : la donnée du jeu fait foi (désassemblage pret/pokeplatinum, commit épinglé, res/town_map/town_map_data.json : un bloc par case de la
#    carte (x, z) avec sa zone et son repère) ; statut `game-data` ; contrôle contre la carte Pokéarth de Serebii (affine par axe, point dans
#    le rectangle de la zone) ; chaque désaccord est un écart `game-data`.
#  - dp et hgss : pret/pokediamond n'a pas de module town map et pret/pokeheartgold n'a, pour la carte du Pokématos, que des limites de défilement
#    (les positions sont dans des données graphiques binaires) : aucune donnée de jeu lisible. Repli sur les rectangles de la carte Pokéarth de
#    Serebii (une seule source) : statut `single-source`, coordonnées en pixels de l'image Pokéarth, aucune position inventée (un lieu sans zone
#    vers sa page publiée reste sans position et reçoit un écart `open`).
# Lien `interactive` : une ligne par jeu et par URL (schéma 1.8.0), seulement si la carte a une zone vers la page publiée du lieu.
import json, re, collections

P6G = {"lot": "6e-4", "games": {}}
_IMG = {}
for _key in ("dis:serebii-sinnoh", "dis:serebii-johto", "dis:serebii-kanto4"):
    _m = re.search(r'<img[^>]*usemap[^>]*width="(\d+)" height="(\d+)"', (ROOT / _MAN[_key]["path"]).read_text("latin-1"))
    _IMG[_key] = (int(_m[1]), int(_m[2]))
    if _key not in d_ser: d_ser[_key] = _sdoc(_key); A_ser[_key] = _areas(_MAN[_key]["path"])[0]; SURL[_key] = _MAN[_key]["url"]


# ------------------------------------------------------------------ Platine : town map du jeu
_PT_ALIAS = {"eterna-city": "eternia-city", "lake-verity": "verity-lakefront", "snowpoint-temple": "snowpoint-temple-and-gym", "mining-museum": "oreburgh-museum"}


def platinum():
    e, d = _ent("dis:pt_town_map_data.json")
    J = json.loads((ROOT / e["path"]).read_text("utf-8"))
    ent = collections.OrderedDict()
    for b in J["blocks"]:
        for kind, k in (("area", b["area"]), ("landmark", b["landmark"])):
            if not k: continue
            s = re.sub(r"_(north|south)$", "", k).replace("_", "-")
            E_ = ent.setdefault(s, {"cells": set(), "names": set()})
            E_["cells"].add((b["x"], b["z"])); E_["names"].add(f"{kind} {k}")
    M = "pokeplatinum-pt-sinnoh-town-map"
    nx = max(b["x"] for b in J["blocks"]) + 1; nz = max(b["z"] for b in J["blocks"]) + 1
    maps = {M: dict(src="pokeplatinum", e=e, d=d, w=nx * 7, h=nz * 7, cs="game-units", ser="dis:serebii-sinnoh", note=(
        "Carte de Sinnoh de Platine (town map, données du jeu, désassemblage pret/pokeplatinum, commit épinglé, res/town_map/town_map_data.json). "
        f"x, y = case (x, z) du bloc de la grille de {nx} × {nz} cases, origine en haut à gauche, telle que stockée par le jeu ; une case = 7 px d'écran "
        "(pixel écran = 7 x + 25, 7 z − 34, constantes TOWN_MAP_GRID_* du jeu). Une zone ou un repère qui couvre un rectangle plein de cases donne `shape` "
        "= rectangle en coins de cases ; sinon x, y = première case (ligne puis colonne) et les autres cases sont citées dans la citation. Les zones nord/sud "
        "d'une même route (205, 210, 212) sont réunies. Aucune image copiée."))}
    cm = {_norm(l): l for l in _LGAMES["pt"]}
    P = []
    for loc in sorted(_LGAMES["pt"]):
        n = _norm(loc); s = _PT_ALIAS.get(loc) or n.replace("mt-", "mount-")
        if s not in ent: continue
        c = ent[s]["cells"]; x0, z0 = min(q[0] for q in c), min(q[1] for q in c); x1, z1 = max(q[0] for q in c), max(q[1] for q in c)
        names = "; ".join(sorted(ent[s]["names"]))
        if len(c) == (x1 - x0 + 1) * (z1 - z0 + 1):
            shp = None if len(c) == 1 else [[x0, z0], [x1 + 1, z0], [x1 + 1, z1 + 1], [x0, z1 + 1]]
            P.append((loc, M, x0, z0, shp, names))
        else:
            f = min(c, key=lambda q: (q[1], q[0]))
            P.append((loc, M, f[0], f[1], None, names + " (cases non contiguës : première case ; cases " + json.dumps(sorted(c)) + ")"))
    return maps, P


# ------------------------------------------------------------------ repli : rectangles de la carte Pokéarth de Serebii (une seule source)
def serebii_only(g, label, pages):
    """pages: list of (map id, serebii key, display name)."""
    maps, P = {}, []
    for M, sk, nm in pages:
        e = _MAN[sk]; w, h = _IMG[sk]
        maps[M] = dict(src="serebii", e=e, d=d_ser[sk], w=w, h=h, cs="pixel-top-left", ser=sk, note=(
            f"Repli, aucune donnée de jeu lisible pour {label} : {nm}, carte Pokéarth de Serebii.net (une seule source, statut single-source). "
            f"x, y = pixel du coin haut gauche de la première zone <area> de l'image ({w} × {h} px) dont le lien est la page Pokéarth déjà publiée du lieu ; "
            "`shape` = rectangle de cette zone en pixels. L'image de Serebii est le dessin commun à plusieurs générations, pas la carte du Pokématos ou de la town map "
            "du jeu. Aucune image copiée."))
    for lid in sorted(_LGAMES[g]):
        pg = _SEP.get(lid)
        for M, sk, nm in pages:
            R_ = A_ser[sk].get(pg, []) if pg else []
            if R_:
                a = R_[0]
                P.append((lid, M, a[0], a[1], [[a[0], a[1]], [a[2], a[1]], [a[2], a[3]], [a[0], a[3]]], f"{a[4]} ({len(R_)} zone(s))"))
                break
    return maps, P


GAMES4 = {}
GAMES4["pt"] = (platinum(), "game-data")
GAMES4["dp"] = (serebii_only("dp", "Diamant/Perle", [("serebii-dp-sinnoh-pokearth", "dis:serebii-sinnoh", "carte de Sinnoh")]), "single-source")
GAMES4["hgss"] = (serebii_only("hgss", "HeartGold/SoulSilver", [("serebii-hgss-johto-pokearth", "dis:serebii-johto", "carte de Johto"),
                                                                   ("serebii-hgss-kanto-pokearth", "dis:serebii-kanto4", "carte de Kanto")]), "single-source")

gm_rows, mp_rows, ll_new = list(out["game_map"][1]), list(out["map_position"][1]), []
_next = max([int(r[0]) for r in out["location_link"][1]] + list(_prev_ll.values()) + [0]) + 1
_pt_agree = {}
for g, ((maps, P), STATUS) in GAMES4.items():
    _conflict = set()
    if g == "dp":   # the Serebii rectangle must not contradict the Platinum game data (same Sinnoh map): such a position is not published
        _conflict = {p[0] for p in P if _pt_agree.get(p[0]) is False}; P = [p for p in P if p[0] not in _conflict]
    st = {"maps": len(maps), "positions": len(P), "locations": len(_LGAMES[g]), "unpositioned": sorted(l for l in _LGAMES[g] if l not in {p[0] for p in P}),
          "status": STATUS, "pt_conflict": sorted(_conflict), "serebii": collections.Counter(), "links": 0, "per_map": {}, "fit": {}, "disagree": []}
    for M, c in maps.items():
        row = [M, g, c["src"], c["e"]["url"], c["w"], c["h"], c["cs"], c["e"]["retrieved_at"], c["note"]]
        gm_rows.append(row)
        p4_record("game_map", row_key(M), row, STATUS, [(c["src"], c["d"], {"url": c["e"]["url"], "coord_system": c["cs"]}, True)])
    fits = {}
    for M, c in maps.items():
        fits[M] = (None, None)
        if STATUS != "game-data": continue
        A = A_ser[c["ser"]]; pts = []
        for (lid, pm, x, y, shp, ent) in P:
            if pm != M: continue
            R_ = A.get(_SEP.get(lid, ""), [])
            if R_:
                cx = x + (0 if not shp else (shp[1][0] - shp[0][0]) / 2); cy = y + (0 if not shp else (shp[2][1] - shp[0][1]) / 2)
                a = R_[0]; pts.append((cx, cy, (a[0] + a[2]) / 2, (a[1] + a[3]) / 2))
        use = pts; fx = fy = None
        for _ in range(2):
            fx, fy = _fit(use, 0, 2), _fit(use, 1, 3)
            if not fx or not fy: break
            sc = max(8.0, abs(fx[0]), abs(fy[0]))
            use2 = [p for p in pts if abs(fx[0] * p[0] + fx[1] - p[2]) <= 1.5 * sc and abs(fy[0] * p[1] + fy[1] - p[3]) <= 1.5 * sc]
            if len(use2) < 3 or len(use2) == len(use): break
            use = use2
        fits[M] = (fx, fy)
        st["fit"][M] = {"points": len(pts), "inliers": len(use), "x": [round(v, 3) for v in fx] if fx else None, "y": [round(v, 3) for v in fy] if fy else None}
    for (lid, M, x, y, shp, ent) in P:
        c = maps[M]; areas = _AREAS[lid]
        if len(areas) != 1: st.setdefault("skipped_area", []).append(lid); continue
        row = [M, lid, areas[0], float(x), float(y), canon(shp) if shp else None]
        mp_rows.append(row)
        sk = c["ser"]; R_ = A_ser[sk].get(_SEP.get(lid, ""), []); fx, fy = fits[M]
        if STATUS == "game-data":
            obs = [(c["src"], c["d"], {"entry": ent, "x": x, "y": y, **({"shape": shp} if shp else {})}, True)]
            if R_ and fx and fy:
                sc = max(8.0, abs(fx[0]), abs(fy[0]))
                cx = x + (0 if not shp else (shp[1][0] - shp[0][0]) / 2); cy = y + (0 if not shp else (shp[2][1] - shp[0][1]) / 2)
                px, py = fx[0] * cx + fx[1], fy[0] * cy + fy[1]
                inside = any(a[0] - sc <= px <= a[2] + sc and a[1] - sc <= py <= a[3] + sc for a in R_)
                obs.append(("serebii", d_ser[sk], {"area": [list(a[:4]) for a in R_], "title": R_[0][4], "projected": [round(px, 1), round(py, 1)], "inside": inside}, inside))
                st["serebii"]["agree" if inside else "disagree"] += 1
                _pt_agree[lid] = inside
                if not inside: st["disagree"].append(lid)
            elif R_: st["serebii"]["unchecked"] += 1
            else: st["serebii"]["no_area"] += 1
            p4_record("map_position", row_key(M, lid, areas[0]), row, STATUS, obs,
                      note=None if all(o[3] for o in obs) else "point du jeu hors du rectangle Serebii (dessin différent) : la donnée du jeu fait foi")
        else:
            obs = [("serebii", d_ser[sk], {"href": _SEP[lid], "title": R_[0][4], "areas": [list(a[:4]) for a in R_], "chosen": list(R_[0][:4])}, True)]
            st["serebii"]["only"] += 1
            p4_record("map_position", row_key(M, lid, areas[0]), row, STATUS, obs)
        st["per_map"][M] = st["per_map"].get(M, 0) + 1
        if R_:
            url = SURL[sk]
            k_ = (lid, "serebii", "interactive", "en", url, g)
            lr = [_prev_ll.get(k_), lid, "serebii", "interactive", "en", url, g, "Serebii.net Pokéarth", _MAN[sk]["retrieved_at"]]
            if lr[0] is None: lr[0] = _next; _next += 1
            ll_new.append(lr); st["links"] += 1
            lobs = [("serebii", d_ser[sk], {"url": url, "status": 200, "area_href": _SEP[lid]}, True)]
            if STATUS == "game-data": lobs.append((c["src"], c["d"], {"entry": ent}, True))
            p4_record("location_link", row_key(lr[0]), lr, "majority" if STATUS == "game-data" else "single-source", lobs)
        else:
            discreps.append(("location_link", row_key("location", lid, f"serebii-interactive-{g}"), "url", canon(None), "open",
                             canon([{"source": "serebii", "document_id": d_ser[sk], "value": {"page": _SEP.get(lid), "map_page": SURL[sk]}}]),
                             "la carte Pokéarth n'a pas de zone vers la page publiée du lieu"))
    # locations the Pokéarth map has no area for (the page published for the location is not on the map): open discrepancy, as in 6e-2
    for lid in (st["unpositioned"] if STATUS != "game-data" else []):
        _sk = [c_["ser"] for c_ in maps.values()]
        discreps.append(("location_link", row_key("location", lid, f"serebii-interactive-{g}"), "url", canon(None), "open",
                         canon([{"source": "serebii", "document_id": d_ser[_sk[0]], "value": {"page": _SEP.get(lid), "map_page": [SURL[k] for k in _sk]}}]),
                         ("le rectangle Pokéarth contredit la carte de Platine (même carte de Sinnoh) : ni position de repli ni lien interactive" if lid in _conflict
                          else "la carte Pokéarth n'a pas de zone vers la page publiée du lieu ; pas de position de repli non plus")))
    st["serebii"] = dict(st["serebii"]); P6G["games"][g] = st
P6G["games"]["dp"]["pt_agree"] = {"compared": sum(1 for p in GAMES4["dp"][0][1] if p[0] in _pt_agree), "agree": sum(1 for p in GAMES4["dp"][0][1] if _pt_agree.get(p[0]))}
out["game_map"] = (out["game_map"][0], gm_rows)
out["map_position"] = (out["map_position"][0], mp_rows)
out["location_link"] = (out["location_link"][0], out["location_link"][1] + ll_new)
json.dump(P6G, open(ROOT / "reports/phase6e4-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6e4", json.dumps({g: {k: v for k, v in s.items() if k in ("maps", "positions", "locations", "serebii", "links", "per_map", "status")} for g, s in P6G["games"].items()}, ensure_ascii=False))
