# Lot 10b — chantier « objets jeu par jeu », lot #20 : tous les objets du sac de Pokémon Jaune (y).
# Seul y est traité dans ce lot. Dans la table game, Jaune a l'identifiant y (groupe de versions PokeAPI yellow).
# Modèle : lot 10a (Rouge / Bleu).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 10a.
# Sources :
#   - PKHeX (rang 1) : ItemStorage1.cs (PKHeX.Core 26.10.18), liste unique General pour toute la gén. 1 :
#     125 entrées dont 0 (vide) → 124 objets. La gén. 1 n'a pas de poches de sac : extra reste vide, sans champ pocket.
#   - PokeAPI (rang 3) : prix du groupe de versions 2 = Jaune (item_prices.csv, prix d'achat), identiques à ceux de Rouge / Bleu.
# Différences avec Rouge / Bleu : aucune dans les objets du sac. Le désassemblage pret/pokeyellow a les mêmes index,
#   noms, prix et attaques des CT/CS que pret/pokered. Ses seules constantes supplémentaires,
#   TWISTEDSPOON_GSC ($60) et LIGHT_BALL_GSC ($a3), servent à la compatibilité des objets tenus de la Capsule Temporelle
#   et ne sont pas des objets du sac de Jaune.
# Exclusions : les mêmes qu'au lot 10a (Safari Ball 8, index glitch et inutilisés, etc.).
# Rattachements : réutilisation directe de la table d'index gén. 1 _map_10a du lot 10a, dont Colis Chen 70 → 543.
#   - 124 index → 124 objets existants ; aucun nouvel objet, donc aucune attribution 10000 + index.
# Les 2 150 objets, leurs noms et les 9 319 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P10B = collections.Counter()

_games10b = [dict(zip(out["game"][0], r)) for r in out["game"][1]]
_y10b = [g for g in _games10b if g.get("pokeapi_version_group") == "yellow"]
assert len(_y10b) == 1 and _y10b[0]["id"] == "y" and int(_y10b[0]["generation_id"]) == 1, _y10b

_d_is1_10b = _d_is1_10a
_d_pkidx_10b = _d_pkidx_10a
_d_pkprices_10b = _d_pkprices_10a

# table d'index gén. 1 de Rouge / Bleu, partagée par PKHeX ItemStorage1
_map_10b = dict(_map_10a)
assert len(_map_10b) == len(set(_map_10b.values())) == 124
assert _map_10b[70] == 543 and _EN10A[70] == "Oak's Parcel"
assert not ({0, 7, 8, 9, 44, 50, 59, 96, 163, *range(21, 29), *range(84, 196), *range(251, 256)} & set(_map_10b))

_have10b = {r[0] for r in out["item"][1]}
assert len(_have10b) == 2150, len(_have10b)
assert set(_map_10b.values()) <= _have10b, "lot 10b: item absent de la base"
P10B["items_existing"] = len(_map_10b)

# ----------------------------------------------------------------------------- item_game (y)
_price10b = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "2" and _r["purchase_price"]:
        _price10b[int(_r["item_id"])] = int(_r["purchase_price"])
assert set(_price10b) & set(_map_10b.values()) == {2, 3, 305, 306}

_ig10b = list(out["item_game"][1])
_ig_before10b = [tuple(r) for r in _ig10b]
_seen10b = {(r[0], r[1]) for r in _ig10b}
assert len(_ig10b) == 9319, len(_ig10b)
assert {r[2]: r[0] for r in _ig10b if r[1] == "rb"} == _map_10b
for _i0 in sorted(_map_10b):
    _iid = _map_10b[_i0]
    assert (_iid, "y") not in _seen10b
    _rk = row_key(_iid, "y")
    resolve("item_game", _rk, "*", [("pkhex", _d_is1_10b, True)])
    if _i0 == 70:
        # même divergence qu'au lot 10a : le nom PKHeX désigne le Colis Chen, PokeAPI associe l'index au Colis de Sinnoh
        _f10b = CACHE / "pkhex-src" / "text_ItemsG1_en.txt"
        _d10b = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen1/text_ItemsG1_en.txt",
                    "26.10.18", file_sha(_f10b))
        discreps.append(("item_game", _rk, "item_id", canon(543), "game-data",
                         canon([{"source": "pokeapi", "value": 436, "document_id": _d_pkidx_10b}]),
                         "Jaune, index gén. 1 : 70 = Oak's Parcel (PKHeX) → 543 (oaks-parcel), comme en rb et frlg ; "
                         "PokeAPI l'associe à 436 (parcel, Colis de Sinnoh)."))
    _price = _price10b.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_10b, _price)])
        P10B["price_known"] += 1
    # la gén. 1 n'a pas de poches : aucun champ pocket
    _ig10b.append([_iid, "y", _i0, _price, None])
    _seen10b.add((_iid, "y"))
    P10B["item_game_y_added"] += 1
assert [tuple(r) for r in _ig10b[:9319]] == _ig_before10b
_ig10b.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig10b)

print("phase10b", json.dumps(dict(sorted(P10B.items())), ensure_ascii=False))
