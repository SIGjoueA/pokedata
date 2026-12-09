# Phase 6, lot 6e-7 : positions de la génération 7 : Soleil/Lune (sm) ; Ultra-Soleil/Ultra-Lune (usum) sans source de positions. Même méthode que 6e-6 (plan §46).
# Serebii : la page Pokéarth /alola/ (200, sans redirection) n'est qu'une image et une liste déroulante, sans <area> : ni position ni lien interactive possible.
# Aucune donnée de jeu de town map lisible. Seule source de coordonnées : la page « SM - Map Dex » de Project Pokémon (points de vol extraits du jeu : identifiant de
# carte et coordonnées monde X, Z d'un point d'atterrissage), statut `single-source`. Une carte par île (carte d'île 0 Mele-Mele, 49 Akala, 97 Ula-Ula, 168 Poni).
# Seuls les points de vol des cartes d'île, uniques pour un lieu de la base, sont publiés ; aucune position inventée, rien n'est copié pour USUM.
import json, re, html as _html

P6J = {"lot": "6e-7", "games": {}}
_PK = _MAN["dis:projectpokemon-sm-map-dex.html"]; _PKD = doc("projectpokemon", _PK["url"], _PK["revision"], _PK["sha256"])
_SA = _MAN["dis:serebii-alola.html"]; _SAD = doc("serebii", _SA["url"], _SA["revision"], _SA["sha256"])
_ph = (ROOT / _PK["path"]).read_text("utf-8", "replace")
_PTS = {}
for _tr in re.findall(r"<tr[^>]*>(.*?)</tr>", _ph, re.S):
    _c = [_html.unescape(re.sub(r"<[^>]+>", "", x)) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", _tr, re.S)]
    _c = [c_ for c_ in _c if c_.strip()]
    if len(_c) < 2: continue
    _m = re.search(r"Map:\s*(\d+)\s*X:\s*(-?[\d.]+)\s*Y:\s*(-?[\d.]+)\s*Z:\s*(-?[\d.]+)", " ".join(_c[1:]))
    if not _m: continue
    _PTS.setdefault(" ".join(_c[0].split()), (int(_m[1]), float(_m[2]), float(_m[3]), float(_m[4])))
_ISL = {0: ("melemele", "Mele-Mele"), 49: ("akala", "Akala"), 97: ("ulaula", "Ula-Ula"), 168: ("poni", "Poni")}
# page label → location id of the database (labels of fly-to points that are unique for their location; Route 1, 2, 5 and Royal Avenue have several points: not published)
_ALIAS = {"Hau'oli City Shopping District": "hauoli-city--shopping-district", "Route 2 Hau'oli Cementery": "hauoli-cemetery", "Route 2 Verdant Cave": "verdant-cavern",
          "Route 1 Ten Carat Hill": "ten-carat-hill", "Melemele Meadow": "melemele-meadow", "Iki Town": "iki-town", "Paniola Town": "paniola-town",
          "Route 5 Lush Jungle": "lush-jungle", "Route 7": "alola-route-7", "Route 8": "alola-route-8", "Route 9": "alola-route-9", "Konikoni City": "konikoni-city",
          "Malie City": "malie-city", "Route 12": "alola-route-12", "Tapu Village": "tapu-village", "Route 16": "alola-route-16", "Seafolk Village": "seafolk-village",
          "Vast Poni Canyon": "vast-poni-canyon", "Poni Meadow": "poni-meadow"}
gm_rows, mp_rows = list(out["game_map"][1]), list(out["map_position"][1])
st = {"maps": 0, "positions": 0, "links": 0, "skipped": {}, "unpositioned": []}
maps = {}
for lbl, lid in _ALIAS.items():
    if lbl not in _PTS or lid not in _LGAMES["sm"] or _PTS[lbl][0] not in _ISL:
        st["skipped"][lbl] = "absent from the page, the database or not on an island map"; continue
    mid, X, Y, Z = _PTS[lbl]; isl, nm = _ISL[mid]; M = f"projectpokemon-sm-{isl}-fly"
    if M not in maps:
        maps[M] = dict(nm=nm, mid=mid)
        note = (f"Île de {nm} de Soleil/Lune : coordonnées monde des points de vol (Poképager) de la carte d'île {mid} du jeu, d'après la page « SM - Map Dex » de Project Pokémon "
                "(communauté, extrait du jeu ; une seule source, statut single-source). x = X, y = Z de la page (Y est l'altitude) en unités du jeu ; l'origine, le sens des axes et "
                "l'étendue de la carte ne sont pas vérifiés (width_px et height_px vides) ; c'est le point d'atterrissage du vol, pas le centre du lieu. Serebii (Pokéarth /alola/, "
                "HTTP 200) n'a qu'une image sans zones : aucune position ni lien interactive. Seuls les lieux ayant un seul point de vol sont publiés. Aucune image copiée.")
        row = [M, "sm", "projectpokemon", _PK["url"], None, None, "game-units", _PK["retrieved_at"], note]
        gm_rows.append(row); st["maps"] += 1
        p4_record("game_map", row_key(M), row, "single-source", [("projectpokemon", _PKD, {"url": _PK["url"], "map_id": mid, "coord_system": "game-units"}, True)])
    areas = _AREAS[lid]
    if len(areas) != 1: st["skipped"][lbl] = "area"; continue
    prow = [M, lid, areas[0], X, Z, None]
    mp_rows.append(prow); st["positions"] += 1
    p4_record("map_position", row_key(M, lid, areas[0]), prow, "single-source", [("projectpokemon", _PKD, {"label": lbl, "map": mid, "X": X, "Y": Y, "Z": Z}, True)])
for g in ("sm", "usum"):
    for lid in sorted(_LGAMES[g]):
        discreps.append(("location_link", row_key("location", lid, f"serebii-interactive-{g}"), "url", canon(None), "open",
                         canon([{"source": "serebii", "document_id": _SAD, "value": {"map_page": _SA["url"], "areas": 0}}]),
                         "la page Pokéarth d'Alola n'a pas de carte cliquable (une image et une liste déroulante, sans zone) : pas de lien interactive" +
                         (" ; pas de source de positions pour Ultra-Soleil/Ultra-Lune (la page Map Dex ne couvre que Soleil/Lune)" if g == "usum" else "")))
st["unpositioned"] = sorted(l for l in _LGAMES["sm"] if l not in {r[1] for r in mp_rows if r[0].startswith("projectpokemon-sm-")})
P6J["games"] = {"sm": st, "usum": {"maps": 0, "positions": 0, "links": 0, "locations": len(_LGAMES["usum"])}, "points_on_page": len(_PTS)}
out["game_map"] = (out["game_map"][0], gm_rows)
out["map_position"] = (out["map_position"][0], mp_rows)
json.dump(P6J, open(ROOT / "reports/phase6e7-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase6e7", json.dumps({k: v for k, v in P6J["games"]["sm"].items() if k != "unpositioned"}, ensure_ascii=False), "points", len(_PTS))
