# Lot 9k — chantier « objets jeu par jeu », lot #4 : tous les objets du sac de Pokémon Soleil / Lune (sm).
# Ultra-Soleil / Ultra-Lune (usum) est un lot à part et n'est pas traité ici.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9i.
# Sources :
#   - PKHeX (rang 1) : ItemStorage7SM.cs (PKHeX.Core 26.10.18), poches General, Key, Machine, Medicine, Berry, ZCrystalKey,
#     ZCrystalHeld = 636 index ; liste Unreleased = 56 index.
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 7 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 17 = Soleil / Lune, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 7), sinon par nom anglais ; alias canoniques des lots précédents
#     (Baie Selro 686 → 723 → 2279 ; Pointeau ADN (2) 629 → 925 → 671).
#   - Cristaux Z : chaque Cristal Z existe en version « objet tenu » (ZCrystalHeld 776–794, 798–806, 836, ids PokeAPI
#     --held) et en version « clé » du sac (ZCrystalKey 807–835, ids PokeAPI --bag). Comme prévu par plan-objets.md
#     (« Cristaux Z « sac » → Cristaux Z « tenus » »), la version clé est fusionnée dans l'objet PokeAPI --held
#     correspondant (appariement par GetCrystalHeld / GetCrystalKey de PKHeX, même position dans les deux listes) et
#     son index est rangé dans extra.alt_game_indices. 636 index → 606 objets (30 doublons fusionnés : 1 Pointeau ADN + 29 Cristaux Z).
#   - choix : Canne à Pêche (SM) (842) garde son id PokeAPI 879 (fishing-rod), seul id PokeAPI de canne pour SM
#     (1142 fishing-rod--galar est propre à SWSH) ; même logique que le lot 9i (ids propres au jeu conservés).
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; les marqueurs internes PKHeX « (2) » (629),
#     « (G6-8) » (694), « (SM) » (842) et « [Z] » (807–835) sont retirés.
#   - item_game : game_id = 'sm', game_index = plus petit index PKHeX SM de l'objet (les autres dans extra.alt_game_indices),
#     price = prix d'achat PokeAPI SM si connu sinon NULL, extra = {"pocket": …} (+ unreleased pour les 56 index Unreleased).
# Les 1 804 objets et 2 756 lignes item_game (champions + sv + za + sw) existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9K = collections.Counter()
_SRC9K = CACHE / "pkhex-src" / "ItemStorage7SM.cs"
_TXT9K = _SRC9K.read_text(encoding="utf-8")
_d_is7sm = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage7SM.cs", "26.10.18", file_sha(_SRC9K))
_d_pkitems_9k = pkdoc("items")
_d_pknames_9k = pkdoc("item_names")
_d_pkprices_9k = pkdoc("item_prices")

def _list9k(name):
    _m = re.search(r"ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9K, re.S)
    assert _m, f"lot 9k: list {name} not found"
    _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
    return [int(x) for x in re.findall(r"\b\d+\b", _body)]

_POCKETS9K = ["General", "Key", "Machine", "Medicine", "Berry", "ZCrystalKey", "ZCrystalHeld"]
_pocket9k = {}
for _p in _POCKETS9K:
    for _x in _list9k(_p):
        if _x == 0:
            continue
        assert _x not in _pocket9k, f"lot 9k: index {_x} in two pockets"
        _pocket9k[_x] = _p
_unrel9k = set(_list9k("Unreleased"))
assert len(_pocket9k) == 636, len(_pocket9k)
assert collections.Counter(_pocket9k.values()) == {"General": 335, "Key": 22, "Machine": 100, "Medicine": 54, "Berry": 67,
                                                   "ZCrystalKey": 29, "ZCrystalHeld": 29}, collections.Counter(_pocket9k.values())
assert len(_unrel9k) == 56 and _unrel9k <= set(_pocket9k), sorted(_unrel9k)
_ZK9K = sorted(i for i, p in _pocket9k.items() if p == "ZCrystalKey")
_ZH9K = sorted(i for i, p in _pocket9k.items() if p == "ZCrystalHeld")
assert _ZK9K == list(range(807, 836)) and _ZH9K == [*range(776, 795), *range(798, 807), 836], (_ZK9K, _ZH9K)
# objets propres à USUM (Ultra-Balls de couleur / pétales, Cristaux Z de Solgaleo, Lunala, Necrozma, Mimiqui, Lougaroc, Tokopiyon…)
assert not (set(range(921, 960)) & set(_pocket9k)) and 440 not in _pocket9k

# index moderne → id PokeAPI (génération 7)
_idx7_9k = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "7":
        _idx7_9k[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9K = NMI["en"]["items"]

def _map9k(i):
    nm = _MODERN9K[i]
    c = sorted(set(_idx7_9k.get(i, [])))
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

_ALIAS9K = {723: 2279, 925: 671}          # Baie Selro → 2279 ; Pointeau ADN (2) → 671
for _k, _h in zip(_ZK9K, _ZH9K):          # Cristal Z « clé » (sac) → Cristal Z « tenu »
    assert _MODERN9K[_k] == _MODERN9K[_h] + " [Z]", (_k, _h, _MODERN9K[_k], _MODERN9K[_h])
    _pk, _ph = _map9k(_k), _map9k(_h)
    assert pk_items[_pk]["identifier"].endswith("--bag") and pk_items[_ph]["identifier"].endswith("--held"), (_pk, _ph)
    assert pk_items[_pk]["identifier"][:-5] == pk_items[_ph]["identifier"][:-6], (_pk, _ph)
    _ALIAS9K[_pk] = _ph

_groups9k = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9k = []
for _i in sorted(_pocket9k):
    _pid = _map9k(_i)
    if _pid is None:
        _unmapped9k.append(_i)
        continue
    _groups9k[_ALIAS9K.get(_pid, _pid)].append(_i)
assert _unmapped9k == [], _unmapped9k
assert len(_groups9k) == 606, len(_groups9k)
assert sum(len(v) - 1 for v in _groups9k.values()) == 30
assert sorted(_groups9k[671]) == [628, 629]
assert sorted(_groups9k[877]) == [835, 836], _groups9k[877]
assert sorted(_groups9k[817]) == [776, 807]
assert 2279 in _groups9k and _groups9k[2279] == [686]
assert _groups9k[879] == [842]
assert not any(938 <= _p <= 966 for _p in _groups9k), "lot 9k: Z bag ids must be merged"

_STATE9K = re.compile(r"\s*(?:\(2\)|\(G6-8\)|\(SM\)|\[Z\])\s*$")
def _nm9k(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9K.sub("", v) if v else None

_items9k = list(out["item"][1])
_have9k = {r[0] for r in _items9k}
_slugs9k = {r[1] for r in _items9k}
_before_items9k = {r[0]: tuple(r) for r in _items9k}
assert len(_have9k) == 1804, len(_have9k)

for _iid in sorted(_groups9k):
    if _iid in _have9k:
        P9K["items_existing"] += 1
        continue
    assert _iid < 10000, _iid
    _idxs = sorted(_groups9k[_iid])
    _i0 = _idxs[0]
    _slug = pk_items[_iid]["identifier"]
    _cat = pk_icat.get(pk_items[_iid]["category_id"])
    _obs = [("pkhex", d_nmi, nname(_nm9k("en", _i0)))]
    if pk_item_names[_iid].get("en"):
        _obs.append(("pokeapi", _d_pkitems_9k, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9k, f"lot 9k: slug clash {_iid} {_slug}"
    _slugs9k.add(_slug)
    _items9k.append([_iid, _slug, _cat, None])
    _have9k.add(_iid)
    P9K["items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9k(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9k, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9k: missing name {_iid} {_lang}"
        P9K["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9k, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9k[r[0]] for r in out["item"][1] if r[0] in _before_items9k)
assert P9K["items_existing"] == 516 and P9K["items_added_pokeapi"] == 90, dict(P9K)
assert len(out["item"][1]) == 1894, len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (sm)
_price9k = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "17" and _r["purchase_price"]:
        _price9k[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9K = {2279: 723}

_ig9k = list(out["item_game"][1])
_ig_before9k = [tuple(r) for r in _ig9k]
_seen9k = {(r[0], r[1]) for r in _ig9k}
assert len(_ig9k) == 2756, len(_ig9k)
for _iid in sorted(_groups9k):
    assert (_iid, "sm") not in _seen9k
    _idxs = sorted(_groups9k[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "sm")
    resolve("item_game", _rk, "*", [("pkhex", _d_is7sm, True)])
    _price = _price9k.get(_PRICE_ALIAS9K.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9k, _price)])
        P9K["price_known"] += 1
    _extra = {"pocket": _pocket9k[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9K["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9k for _i in _idxs):
        _extra["unreleased"] = True
        P9K["unreleased"] += 1
    _ig9k.append([_iid, "sm", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9k.add((_iid, "sm"))
    P9K["item_game_sm_added"] += 1
assert [tuple(r) for r in _ig9k[:2756]] == _ig_before9k
_ig9k.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9k)

print("phase9k", json.dumps(dict(sorted(P9K.items())), ensure_ascii=False))
