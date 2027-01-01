# Lot 10c — chantier « objets jeu par jeu », lot #21 : tous les objets du sac de Pokémon Let's Go, Pikachu / Évoli (lgpe).
# Seul lgpe est traité dans ce lot.
# Modèles : lots 9i (Épée / Bouclier) et 9m (Ultra-Soleil / Ultra-Lune) pour les index PKHeX modernes,
#   lots 10a (Rouge / Bleu) et 10b (Jaune) pour la structure.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 10b.
# Sources :
#   - PKHeX (rang 1) : ItemStorage7GG.cs (PKHeX.Core 26.10.18). Poches Candy, Medicine, Machine, PowerUp, Catching, Battle, General ;
#     la liste Key (32 index) est incluse dans General : ce sont des objets clé rangés dans la poche Items (PlayerBag7b).
#     280 index distincts. PKHeX ne définit pas de liste Unreleased pour LGPE.
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 7 : index interne ↔ id PokeAPI), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 19 = Let's Go, prix d'achat).
# Règles :
#   - index moderne → id PokeAPI par item_game_indices (gén. 7).
#   - objets existants reliés plutôt que doublonnés :
#       Clé Secrète 872 (PokeAPI 1020 secret-key--letsgo) → 445 (secret-key, comme rb / y / frlg) ;
#       Passe Bateau (GP/GE) 873 (PokeAPI 1021 ss-ticket--letsgo) → 433 (ss-ticket), comme variants.json ;
#       Colis 875 (PokeAPI 1022 parcel--letsgo) → 543 (oaks-parcel, colis pour le Prof. Chen, comme rb / y / frlg), pas 436 (Sinnoh) ;
#       Carte Magnétique 876 (PokeAPI 1023 card-key--letsgo) → 475 (card-key, comme rb / y / frlg).
#     Ces 4 écarts avec PokeAPI sont consignés et clos game-data.
#   - Boîte Pokémon (1) 121 → nouvel objet PokeAPI 1007 (pokemon-box). PKHeX donne le même nom, au marqueur (1)/(2) près,
#     que la Boîte Pokémon (2) 1075 de SWSH, déjà en base sous 1139 (pokemon-box-link) ; PokeAPI distingue les deux objets,
#     le lot 9i n'a pas appliqué cette fusion, et la description LGPE est vide. Écart consigné (manual).
#   - Lettre Végétale (GP) 894 et (GE) 895 : deux variantes de version du même objet, fusionnées sur 1033
#     (leaf-letter--pikachu), 895 dans extra.alt_game_indices, comme variants.json.
#   - marqueurs internes PKHeX « (1) », « (GP/GE) », « (GP) », « (GE) » retirés des noms.
#   - 280 index → 279 objets : 155 item existants réutilisés et 124 nouveaux item PokeAPI (aucun id >= 10000).
#   - item_game : game_id = 'lgpe', game_index = plus petit index PKHeX de l'objet, price = prix d'achat PokeAPI LGPE si connu,
#     extra = {"pocket": …}.
# Les 2 150 objets, leurs noms et les 9 443 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P10C = collections.Counter()

_games10c = [dict(zip(out["game"][0], r)) for r in out["game"][1]]
_lg10c = [g for g in _games10c if g["id"] == "lgpe"]
assert len(_lg10c) == 1 and int(_lg10c[0]["generation_id"]) == 7 and _lg10c[0]["pokeapi_version_group"] == "lets-go-pikachu-lets-go-eevee", _lg10c

_SRC10C = CACHE / "pkhex-src" / "ItemStorage7GG.cs"
_TXT10C = _SRC10C.read_text(encoding="utf-8")
assert "public sealed class ItemStorage7GG : IItemStorage" in _TXT10C
_d_is7gg = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage7GG.cs", "26.10.18", file_sha(_SRC10C))
_d_pkidx_10c = pkdoc("item_game_indices")
_d_pkitems_10c = pkdoc("items")
_d_pknames_10c = pkdoc("item_names")
_d_pkprices_10c = pkdoc("item_prices")

def _list10c(name):
    _m = re.search(r"ReadOnlySpan<ushort>\s+" + name + r"\s*=>\s*\[(.*?)\]\s*;", _TXT10C, re.S)
    assert _m, f"lot 10c: list {name} not found"
    _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
    # en C#, les zéros initiaux restent décimaux
    return [int(x) for x in re.findall(r"\b\d+\b", _body)]

_POCKETS10C = ["Candy", "Medicine", "Machine", "PowerUp", "Catching", "Battle", "General"]
_pocket10c = {}
for _p in _POCKETS10C:
    for _x in _list10c(_p):
        if _x == 0:
            continue
        assert _x not in _pocket10c, f"lot 10c: index {_x} in two pockets"
        _pocket10c[_x] = _p
assert collections.Counter(_pocket10c.values()) == {"Candy": 99, "Medicine": 22, "Machine": 60, "PowerUp": 8,
                                                    "Catching": 14, "Battle": 24, "General": 53}, collections.Counter(_pocket10c.values())
assert len(_pocket10c) == 280, len(_pocket10c)
_key10c = set(_list10c("Key"))
assert len(_key10c) == 32 and _key10c <= {i for i, p in _pocket10c.items() if p == "General"}
assert not re.search(r"\bUnreleased\b", _TXT10C)

_idx7_10c = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "7":
        _idx7_10c[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN10C = NMI["en"]["items"]

def _pk10c(i):
    c = sorted(set(_idx7_10c.get(i, [])))
    assert len(c) == 1, (i, c)
    return c[0]

# index PKHeX → id PokeAPI brut, puis rattachement aux objets existants
_LINK10C = {872: 445, 873: 433, 875: 543, 876: 475}
_PKAPI10C = {872: 1020, 873: 1021, 875: 1022, 876: 1023}
assert {_i: _pk10c(_i) for _i in _LINK10C} == _PKAPI10C
assert _pk10c(894) == 1033 and _pk10c(895) == 1034
assert pk_items[1022]["identifier"] == "parcel--letsgo" and pk_items[543]["identifier"] == "oaks-parcel"
assert pk_items[1007]["identifier"] == "pokemon-box" and pk_items[1139]["identifier"] == "pokemon-box-link"
assert _MODERN10C[875] == "Parcel" and _MODERN10C[121] == "Pokémon Box Link (1)"

_groups10c = collections.defaultdict(list)   # item id -> [pkhex indices]
_pkapi_of10c = {}
for _i in sorted(_pocket10c):
    _pid = _pk10c(_i)
    _pkapi_of10c[_i] = _pid
    if _i in _LINK10C:
        _pid = _LINK10C[_i]
    elif _i == 895:
        _pid = 1033
    _groups10c[_pid].append(_i)
assert len(_groups10c) == 279, len(_groups10c)
assert sorted(_groups10c[1033]) == [894, 895]
assert not ({1139, 1020, 1021, 1022, 1023, 1034} & set(_groups10c))
assert _groups10c[1007] == [121]
assert _groups10c[50] == [50] and _groups10c[1136] == [1056] and _groups10c[1137] == [1057]

_STATE10C = re.compile(r"\s*(?:\(1\)|\(GP/GE\)|\(GP\)|\(GE\))\s*$")
def _nm10c(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE10C.sub("", v) if v else None

_items10c = list(out["item"][1])
_have10c = {r[0] for r in _items10c}
_slugs10c = {r[1] for r in _items10c}
_before_items10c = {r[0]: tuple(r) for r in _items10c}
assert len(_have10c) == 2150, len(_have10c)

for _iid in sorted(_groups10c):
    if _iid in _have10c:
        P10C["items_existing"] += 1
        continue
    assert _iid < 10000, _iid
    _idxs = sorted(_groups10c[_iid])
    _i0 = _idxs[0]
    _slug = pk_items[_iid]["identifier"]
    _cat = pk_icat.get(pk_items[_iid]["category_id"])
    _obs = [("pkhex", d_nmi, nname(_nm10c("en", _i0)))]
    if pk_item_names[_iid].get("en"):
        _obs.append(("pokeapi", _d_pkitems_10c, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs10c, f"lot 10c: slug clash {_iid} {_slug}"
    _slugs10c.add(_slug)
    _items10c.append([_iid, _slug, _cat, None])
    _have10c.add(_iid)
    P10C["items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm10c(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_10c, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 10c: missing name {_iid} {_lang}"
        P10C["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items10c, key=lambda r: r[0]))
assert all(tuple(r) == _before_items10c[r[0]] for r in out["item"][1] if r[0] in _before_items10c)
assert P10C["items_existing"] == 155 and P10C["items_added_pokeapi"] == 124, dict(P10C)
assert len(out["item"][1]) == 2274, len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (lgpe)
_price10c = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "19" and _r["purchase_price"]:
        _price10c[int(_r["item_id"])] = int(_r["purchase_price"])
assert _price10c == {2: 500, 3: 300}, _price10c

_NOTE10C = {
    872: "Let's Go, index 872 = Secret Key (PKHeX) → 445 (secret-key), la Clé Secrète de Kanto déjà reliée à rb, y et frlg ; PokeAPI l'associe à 1020 (secret-key--letsgo).",
    873: "Let's Go, index 873 = S.S. Ticket (GP/GE) (PKHeX) → 433 (ss-ticket), le Passe Bateau déjà relié aux jeux de Kanto et Johto ; PokeAPI l'associe à 1021 (ss-ticket--letsgo).",
    875: "Let's Go, index 875 = Parcel (PKHeX) → 543 (oaks-parcel), le Colis Chen de Kanto déjà relié à rb, y et frlg ; PokeAPI l'associe à 1022 (parcel--letsgo).",
    876: "Let's Go, index 876 = Card Key (PKHeX) → 475 (card-key), la Carte Magnétique de Kanto déjà reliée à rb, y, frlg, gs, c et hgss ; PokeAPI l'associe à 1023 (card-key--letsgo).",
}

_ig10c = list(out["item_game"][1])
_ig_before10c = [tuple(r) for r in _ig10c]
_seen10c = {(r[0], r[1]) for r in _ig10c}
assert len(_ig10c) == 9443, len(_ig10c)
for _iid in sorted(_groups10c):
    assert (_iid, "lgpe") not in _seen10c
    _idxs = sorted(_groups10c[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "lgpe")
    resolve("item_game", _rk, "*", [("pkhex", _d_is7gg, True)])
    if _i0 in _NOTE10C:
        discreps.append(("item_game", _rk, "item_id", canon(_iid), "game-data",
                         canon([{"source": "pokeapi", "value": _PKAPI10C[_i0], "document_id": _d_pkidx_10c}]),
                         _NOTE10C[_i0]))
        P10C["discrepancies"] += 1
    if _i0 == 121:
        discreps.append(("item_game", _rk, "item_id", canon(1007), "manual",
                         canon([{"source": "pkhex", "value": 1139, "document_id": d_nmi}]),
                         "Let's Go, index 121 = Pokémon Box Link (1) (PKHeX) → 1007 (pokemon-box), l'id PokeAPI de gén. 7. "
                         "Même nom que la Boîte Pokémon (2) 1075 de SWSH, 1139 (pokemon-box-link), déjà en base ; "
                         "PokeAPI distingue les deux objets et la description LGPE est vide : pas de fusion, comme au lot 9i."))
        P10C["discrepancies"] += 1
    _price = _price10c.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_10c, _price)])
        P10C["price_known"] += 1
    _extra = {"pocket": _pocket10c[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P10C["duplicates_merged"] += len(_idxs) - 1
    _ig10c.append([_iid, "lgpe", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen10c.add((_iid, "lgpe"))
    P10C["item_game_lgpe_added"] += 1
assert [tuple(r) for r in _ig10c[:9443]] == _ig_before10c
assert P10C["item_game_lgpe_added"] == 279 and P10C["discrepancies"] == 5 and P10C["duplicates_merged"] == 1, dict(P10C)
_ig10c.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig10c)

print("phase10c", json.dumps(dict(sorted(P10C.items())), ensure_ascii=False))
