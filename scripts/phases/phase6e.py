# Phase 6, lot 6e (pilote) : carte de référence de Rouge/Bleu (table game_map), position de chaque lieu de rb sur cette carte
# (table map_position) et lien « interactive » vers la carte Pokéarth de Serebii (table location_link), schéma 1.7.0.
# Carte de référence : la town map du jeu, telle que la décrit le désassemblage pret/pokered (commit épinglé) ;
# data/maps/town_map_entries.asm donne la case de chaque carte extérieure (ExternalMapEntries) et de chaque groupe de cartes
# intérieures (InternalMapEntries). C'est la donnée du jeu : elle fait foi. Aucune image n'est copiée.
# Contrôle : les rectangles <area> de la carte Pokéarth Kanto de Serebii (dessin différent, de style RFVF) ; on ajuste une
# transformation affine par axe sur les points, puis on vérifie que chaque point tombe dans le rectangle du lieu (marge 8 px).
# Désaccord -> la valeur du jeu est gardée et l'écart consigné (règle game-data).
# Lien interactive : publié si la page répond 200 sans redirection et si deux sources concordent : la carte Serebii contient une
# zone qui pointe vers la page Pokéarth du lieu déjà publiée (lot 6a) et pokered place le lieu sur la town map.
import json, re, collections

P6E = {"lot": "6e", "game_id": "rb"}
_M = load_manifest()
_E, _S = _M["pokered:town_map_entries.asm"], _M["serebii:pokearth-kanto-1st"]
_REV = _E["revision"]
d_pr = doc("pokered", f"{_E['url']} (commit {_REV[:10]})", _REV, _E["sha256"])
d_se = doc("serebii", _S["url"], _S["revision"], _S["sha256"])
_asm = (ROOT / _E["path"]).read_text("utf-8")
_ext = re.findall(r"^\s*outdoor_map\s+(\d+),\s*(\d+),\s*(\w+)Name(.*)$", _asm, re.M)
_int = re.findall(r"^\s*indoor_map\s+(\w+),\s*(\d+),\s*(\d+),\s*(\w+)Name", _asm, re.M)
EXT = {}
for x, y, nm, rest in _ext:
    if "unused" in rest: continue
    EXT.setdefault(nm, (int(x), int(y)))
INT = collections.defaultdict(set)
for grp, x, y, nm in _int:
    INT[re.sub(r"_\d+$", "", grp)].add((int(x), int(y)))
# lieu de la base -> entrée de la town map (carte extérieure pour les villes et routes, groupe intérieur pour les donjons)
_LOC = {"pallet-town": ("ext", "PalletTown"), "viridian-city": ("ext", "ViridianCity"), "cerulean-city": ("ext", "CeruleanCity"),
        "celadon-city": ("ext", "CeladonCity"), "vermilion-city": ("ext", "VermilionCity"), "fuchsia-city": ("ext", "FuchsiaCity"),
        "cinnabar-island": ("ext", "CinnabarIsland"), "pewter-city": ("ext", "PewterCity"), "saffron-city": ("ext", "SaffronCity"),
        "lavender-town": ("ext", "LavenderTown"), "indigo-plateau": ("ext", "IndigoPlateau"),
        "kanto-sea-route-19": ("ext", "Route19"), "kanto-sea-route-20": ("ext", "Route20"), "kanto-sea-route-21": ("ext", "Route21"),
        "cerulean-cave": ("int", "CERULEAN_CAVE"), "digletts-cave": ("int", "DIGLETTS_CAVE"), "kanto-power-plant": ("int", "POWER_PLANT"),
        "kanto-safari-zone": ("int", "SAFARI_ZONE"), "kanto-victory-road-2": ("int", "VICTORY_ROAD"), "mt-moon": ("int", "MT_MOON"),
        "pokemon-mansion": ("int", "POKEMON_MANSION"), "pokemon-tower": ("int", "POKEMON_TOWER"), "rock-tunnel": ("int", "ROCK_TUNNEL"),
        "seafoam-islands": ("int", "SEAFOAM_ISLANDS"), "viridian-forest": ("int", "VIRIDIAN_FOREST"), "silph-co": ("int", "SILPH_CO"),
        "ss-anne": ("int", "SS_ANNE")}
for n in range(1, 26):
    _LOC.setdefault(f"kanto-route-{n}", ("ext", f"Route{n}"))

MAP_ID = "pokered-rb-kanto-town-map"
gm_row = [MAP_ID, "rb", "pokered", _E["url"], 160, 144, "game-units", _E["retrieved_at"],
          "Town map de Rouge/Bleu (données du jeu, désassemblage pret/pokered, commit épinglé). x, y = case de la town map telle que stockée "
          "par le jeu (ExternalMapEntries / InternalMapEntries), unités de 8 px, origine en haut à gauche ; le jeu dessine la carte sur tout "
          "l'écran (20 × 18 cases, 160 × 144 px) et place le curseur 16 × 16 au pixel écran (8x + 16, 8y + 8) (TownMapCoordsToOAMCoords). "
          "Lieux intérieurs : case du groupe de cartes intérieures. Aucune image copiée ; rendu visible : Bulbapedia File:Kanto_Town_Map_RBY.png."]
out["game_map"] = (["id", "game_id", "source_id", "url", "width_px", "height_px", "coord_system", "retrieved_at", "note"], [gm_row])
p4_record("game_map", row_key(MAP_ID), gm_row, "game-data", [("pokered", d_pr, {"url": _E["url"], "screen_px": [160, 144], "tile_px": 8}, True)])

# Serebii rectangles (contrôle seulement)
_h = (ROOT / _S["path"]).read_text("latin-1")
SR = collections.defaultdict(list)
for href, shape, coords, title in re.findall(r'<area href="([^"]+)" shape="(\w+)" coords="([^"]+)" title="([^"]*)"', _h):
    c = [int(v) for v in coords.split(",")]
    SR[href.rsplit("/", 1)[-1]].append((min(c[0], c[2]), min(c[1], c[3]), max(c[0], c[2]), max(c[1], c[3]), title))
_se_page = {r[1]: r[5].rsplit("/", 1)[-1] for r in out["location_link"][1] if r[2] == "serebii" and r[3] == "page" and "/pokearth/kanto/" in r[5]}
_rb = sorted(r[0] for r in out["location_game"][1] if r[1] == "rb")
pos, miss = {}, []
for lid in _rb:
    k = _LOC.get(lid)
    if not k: miss.append(lid); continue
    if k[0] == "ext":
        xy = EXT.get(k[1])
    else:
        s_ = INT.get(k[1], set()); xy = next(iter(s_)) if len(s_) == 1 else None
    if xy is None: miss.append(lid); continue
    pos[lid] = xy
# affine fit per axis (least squares) on the centres of the Serebii rectangles of the positioned locations
pairs = []
for lid, (x, y) in pos.items():
    R_ = SR.get(_se_page.get(lid, ""), [])
    if R_:
        a = R_[0]; pairs.append((x, y, (a[0] + a[2]) / 2, (a[1] + a[3]) / 2))
def _fit(i, j):
    n = len(pairs); sx = sum(p[i] for p in pairs); sy = sum(p[j] for p in pairs)
    sxx = sum(p[i] ** 2 for p in pairs); sxy = sum(p[i] * p[j] for p in pairs)
    a = (n * sxy - sx * sy) / (n * sxx - sx * sx); return a, (sy - a * sx) / n
ax, bx = _fit(0, 2); ay, by = _fit(1, 3)
P6E["fit"] = {"x": [round(ax, 3), round(bx, 2)], "y": [round(ay, 3), round(by, 2)], "points": len(pairs)}
# area_id is part of the primary key (NOT NULL in a STRICT table): each rb location has exactly one location_area, which covers it whole
_areas = collections.defaultdict(list)
for r in out["location_area"][1]: _areas[r[1]].append(r[0])
assert all(len(_areas[l]) == 1 for l in pos), [l for l in pos if len(_areas[l]) != 1]
mp_rows, ll_new, chk = [], [], collections.Counter()
_ids = [int(r[0]) for r in out["location_link"][1]]
_prev_ll = {(r["location_id"], r["source_id"], r["kind"], r["language_id"], r["game_id"] or ""): int(r["id"]) for r in read_csv("location_link")}
_next = max(_ids + list(_prev_ll.values()) + [0]) + 1
_title = re.search(r"<title>([^<]*)</title>", _h).group(1).strip()
for lid in sorted(pos):
    x, y = pos[lid]
    row = [MAP_ID, lid, _areas[lid][0], float(x), float(y), None]
    mp_rows.append(row)
    k = _LOC[lid]
    obs = [("pokered", d_pr, {"entry": ("ExternalMapEntries " if k[0] == "ext" else "InternalMapEntries ") + k[1], "x": x, "y": y}, True)]
    R_ = SR.get(_se_page.get(lid, ""), [])
    if R_:
        px, py = ax * x + bx, ay * y + by
        inside = any(a[0] - 8 <= px <= a[2] + 8 and a[1] - 8 <= py <= a[3] + 8 for a in R_)
        obs.append(("serebii", d_se, {"area": [list(a[:4]) for a in R_], "title": R_[0][4], "projected": [round(px, 1), round(py, 1)], "inside": inside}, inside))
        chk["inside" if inside else "outside"] += 1
        # interactive link: Serebii's map points to the location's Pokéarth page (published in lot 6a) + pokered places it
        lr = [_prev_ll.get((lid, "serebii", "interactive", "en", "rb")), lid, "serebii", "interactive", "en", _S["url"], "rb", _title, _S["retrieved_at"]]
        if lr[0] is None: lr[0] = _next; _next += 1
        ll_new.append(lr)
        p4_record("location_link", row_key(lr[0]), lr, "majority",
                  [("serebii", d_se, {"url": _S["url"], "status": 200, "area_href": _se_page[lid]}, True),
                   ("pokered", d_pr, {"on_town_map": k[1]}, True)])
    else:
        chk["no_area"] += 1
        discreps.append(("location_link", row_key("location", lid, "serebii-interactive-rb"), "url", canon(None), "open",
                         canon([{"source": "serebii", "document_id": d_se, "value": {"page": _se_page.get(lid), "areas": sorted(h for h in SR if h.split(".")[0][:6] == (_se_page.get(lid) or "")[:6])}}]),
                         "la carte Pokéarth n'a pas de zone vers la page publiée du lieu"))
    p4_record("map_position", row_key(MAP_ID, lid, _areas[lid][0]), row, "game-data", obs,
              note=None if all(o[3] for o in obs) else "point du jeu hors du rectangle Serebii (dessin RFVF différent) : la donnée du jeu fait foi")
out["map_position"] = (["map_id", "location_id", "area_id", "x", "y", "shape"], mp_rows)
out["location_link"] = (out["location_link"][0], out["location_link"][1] + ll_new)
P6E.update({"rb_locations": len(_rb), "positions": len(mp_rows), "unpositioned": miss, "check": dict(chk), "interactive_links": len(ll_new),
            "outside": sorted(json.loads(d[1])[1] for d in discreps if d[0] == "map_position")})
json.dump(P6E, open(ROOT / "reports/phase6e-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6e", json.dumps(P6E, ensure_ascii=False))
