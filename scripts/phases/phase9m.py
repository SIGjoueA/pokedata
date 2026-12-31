# Lot 9m — chantier « objets jeu par jeu », lot #5 : tous les objets du sac de Pokémon Ultra-Soleil / Ultra-Lune (usum).
# Modèle : lot 9k (Soleil / Lune).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9k.
# Sources :
#   - PKHeX (rang 1) : ItemStorage7USUM.cs (PKHeX.Core 26.10.18) : poches Key, Roto, ZCrystalKey, ZCrystalHeld propres à USUM ;
#     General, Machine, Medicine, Berry et la liste Unreleased sont celles de ItemStorage7SM.cs (using static ItemStorage7SM).
#     676 index ; liste Unreleased = 56 index.
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 7 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 18 = Ultra-Soleil / Ultra-Lune, prix d'achat).
# Règles (identiques au lot 9k) :
#   - index → id PokeAPI par item_game_indices (gén. 7), sinon par nom anglais ; alias canoniques des lots précédents
#     (Baie Selro 686 → 723 → 2279 ; Pointeau ADN (2) 629 → 925 → 671).
#   - Cristaux Z : 35 versions « clé » du sac (ZCrystalKey 807–835, 927–932) fusionnées dans les Cristaux Z « tenus »
#     (ZCrystalHeld 776–794, 798–806, 836, 921–926) ; index clé rangé dans extra.alt_game_indices.
#   - doublons d'état : Necrosol (2) 945 → 989 (n-solarizer--merge) et Necroluna (2) 946 → 990 (n-lunarizer--merge),
#     comme déjà fait en sv et sw (alt_game_indices [945] / [946]).
#   - 676 index → 638 objets (38 doublons fusionnés : 1 Pointeau ADN + 35 Cristaux Z + 2 Necrosol/Necroluna).
#   - choix : Canne à Pêche (SM) (842) garde l'id PokeAPI 879 ; Cristal Z Althéo (947) garde son id PokeAPI propre 993
#     (ilimas-normalium-z), distinct de Normazélite 817.
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs internes PKHeX « (2) », « (G6-8) », « (SM) », « [Z] » retirés.
#   - item_game : game_id = 'usum', game_index = plus petit index PKHeX de l'objet, price = prix d'achat PokeAPI USUM si connu,
#     extra = {"pocket": …} (+ unreleased pour les 56 index Unreleased).
# Les 1 894 objets et 3 362 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9M = collections.Counter()

_SRC9M = CACHE / "pkhex-src" / "ItemStorage7USUM.cs"
_SRC9M_SM = CACHE / "pkhex-src" / "ItemStorage7SM.cs"
_TXT9M = _SRC9M.read_text(encoding="utf-8")
_TXT9M_SM = _SRC9M_SM.read_text(encoding="utf-8")
assert "using static PKHeX.Core.ItemStorage7SM;" in _TXT9M
_d_is7usum = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage7USUM.cs", "26.10.18", file_sha(_SRC9M))
_d_pkitems_9m = pkdoc("items")
_d_pknames_9m = pkdoc("item_names")
_d_pkprices_9m = pkdoc("item_prices")

def _list9m(name):
    for _t in (_TXT9M, _TXT9M_SM):
        _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _t, re.S)
        if _m:
            _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
            return [int(x) for x in re.findall(r"\b\d+\b", _body)]
    raise AssertionError(f"lot 9m: list {name} not found")

_POCKETS9M = ["General", "Key", "Machine", "Medicine", "Berry", "ZCrystalKey", "ZCrystalHeld", "Roto"]
_pocket9m = {}
for _p in _POCKETS9M:
    for _x in _list9m(_p):
        if _x == 0:
            continue
        assert _x not in _pocket9m, f"lot 9m: index {_x} in two pockets"
        _pocket9m[_x] = _p
_unrel9m = set(_list9m("Unreleased"))
assert len(_pocket9m) == 676, len(_pocket9m)
assert collections.Counter(_pocket9m.values()) == {"General": 335, "Key": 39, "Machine": 100, "Medicine": 54, "Berry": 67,
                                                   "ZCrystalKey": 35, "ZCrystalHeld": 35, "Roto": 11}, collections.Counter(_pocket9m.values())
assert len(_unrel9m) == 56 and _unrel9m <= set(_pocket9m), sorted(_unrel9m)
_ZK9M = sorted(i for i, p in _pocket9m.items() if p == "ZCrystalKey")
_ZH9M = sorted(i for i, p in _pocket9m.items() if p == "ZCrystalHeld")
assert _ZK9M == [*range(807, 836), *range(927, 933)] and _ZH9M == [*range(776, 795), *range(798, 807), 836, *range(921, 927)], (_ZK9M, _ZH9M)
assert 440 in _pocket9m and sorted(i for i, p in _pocket9m.items() if p == "Roto") == list(range(949, 960))

# index moderne → id PokeAPI (génération 7)
_idx7_9m = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "7":
        _idx7_9m[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9M = NMI["en"]["items"]

def _map9m(i):
    nm = _MODERN9M[i]
    c = sorted(set(_idx7_9m.get(i, [])))
    if len(c) == 1:
        return c[0]
    if len(c) > 1:
        for x in c:
            if nname(pk_item_names[x].get("en")) == nname(nm):
                return x
        return c[0]
    c = sorted(set(pk_item_by_name.get(nname(nm), [])))
    if not c:
        c = sorted(set(pk_item_by_name.get(nname(re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*$", "", nm)), [])))
    return c[0] if c else None

_ALIAS9M = {723: 2279, 925: 671}          # Baie Selro → 2279 ; Pointeau ADN (2) → 671
for _k, _h in zip(_ZK9M, _ZH9M):          # Cristal Z « clé » (sac) → Cristal Z « tenu »
    assert _MODERN9M[_k] == _MODERN9M[_h] + " [Z]", (_k, _h, _MODERN9M[_k], _MODERN9M[_h])
    _pk, _ph = _map9m(_k), _map9m(_h)
    assert pk_items[_pk]["identifier"].endswith("--bag") and pk_items[_ph]["identifier"].endswith("--held"), (_pk, _ph)
    assert pk_items[_pk]["identifier"][:-5] == pk_items[_ph]["identifier"][:-6], (_pk, _ph)
    _ALIAS9M[_pk] = _ph
_ALIAS9M[991] = 989          # Necrosol (2) → n-solarizer--merge (comme sv / sw)
_ALIAS9M[992] = 990          # Necroluna (2) → n-lunarizer--merge
assert _map9m(945) == 991 and _map9m(943) == 989 and _map9m(946) == 992 and _map9m(944) == 990

_groups9m = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9m = []
for _i in sorted(_pocket9m):
    _pid = _map9m(_i)
    if _pid is None:
        _unmapped9m.append(_i)
        continue
    _groups9m[_ALIAS9M.get(_pid, _pid)].append(_i)
assert _unmapped9m == [], _unmapped9m
assert len(_groups9m) == 638, len(_groups9m)
assert sum(len(v) - 1 for v in _groups9m.values()) == 38
assert sorted(_groups9m[671]) == [628, 629]
assert sorted(_groups9m[877]) == [835, 836], _groups9m[877]
assert sorted(_groups9m[817]) == [776, 807]
assert 2279 in _groups9m and _groups9m[2279] == [686]
assert _groups9m[879] == [842]
assert sorted(_groups9m[989]) == [943, 945] and sorted(_groups9m[990]) == [944, 946]
assert _groups9m[993] == [947] and _groups9m[417] == [440]
assert sorted(_groups9m[967]) == [921, 927], _groups9m[967]
assert not any(938 <= _p <= 966 or 973 <= _p <= 978 for _p in _groups9m), "lot 9m: Z bag ids must be merged"

_STATE9M = re.compile(r"\s*(?:\(2\)|\(G6-8\)|\(SM\)|\[Z\])\s*$")
def _nm9m(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9M.sub("", v) if v else None

_items9m = list(out["item"][1])
_have9m = {r[0] for r in _items9m}
_slugs9m = {r[1] for r in _items9m}
_before_items9m = {r[0]: tuple(r) for r in _items9m}
assert len(_have9m) == 1894, len(_have9m)

for _iid in sorted(_groups9m):
    if _iid in _have9m:
        P9M["items_existing"] += 1
        continue
    assert _iid < 10000, _iid
    _idxs = sorted(_groups9m[_iid])
    _i0 = _idxs[0]
    _slug = pk_items[_iid]["identifier"]
    _cat = pk_icat.get(pk_items[_iid]["category_id"])
    _obs = [("pkhex", d_nmi, nname(_nm9m("en", _i0)))]
    if pk_item_names[_iid].get("en"):
        _obs.append(("pokeapi", _d_pkitems_9m, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9m, f"lot 9m: slug clash {_iid} {_slug}"
    _slugs9m.add(_slug)
    _items9m.append([_iid, _slug, _cat, None])
    _have9m.add(_iid)
    P9M["items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9m(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9m, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9m: missing name {_iid} {_lang}"
        P9M["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9m, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9m[r[0]] for r in out["item"][1] if r[0] in _before_items9m)
assert P9M["items_existing"] == 608 and P9M["items_added_pokeapi"] == 30, dict(P9M)
assert len(out["item"][1]) == 1924, len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (usum)
_price9m = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "18" and _r["purchase_price"]:
        _price9m[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9M = {2279: 723}

_ig9m = list(out["item_game"][1])
_ig_before9m = [tuple(r) for r in _ig9m]
_seen9m = {(r[0], r[1]) for r in _ig9m}
assert len(_ig9m) == 3362, len(_ig9m)
for _iid in sorted(_groups9m):
    assert (_iid, "usum") not in _seen9m
    _idxs = sorted(_groups9m[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "usum")
    resolve("item_game", _rk, "*", [("pkhex", _d_is7usum, True)])
    _price = _price9m.get(_PRICE_ALIAS9M.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9m, _price)])
        P9M["price_known"] += 1
    _extra = {"pocket": _pocket9m[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9M["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9m for _i in _idxs):
        _extra["unreleased"] = True
        P9M["unreleased"] += 1
    _ig9m.append([_iid, "usum", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9m.add((_iid, "usum"))
    P9M["item_game_usum_added"] += 1
assert [tuple(r) for r in _ig9m[:3362]] == _ig_before9m
_ig9m.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9m)

print("phase9m", json.dumps(dict(sorted(P9M.items())), ensure_ascii=False))
