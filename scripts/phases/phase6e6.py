# Phase 6, lot 6e-6 : cartes de région et positions de la génération 6 : X/Y (xy, Kalos) et Omega Rubis/Alpha Saphir (oras, Hoenn). Même méthode que 6e-5 (plan §45).
# Aucune donnée de jeu lisible (pas de table de town map dans un désassemblage publié) ; Bulbapedia et Poképédia n'ont pas de coordonnées. Repli sur les zones des
# cartes Pokéarth de Serebii (une seule source) : statut `single-source`, coordonnées en pixels de l'image Pokéarth, aucune position inventée.
# Lien `interactive` : une ligne par jeu, seulement si la page de la carte répond 200 sans redirection et a une zone vers la page publiée du lieu.
# Kalos : la page de Lumiose City redirige (301) : pas de lien publié, donc ni position ni lien interactive, écart `open`.
# ORAS : Serebii n'a pas de carte propre à ORAS (/hoenn/6th/ et /hoenn/oras/ : 404) ; la page /hoenn/ est l'image de la génération 3 (Battle Frontier, Southern Island).
# Les positions des données de jeu d'Émeraude ne sont PAS copiées : elles ne servent qu'à contrôler (ajustement affine, comme pour dp et Platine, plan §44).
import json, re, collections

P6I = {"lot": "6e-6", "games": {}}
for _k in ("dis:serebii-kalos", "dis:serebii-hoenn"):
    if _k not in _MAN: _MAN[_k] = _MAN[_k + ".html"]
_KIMG = (320, 210)   # kalos.png: PNG header read once on 2026-12-09 (the <img> tag has no width/height)


def _parse6(key):
    h = (ROOT / _MAN[key]["path"]).read_text("latin-1")
    A = collections.defaultdict(list)
    for href, shape, coords, title in re.findall(r'<area href="([^"]+)" shape="(\w+)" coords="([^"]+)" title="([^"]*)"', h):
        c = [int(v) for v in re.findall(r"-?\d+", coords)]
        if shape == "poly" and len(c) % 2: c = c[:-1]
        pts = [[c[i], c[i + 1]] for i in range(0, len(c) - 1, 2)]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        A[href].append((min(xs), min(ys), max(xs), max(ys), title, shape, pts))
    m = re.search(r'<img[^>]*usemap[^>]*width="(\d+)" height="(\d+)"', h)
    return A, ((int(m[1]), int(m[2])) if m else None)


_K6 = {"dis:serebii-kalos": _parse6("dis:serebii-kalos"), "dis:serebii-hoenn": _parse6("dis:serebii-hoenn")}
_K6["dis:serebii-kalos"] = (_K6["dis:serebii-kalos"][0], _KIMG)
_D6 = {k: _sdoc(k) for k in _K6}

# Emerald game data (6e-2) projected on the Serebii Hoenn page: control only, never copied
_E = {r[1]: r for r in out["map_position"][1] if r[0] == "pokeemerald-e-hoenn-region-map"}
_pairs = []
for _l, _r in _E.items():
    _R = _K6["dis:serebii-hoenn"][0].get(_SEP.get(_l, ""), [])
    if not _R: continue
    _sh = json.loads(_r[5]) if _r[5] else None
    _cx = _r[3] + (0 if not _sh else (_sh[1][0] - _sh[0][0]) / 2); _cy = _r[4] + (0 if not _sh else (_sh[2][1] - _sh[0][1]) / 2)
    _a = _R[0]; _pairs.append((_cx, _cy, (_a[0] + _a[2]) / 2, (_a[1] + _a[3]) / 2))
_use = _pairs; _fx = _fy = None
for _ in range(2):
    _fx, _fy = _fit(_use, 0, 2), _fit(_use, 1, 3)
    if not _fx or not _fy: break
    _sc = max(8.0, abs(_fx[0]), abs(_fy[0]))
    _u2 = [p for p in _pairs if abs(_fx[0] * p[0] + _fx[1] - p[2]) <= 1.5 * _sc and abs(_fy[0] * p[1] + _fy[1] - p[3]) <= 1.5 * _sc]
    if len(_u2) < 3 or len(_u2) == len(_use): break
    _use = _u2

GAMES6 = {
    "xy": dict(M="serebii-xy-kalos-pokearth", key="dis:serebii-kalos", label="X/Y", note_extra=(
        "Les pages Pokéarth de lieux de Kalos peuvent rediriger (la page de Lumiose City répond 301) : un lieu sans page publiée sans redirection n'est ni positionné ni lié. ")),
    "oras": dict(M="serebii-oras-hoenn-pokearth", key="dis:serebii-hoenn", label="Omega Rubis/Alpha Saphir", note_extra=(
        "Serebii n'a pas de carte propre à ORAS (/hoenn/6th/ et /hoenn/oras/ : 404) : la page /hoenn/ est l'image de la génération 3 (Battle Frontier, Southern Island), la même que "
        "celle du contrôle de Rubis/Saphir/Émeraude ; elle ne montre que les villes, routes et quelques sites, donc les lieux propres à ORAS (Battle Resort, Mirage Spots, Sea Mauville, "
        "Crescent Isle…) n'ont pas de zone. Les positions des données de jeu d'Émeraude ne sont pas reprises comme positions d'ORAS ; elles ne servent qu'au contrôle. ")),
}
_NOTE = ("Repli, aucune donnée de jeu lisible pour {label} : carte Pokéarth de Serebii.net ({url}), une seule source (statut single-source ; ni Bulbapedia ni Poképédia n'ont de "
         "coordonnées). x, y = pixel du coin haut gauche de la première zone <area> de l'image ({w} × {h} px) dont le lien est la page Pokéarth déjà publiée du lieu ; `shape` = rectangle "
         "de la zone, ou polygone (sommets en pixels) pour les routes diagonales. {extra}L'image de Serebii est un dessin de Serebii, pas la town map du jeu. Aucune image copiée.")
gm_rows, mp_rows, ll_new = list(out["game_map"][1]), list(out["map_position"][1]), []
_next = max([int(r[0]) for r in out["location_link"][1]] + list(_prev_ll.values()) + [0]) + 1
for g, c in GAMES6.items():
    M, key = c["M"], c["key"]; e = _MAN[key]; A, (W, H) = _K6[key]; D = _D6[key]; URL = e["url"]
    row = [M, g, "serebii", URL, W, H, "pixel-top-left", e["retrieved_at"], _NOTE.format(label=c["label"], url=URL, w=W, h=H, extra=c["note_extra"])]
    gm_rows.append(row)
    p4_record("game_map", row_key(M), row, "single-source", [("serebii", D, {"url": URL, "coord_system": "pixel-top-left"}, True)])
    st = {"maps": 1, "locations": len(_LGAMES[g]), "positions": 0, "links": 0, "unpositioned": [], "check_e": collections.Counter()}
    for lid in sorted(_LGAMES[g]):
        pg = _SEP.get(lid); R_ = A.get(pg, []) if pg else []; areas = _AREAS[lid]
        if not R_ or len(areas) != 1:
            st["unpositioned"].append(lid)
            why = ("la carte Pokéarth n'a pas de zone vers la page publiée du lieu" if pg else
                   "aucune page Pokéarth publiée pour ce lieu (la page redirige : HTTP 301)" if lid == "lumiose-city" else "aucune page Pokéarth publiée pour ce lieu")
            discreps.append(("location_link", row_key("location", lid, f"serebii-interactive-{g}"), "url", canon(None), "open",
                             canon([{"source": "serebii", "document_id": D, "value": {"page": pg, "map_page": URL}}]), why + " ; pas de position de repli non plus"))
            continue
        a = R_[0]
        shp = [[a[0], a[1]], [a[2], a[1]], [a[2], a[3]], [a[0], a[3]]] if a[5] != "poly" else a[6]
        prow = [M, lid, areas[0], float(a[0]), float(a[1]), canon(shp)]
        mp_rows.append(prow); st["positions"] += 1
        obs = [("serebii", D, {"href": pg, "title": a[4], "areas": [{"shape": r[5], "points": r[6]} for r in R_], "chosen": a[5]}, True)]
        dis_e = False
        if g == "oras" and lid in _E and _fx and _fy:   # control against the Emerald game data (same Hoenn geography); not a source for the row
            r_ = _E[lid]; sh = json.loads(r_[5]) if r_[5] else None
            cx = r_[3] + (0 if not sh else (sh[1][0] - sh[0][0]) / 2); cy = r_[4] + (0 if not sh else (sh[2][1] - sh[0][1]) / 2)
            sc = max(8.0, abs(_fx[0]), abs(_fy[0])); px, py = _fx[0] * cx + _fx[1], _fy[0] * cy + _fy[1]
            ok = any(q[0] - sc <= px <= q[2] + sc and q[1] - sc <= py <= q[3] + sc for q in R_)
            st["check_e"]["agree" if ok else "disagree"] += 1
            if not ok:
                dis_e = True
                obs.append(("pokeemerald", _ent("dis:e_rm.json")[1], {"entry": "Émeraude, carte de région (génération 3)", "x": r_[3], "y": r_[4], "projected": [round(px, 1), round(py, 1)], "inside": False}, False))
        p4_record("map_position", row_key(M, lid, areas[0]), prow, "single-source", obs, rule="open" if dis_e else None,
                  note="Émeraude (génération 3, même géographie de Hoenn) place le lieu hors du rectangle Serebii ; la carte d'ORAS n'est pas lisible, la position de repli Serebii est gardée" if dis_e else None)
        k_ = (lid, "serebii", "interactive", "en", URL, g)
        lr = [_prev_ll.get(k_), lid, "serebii", "interactive", "en", URL, g, "Serebii.net Pokéarth", e["retrieved_at"]]
        if lr[0] is None: lr[0] = _next; _next += 1
        ll_new.append(lr); st["links"] += 1
        p4_record("location_link", row_key(lr[0]), lr, "single-source", [("serebii", D, {"url": URL, "status": 200, "area_href": pg}, True)])
    st["check_e"] = dict(st["check_e"]); P6I["games"][g] = st
P6I["fit_e_to_serebii_hoenn"] = {"points": len(_pairs), "inliers": len(_use), "x": [round(v, 3) for v in _fx] if _fx else None, "y": [round(v, 3) for v in _fy] if _fy else None}
out["game_map"] = (out["game_map"][0], gm_rows)
out["map_position"] = (out["map_position"][0], mp_rows)
out["location_link"] = (out["location_link"][0], out["location_link"][1] + ll_new)
json.dump(P6I, open(ROOT / "reports/phase6e6-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6e6", json.dumps({g: {k: v for k, v in s.items() if k != "unpositioned"} for g, s in P6I["games"].items()}, ensure_ascii=False))
