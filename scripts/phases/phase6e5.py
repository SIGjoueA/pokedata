# Phase 6, lot 6e-5 : carte de région et positions de la génération 5 : Noir/Blanc (bw), Noir 2/Blanc 2 (b2w2). Même méthode que 6e-4 (plan §44).
# Aucune donnée de jeu lisible (les désassemblages de Noir/Blanc et de Noir 2/Blanc 2 ne contiennent pas la table de la town map, qui vient de la ROM de
# l'utilisateur) ; Bulbapedia et Poképédia n'ont pas de coordonnées. Repli sur les zones de la carte Pokéarth de Serebii (une seule source) : statut
# `single-source`, coordonnées en pixels de l'image Pokéarth, aucune position inventée. Un lieu sans zone vers sa page publiée reste sans position et reçoit
# un écart `open`. Lien `interactive` : une ligne par jeu, seulement si la carte a une zone vers la page publiée du lieu.
import json, re, collections

P6H = {"lot": "6e-5", "games": {}}
_UK = "dis:serebii-unova"
if _UK not in _MAN: _MAN[_UK] = _MAN[_UK + ".html"]
_uh = (ROOT / _MAN[_UK]["path"]).read_text("latin-1")
_um = re.search(r'<img[^>]*usemap[^>]*width="(\d+)" height="(\d+)"', _uh)
_UIMG = (int(_um[1]), int(_um[2]))
_UD = _sdoc(_UK); _UURL = _MAN[_UK]["url"]
# <area> of the page: href -> list of (x0, y0, x1, y1, title, shape, points)
_UA = collections.defaultdict(list)
for _href, _shape, _coords, _title in re.findall(r'<area href="([^"]+)" shape="(\w+)" coords="([^"]+)" title="([^"]*)"', _uh):
    _c = [int(v) for v in re.findall(r"-?\d+", _coords)]
    if _shape == "poly" and len(_c) % 2: _c = _c[:-1] if len(_c) > 2 else _c   # odd trailing value (page typo): dropped
    _pts = [[_c[i], _c[i + 1]] for i in range(0, len(_c) - 1, 2)]
    _xs = [p[0] for p in _pts]; _ys = [p[1] for p in _pts]
    _UA[_href].append((min(_xs), min(_ys), max(_xs), max(_ys), _title, _shape, _pts))

_BW_NOTE = ("Repli, aucune donnée de jeu lisible pour {label} : carte de l'Unys de Serebii.net (Pokéarth), une seule source (statut single-source ; ni Bulbapedia ni Poképédia "
            "n'ont de coordonnées). x, y = pixel du coin haut gauche de la première zone <area> de l'image ({w} × {h} px) dont le lien est la page Pokéarth déjà publiée du lieu ; "
            "`shape` = rectangle de la zone, ou polygone (sommets en pixels) pour les routes diagonales. {extra}L'image de Serebii est un dessin commun aux deux paires de jeux, pas la "
            "town map du jeu. Aucune image copiée.")
GAMES5 = {
    "bw": ("serebii-bw-unova-pokearth", "Noir/Blanc", "La carte est celle de Noir 2/Blanc 2 : seuls les lieux de Noir/Blanc y sont publiés pour ce jeu, les zones nouvelles de Noir 2/Blanc 2 (Aspertia, Floccesy, Virbank, routes 19 à 23, etc.) sont ignorées. "),
    "b2w2": ("serebii-b2w2-unova-pokearth", "Noir 2/Blanc 2", "Cette carte est celle de Noir 2/Blanc 2 : elle diffère de celle de Noir/Blanc par les zones nouvelles (Aspertia City, Floccesy Town, Virbank City, routes 19 à 23, Humilau City, Seaside Cave, Reversal Mountain, Nature Preserve, etc.) ; elle contient aussi les lieux de Noir/Blanc. "),
}
gm_rows, mp_rows, ll_new = list(out["game_map"][1]), list(out["map_position"][1]), []
_next = max([int(r[0]) for r in out["location_link"][1]] + list(_prev_ll.values()) + [0]) + 1
for g, (M, label, extra) in GAMES5.items():
    note = _BW_NOTE.format(label=label, w=_UIMG[0], h=_UIMG[1], extra=extra)
    e = _MAN[_UK]
    row = [M, g, "serebii", e["url"], _UIMG[0], _UIMG[1], "pixel-top-left", e["retrieved_at"], note]
    gm_rows.append(row)
    p4_record("game_map", row_key(M), row, "single-source", [("serebii", _UD, {"url": e["url"], "coord_system": "pixel-top-left"}, True)])
    st = {"maps": 1, "locations": len(_LGAMES[g]), "positions": 0, "links": 0, "unpositioned": []}
    for lid in sorted(_LGAMES[g]):
        pg = _SEP.get(lid); R_ = _UA.get(pg, []) if pg else []
        areas = _AREAS[lid]
        if not R_ or len(areas) != 1:
            st["unpositioned"].append(lid)
            discreps.append(("location_link", row_key("location", lid, f"serebii-interactive-{g}"), "url", canon(None), "open",
                             canon([{"source": "serebii", "document_id": _UD, "value": {"page": pg, "map_page": _UURL}}]),
                             "la carte Pokéarth n'a pas de zone vers la page publiée du lieu ; pas de position de repli non plus"))
            continue
        a = R_[0]
        shp = [[a[0], a[1]], [a[2], a[1]], [a[2], a[3]], [a[0], a[3]]] if a[5] != "poly" else a[6]
        prow = [M, lid, areas[0], float(a[0]), float(a[1]), canon(shp)]
        mp_rows.append(prow); st["positions"] += 1
        p4_record("map_position", row_key(M, lid, areas[0]), prow, "single-source",
                  [("serebii", _UD, {"href": pg, "title": a[4], "areas": [{"shape": r[5], "points": r[6]} for r in R_], "chosen": a[5]}, True)])
        k_ = (lid, "serebii", "interactive", "en", _UURL, g)
        lr = [_prev_ll.get(k_), lid, "serebii", "interactive", "en", _UURL, g, "Serebii.net Pokéarth", e["retrieved_at"]]
        if lr[0] is None: lr[0] = _next; _next += 1
        ll_new.append(lr); st["links"] += 1
        p4_record("location_link", row_key(lr[0]), lr, "single-source", [("serebii", _UD, {"url": _UURL, "status": 200, "area_href": pg}, True)])
    P6H["games"][g] = st
out["game_map"] = (out["game_map"][0], gm_rows)
out["map_position"] = (out["map_position"][0], mp_rows)
out["location_link"] = (out["location_link"][0], out["location_link"][1] + ll_new)
json.dump(P6H, open(ROOT / "reports/phase6e5-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6e5", json.dumps({g: {k: v for k, v in s.items() if k != "unpositioned"} for g, s in P6H["games"].items()}, ensure_ascii=False))
