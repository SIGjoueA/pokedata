# Phase 6, lot 6e-2 : cartes de région et positions des jeux « faciles » : Jaune (y), Or/Argent (gs), Cristal (c), Rubis/Saphir (rs),
# Émeraude (e), Rouge Feu/Vert Feuille (frlg) (tables game_map, map_position, location_link kind 'interactive'), schéma 1.7.0.
# Même méthode que le pilote 6e (rb, plan §41) : la donnée du jeu lue dans le désassemblage pret (commit épinglé) fait foi ;
# la carte Pokéarth de Serebii ne sert qu'au contrôle (transformation affine par axe ajustée sur les points, puis point dans
# le rectangle de la zone du lieu, marge d'une case) ; chaque désaccord est un écart `game-data`.
# Repères : y = case de la town map (comme rb) ; gs/c = pixel écran du curseur (arguments de la macro landmark, 160 × 144) ;
# rs/e/frlg = case de la grille de la carte de région (x, y, largeur, hauteur du JSON ; x, y = case en haut à gauche et `shape`
# = rectangle en coins de cases quand la zone fait plus d'une case). Aucune image copiée.
# Lien `interactive` : une seule ligne par URL (la contrainte UNIQUE de location_link n'inclut pas game_id) : le lien est porté
# par le premier jeu de la génération (rb pour Kanto 1re génération, gs, rs, frlg) ; y, c et e partagent la même page.
import json, re, collections

P6F = {"lot": "6e-2", "games": {}}
_MAN = load_manifest()
for _k in list(_MAN):
    if _k.startswith("dis:serebii-") and _k.endswith(".html"): _MAN[_k[:-5]] = _MAN[_k]


def _sdoc(k):
    e = _MAN[k]
    return doc("serebii", e["url"], e["revision"], e["sha256"])


def _areas(path):
    h = (ROOT / path).read_text("latin-1")
    A = collections.defaultdict(list)
    for href, shape, coords, title in re.findall(r'<area href="([^"]+)" shape="(\w+)" coords="([^"]+)" title="([^"]*)"', h):
        c = [int(v) for v in coords.split(",")]
        A[href].append((min(c[0], c[2]), min(c[1], c[3]), max(c[0], c[2]), max(c[1], c[3]), title))
    return A, (re.search(r"<title>([^<]*)</title>", h) or [0, ""])[1].strip()


def _page_of(x):
    return x.split("serebii.net", 1)[1]


# serebii pokearth page of each location (published in lots 6a to 6d)
_SEP = {r[1]: _page_of(r[5]) for r in out["location_link"][1] if r[2] == "serebii" and r[3] == "page" and "/pokearth/" in r[5]}
_LGAMES = collections.defaultdict(set)
for _r in out["location_game"][1]: _LGAMES[_r[1]].add(_r[0])
_AREAS = collections.defaultdict(list)
for _r in out["location_area"][1]: _AREAS[_r[1]].append(_r[0])
_REG = re.compile(r"^(kanto|johto|hoenn|sinnoh)-")


def _norm(l):
    return re.sub(r"^sea-", "", _REG.sub("", l))


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _ent(key):
    e = _MAN[key]
    return e, doc(e["source_id"], f"{e['url']} (commit {e['revision'][:10]})", e["revision"], e["sha256"])


# ------------------------------------------------------------------ per-game position builders: list of (location, map_id, x, y, shape, entry)
def yellow():
    e, d = _ent("dis:y_entries.asm")
    t = (ROOT / e["path"]).read_text("utf-8")
    EXTy, INTy = {}, collections.defaultdict(set)
    for x, y, nm, rest in re.findall(r"^\s*outdoor_map\s+(\d+),\s*(\d+),\s*(\w+)Name(.*)$", t, re.M):
        if "unused" not in rest: EXTy.setdefault(nm, (int(x), int(y)))
    for grp, x, y, nm in re.findall(r"^\s*indoor_map\s+(\w+),\s*(\d+),\s*(\d+),\s*(\w+)Name", t, re.M):
        INTy[re.sub(r"_\d+$", "", grp)].add((int(x), int(y)))
    M = "pokeyellow-y-kanto-town-map"
    maps = {M: dict(src="pokeyellow", e=e, d=d, w=160, h=144, cs="game-units", ser="dis:serebii-kanto1", note=(
        "Town map de Jaune (données du jeu, désassemblage pret/pokeyellow, commit épinglé). x, y = case de la town map telle que stockée par le jeu "
        "(ExternalMapEntries / InternalMapEntries), unités de 8 px, origine en haut à gauche ; même repère que Rouge/Bleu. Lieux intérieurs : case du groupe "
        "de cartes intérieures. Aucune image copiée ; rendu visible : Bulbapedia File:Kanto_Town_Map_RBY.png."))}
    P = []
    for lid in sorted(_LGAMES["y"]):
        k = _LOC.get(lid)
        if not k: continue
        if k[0] == "ext": xy = EXTy.get(k[1])
        else:
            s_ = INTy.get(k[1], set()); xy = next(iter(s_)) if len(s_) == 1 else None
        if xy: P.append((lid, M, xy[0], xy[1], None, ("ExternalMapEntries " if k[0] == "ext" else "InternalMapEntries ") + k[1]))
    return maps, P


_C_ALIAS = {"victory-road": "kanto-victory-road-1", "silver-cave": "mt-silver-cave"}


def crystal(g, key, repo, label):
    e, d = _ent(key)
    t = (ROOT / e["path"]).read_text("utf-8")
    L = re.findall(r"^\s*landmark\s+(-?\d+),\s*(-?\d+),\s*(\w+)Name", t, re.M)
    cm = {}
    for loc in _LGAMES[g]: cm.setdefault(_norm(loc), loc)
    maps, P = {}, []
    for rg, nm in (("johto", "Johto"), ("kanto", "Kanto")):
        M = f"{repo}-{g}-{rg}-town-map"
        maps[M] = dict(src=repo, e=e, d=d, w=160, h=144, cs="pixel-top-left", ser="dis:serebii-johto" if rg == "johto" else "dis:serebii-kanto2", note=(
            f"Carte {nm} de {label} (données du jeu, désassemblage pret/{repo}, commit épinglé, data/maps/landmarks.asm). x, y = pixel écran (160 × 144) du coin "
            "haut gauche du curseur, soit les deux premiers arguments de la macro `landmark` (le jeu stocke x + 8, y + 16 pour l'OAM). Aucune image copiée."))
    for i, (x, y, nm) in enumerate(L):
        if i == 0 or nm == "FastShip": continue
        rg = "johto" if i < 47 else "kanto"   # KANTO_LANDMARK = 47 (constants/landmark_constants.asm)
        s = _slug(re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Z])", " ", nm))
        loc = cm.get(s) or cm.get(_C_ALIAS.get(s, "")) or (_C_ALIAS.get(s) if _C_ALIAS.get(s) in _LGAMES[g] else None)
        if loc: P.append((loc, f"{repo}-{g}-{rg}-town-map", int(x), int(y), None, f"landmark #{i} {nm}"))
    return maps, P


def sections(g, key, layout_keys, repo, label, alias, mapid):
    e, d = _ent(key)
    S = {s["id"]: s for s in json.loads((ROOT / e["path"]).read_text("utf-8"))["map_sections"] if "x" in s}
    by = {}
    for sid, s in S.items(): by.setdefault(_slug(sid.replace("MAPSEC_", "")), s)
    cm = {_norm(l): l for l in _LGAMES[g]}
    # grid size and the cells of each section in each layout page (both layers: map, dungeon)
    pages = {}
    for pk, pm in layout_keys.items():
        t = (ROOT / _MAN[pk]["path"]).read_text("utf-8")
        layers = []
        for part in re.split(r"\[LAYER_DUNGEON\]", t):
            rows = [re.findall(r"MAPSEC_\w+", l) for l in part.split("\n") if l.strip().startswith("{") and "MAPSEC_" in l]
            if not rows:   # flat array (Ruby)
                ids = re.findall(r"MAPSEC_\w+", part); rows = [ids[i:i + 28] for i in range(0, len(ids), 28)]
            cells = collections.defaultdict(set)
            for r_, row in enumerate(rows):
                for c_, sid in enumerate(row): cells[sid].add((c_, r_))
            layers.append((len(rows[0]), len(rows), cells))
        pages[pm] = (layers[0][0], layers[0][1], layers, pk)
    maps = {}
    for pm, (w_, h_, layers, pk) in pages.items():
        maps[pm] = dict(src=repo, e=e, d=d, w=w_ * 8, h=h_ * 8, cs="game-units", ser=mapid[pm][1], note=(
            f"{mapid[pm][0]} de {label} (données du jeu, désassemblage pret/{repo}, commit épinglé : {e['url'].rsplit('/', 1)[1]} pour les sections, "
            f"{_MAN[pk]['url'].rsplit('/', 1)[1]} pour la grille de {w_} × {h_} cases). x, y = case en haut à gauche de la section, telle que stockée par le jeu "
            "(unités de 8 px, origine en haut à gauche) ; quand la section fait plus d'une case, `shape` donne le rectangle en coins de cases "
            "[[x, y], [x + largeur, y], [x + largeur, y + hauteur], [x, y + hauteur]]. Les sections dont le JSON n'a que l'emplacement par défaut (0, 0, 1, 1) "
            "(donjons de Rouge Feu/Vert Feuille) sont placées d'après la grille du calque des donjons. Aucune image copiée."))
    P = []
    for loc in sorted(_LGAMES[g]):
        s = by.get(_norm(loc)) or by.get(_slug(alias.get(loc, ""))) or by.get(_slug(loc))
        if not s: continue
        sid = s["id"]
        rect = (s["x"], s["y"], s["width"], s["height"])
        rc = {(rect[0] + i, rect[1] + j) for i in range(rect[2]) for j in range(rect[3])}
        placeholder = rect == (0, 0, 1, 1) and not any((0, 0) in pg[2][0][2].get(sid, ()) for pg in pages.values())
        alt = None
        if not placeholder:
            pm = next((pm for pm, pg in pages.items() if pg[2][0][2].get(sid) and pg[2][0][2][sid] & rc), None) or next((pm for pm, pg in pages.items() if any(sid in l_[2] for l_ in pg[2])), list(pages)[0])
        else:
            pm = next((pm for pm, pg in pages.items() if len(pg[2]) > 1 and pg[2][1][2].get(sid)), None) or next((pm for pm, pg in pages.items() if pg[2][0][2].get(sid)), None)
            if not pm: continue
            cl = pages[pm][2][1][2].get(sid) if len(pages[pm][2]) > 1 and pages[pm][2][1][2].get(sid) else pages[pm][2][0][2][sid]
            x0, y0 = min(c[0] for c in cl), min(c[1] for c in cl); x1, y1 = max(c[0] for c in cl), max(c[1] for c in cl)
            if len(cl) == (x1 - x0 + 1) * (y1 - y0 + 1): rect = (x0, y0, x1 - x0 + 1, y1 - y0 + 1)
            else:
                f = min(cl, key=lambda c: (c[1], c[0])); rect = (f[0], f[1], 1, 1); alt = sorted(cl)
        shp = None if rect[2] == rect[3] == 1 else [[rect[0], rect[1]], [rect[0] + rect[2], rect[1]], [rect[0] + rect[2], rect[1] + rect[3]], [rect[0], rect[1] + rect[3]]]
        P.append((loc, pm, rect[0], rect[1], shp, sid + (" (grille du calque des donjons" + (", cases non contiguës : première case ; cases " + json.dumps(alt) if alt else "") + ")" if placeholder else "")))
    return maps, P


GAMES = {}
GAMES["y"] = yellow()
GAMES["gs"] = crystal("gs", "dis:g_landmarks.asm", "pokegold", "Or/Argent")
GAMES["c"] = crystal("c", "dis:c_landmarks.asm", "pokecrystal", "Cristal")
GAMES["rs"] = sections("rs", "dis:r_rm.json", {"dis:r_layout.h": "pokeruby-rs-hoenn-region-map"}, "pokeruby", "Carte de région de Hoenn", {
    "underwater-route-124": "underwater-124", "underwater-route-126": "underwater-126", "team-aqua-hideout": "evil-team-hideout", "team-magma-hideout": "evil-team-hideout"},
    {"pokeruby-rs-hoenn-region-map": ("Carte de région de Hoenn", "dis:serebii-hoenn")})
GAMES["e"] = sections("e", "dis:e_rm.json", {"dis:e_layout.h": "pokeemerald-e-hoenn-region-map"}, "pokeemerald", "Carte de région de Hoenn", {
    "underwater-route-124": "underwater-124", "underwater-route-126": "underwater-126", "team-aqua-hideout": "aqua-hideout", "hoenn-battle-tower": "battle-frontier"},
    {"pokeemerald-e-hoenn-region-map": ("Carte de région de Hoenn", "dis:serebii-hoenn")})
_FM = {"pokefirered-frlg-kanto-region-map": ("Carte de région de Kanto", "dis:serebii-kanto3"), "pokefirered-frlg-sevii-123-region-map": ("Carte des îles Sevii 1 à 3", "dis:serebii-kanto3"),
       "pokefirered-frlg-sevii-45-region-map": ("Carte des îles Sevii 4 et 5", "dis:serebii-kanto3"), "pokefirered-frlg-sevii-67-region-map": ("Carte des îles Sevii 6 et 7", "dis:serebii-kanto3")}
GAMES["frlg"] = sections("frlg", "dis:f_rm.json", {"dis:f_layout_kanto.h": "pokefirered-frlg-kanto-region-map", "dis:f_layout_sevii_123.h": "pokefirered-frlg-sevii-123-region-map",
                                                   "dis:f_layout_sevii_45.h": "pokefirered-frlg-sevii-45-region-map", "dis:f_layout_sevii_67.h": "pokefirered-frlg-sevii-67-region-map"},
                         "pokefirered", "Rouge Feu/Vert Feuille", {"kanto-sea-route-19": "route-19", "kanto-sea-route-20": "route-20", "kanto-sea-route-21": "route-21", "kanto-victory-road-2": "kanto-victory-road",
                                                                   "kanto-safari-zone": "kanto-safari-zone", "ss-anne": "s-s-anne", "trainer-tower-exterior": "trainer-tower", "viapos-chamber": "viapois-chamber"}, _FM)
# link holder: first game of each Serebii page (UNIQUE key without game_id)
HOLDER = {"gs": True, "rs": True, "frlg": True}
SER_URL = {"dis:serebii-johto": "serebii-johto", "dis:serebii-hoenn": "serebii-hoenn", "dis:serebii-kanto2": "serebii-kanto2", "dis:serebii-kanto3": "serebii-kanto3"}
_SER_RB = _MAN["serebii:pokearth-kanto-1st"]
_MAN["dis:serebii-kanto1"] = {**_SER_RB, "path": _SER_RB["path"]}

gm_hdr = ["id", "game_id", "source_id", "url", "width_px", "height_px", "coord_system", "retrieved_at", "note"]
gm_rows, mp_rows, ll_new = list(out["game_map"][1]), list(out["map_position"][1]), []
_prev_ll = {(r["location_id"], r["source_id"], r["kind"], r["language_id"], r["url"]): int(r["id"]) for r in read_csv("location_link")}
_next = max([int(r[0]) for r in out["location_link"][1]] + list(_prev_ll.values()) + [0]) + 1
d_ser, A_ser = {}, {}
for key in ("dis:serebii-johto", "dis:serebii-hoenn", "dis:serebii-kanto2", "dis:serebii-kanto3", "dis:serebii-kanto1"):
    e = _MAN[key]; d_ser[key] = _sdoc(key); A_ser[key] = _areas(e["path"])[0]
SURL = {k: _MAN[k]["url"] for k in d_ser}


def _fit(pairs, i, j):
    n = len(pairs); sx = sum(p[i] for p in pairs); sy = sum(p[j] for p in pairs)
    sxx = sum(p[i] ** 2 for p in pairs); sxy = sum(p[i] * p[j] for p in pairs)
    den = n * sxx - sx * sx
    if n < 3 or abs(den) < 1e-9: return None
    a = (n * sxy - sx * sy) / den
    return a, (sy - a * sx) / n


for g, (maps, P) in GAMES.items():
    st = {"maps": len(maps), "positions": len(P), "locations": len(_LGAMES[g]), "unpositioned": sorted(l for l in _LGAMES[g] if l not in {p[0] for p in P}),
          "serebii": collections.Counter(), "links": 0, "per_map": {}, "fit": {}, "disagree": []}
    # one game_map row per map
    for M, c in maps.items():
        row = [M, g, c["src"], c["e"]["url"], c["w"], c["h"], c["cs"], c["e"]["retrieved_at"], c["note"]]
        gm_rows.append(row)
        p4_record("game_map", row_key(M), row, "game-data", [(c["src"], c["d"], {"url": c["e"]["url"], "coord_system": c["cs"]}, True)])
    # cross-check per map
    fits = {}
    for M, c in maps.items():
        sk = c["ser"]; A = A_ser[sk]
        pts = []
        for (lid, pm, x, y, shp, ent) in P:
            if pm != M: continue
            R_ = A.get(_SEP.get(lid, ""), [])
            if R_:
                cx = x + (0 if not shp else (shp[1][0] - shp[0][0]) / 2); cy = y + (0 if not shp else (shp[2][1] - shp[0][1]) / 2)
                a = R_[0]; pts.append((cx, cy, (a[0] + a[2]) / 2, (a[1] + a[3]) / 2))
        fx = fy = None
        use = pts
        for _ in range(2):
            fx, fy = _fit(use, 0, 2), _fit(use, 1, 3)
            if not fx or not fy: break
            sc = max(8.0, abs(fx[0]), abs(fy[0]))
            use2 = [p for p in pts if abs(fx[0] * p[0] + fx[1] - p[2]) <= 1.5 * sc and abs(fy[0] * p[1] + fy[1] - p[3]) <= 1.5 * sc]
            if len(use2) < 3 or len(use2) == len(use): break
            use = use2
        fits[M] = (fx, fy)
        st["fit"][M] = {"points": len(pts), "inliers": len(use), "x": [round(v, 3) for v in fx] if fx else None, "y": [round(v, 3) for v in fy] if fy else None}
    # positions
    for (lid, M, x, y, shp, ent) in P:
        c = maps[M]; areas = _AREAS[lid]
        if len(areas) != 1: st.setdefault("skipped_area", []).append(lid); continue
        row = [M, lid, areas[0], float(x), float(y), canon(shp) if shp else None]
        mp_rows.append(row)
        obs = [(c["src"], c["d"], {"entry": ent, "x": x, "y": y, **({"shape": shp} if shp else {})}, True)]
        sk = c["ser"]; R_ = A_ser[sk].get(_SEP.get(lid, ""), []); fx, fy = fits[M]
        ok_link = False
        if R_ and fx and fy:
            sc = max(8.0, abs(fx[0]), abs(fy[0]))
            cx = x + (0 if not shp else (shp[1][0] - shp[0][0]) / 2); cy = y + (0 if not shp else (shp[2][1] - shp[0][1]) / 2)
            px, py = fx[0] * cx + fx[1], fy[0] * cy + fy[1]
            inside = any(a[0] - sc <= px <= a[2] + sc and a[1] - sc <= py <= a[3] + sc for a in R_)
            obs.append(("serebii", d_ser[sk], {"area": [list(a[:4]) for a in R_], "title": R_[0][4], "projected": [round(px, 1), round(py, 1)], "inside": inside}, inside))
            st["serebii"]["agree" if inside else "disagree"] += 1
            if not inside: st["disagree"].append(lid)
        elif R_:
            st["serebii"]["unchecked"] += 1
        else:
            st["serebii"]["no_area"] += 1
        p4_record("map_position", row_key(M, lid, areas[0]), row, "game-data", obs,
                  note=None if all(o[3] for o in obs) else "point du jeu hors du rectangle Serebii (dessin différent) : la donnée du jeu fait foi")
        st["per_map"][M] = st["per_map"].get(M, 0) + 1
        # interactive link (holder games only; area on the Serebii page that points to the location's page)
        if R_ and HOLDER.get(g):
            url = SURL[sk]
            k_ = (lid, "serebii", "interactive", "en", url)
            lr = [_prev_ll.get(k_), lid, "serebii", "interactive", "en", url, g, "Serebii.net Pokéarth", _MAN[sk]["retrieved_at"]]
            if lr[0] is None: lr[0] = _next; _next += 1
            ll_new.append(lr); st["links"] += 1
            p4_record("location_link", row_key(lr[0]), lr, "majority",
                      [("serebii", d_ser[sk], {"url": url, "status": 200, "area_href": _SEP[lid]}, True), (c["src"], c["d"], {"entry": ent}, True)])
        elif not R_ and HOLDER.get(g):
            discreps.append(("location_link", row_key("location", lid, f"serebii-interactive-{g}"), "url", canon(None), "open",
                             canon([{"source": "serebii", "document_id": d_ser[sk], "value": {"page": _SEP.get(lid), "map_page": SURL[sk]}}]),
                             "la carte Pokéarth n'a pas de zone vers la page publiée du lieu"))
    st["serebii"] = dict(st["serebii"]); P6F["games"][g] = st
out["game_map"] = (gm_hdr, gm_rows)
out["map_position"] = (["map_id", "location_id", "area_id", "x", "y", "shape"], mp_rows)
out["location_link"] = (out["location_link"][0], out["location_link"][1] + ll_new)
json.dump(P6F, open(ROOT / "reports/phase6e2-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6e2", json.dumps({g: {k: v for k, v in s.items() if k in ("maps", "positions", "locations", "serebii", "links", "per_map")} for g, s in P6F["games"].items()}, ensure_ascii=False))
