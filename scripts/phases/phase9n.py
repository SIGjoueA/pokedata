# Lot 9n — chantier « objets jeu par jeu », lot #6 : tous les objets du sac de Pokémon X / Y (xy).
# Rubis Oméga / Saphir Alpha (oras) est un lot à part et n'est pas traité ici (accord séparé requis).
# Modèle : lot 9m (Ultra-Soleil / Ultra-Lune).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9m.
# Sources :
#   - PKHeX (rang 1) : ItemStorage6XY.cs (PKHeX.Core 26.10.18), poches General, Key, Machine, Medicine, Berry.
#     544 entrées, 543 index distincts (Pretty Feather 571 figure dans General et dans Medicine : poche General retenue,
#     comme en sm / usum) ; liste Unreleased = 35 index. Les objets clé commentés « Illegal » (706, 707, 716, 717) ne sont pas dans le sac.
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 6 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 15 = X / Y, prix d'achat).
# Règles (identiques aux lots 9k / 9m) :
#   - index → id PokeAPI par item_game_indices (gén. 6), sinon par nom anglais ; alias canoniques des lots précédents
#     (Baie Selro 686 → 723 → 2279 ; Pointeau ADN (2) 629 → 925 → 671).
#   - doublons d'état propres à X / Y : Bicyclette (2) 713 → 929 (bike--yellow) → 919 (bike--green, Bicyclette 450) ;
#     Holokit (2) 714 → 930 (holo-caster--red) → 734 (holo-caster, Holokit 641) ; index (2) rangé dans extra.alt_game_indices.
#   - 543 index → 540 objets (3 doublons fusionnés : Pointeau ADN (2), Bicyclette (2), Holokit (2)).
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs internes PKHeX « (2) » et « (G6-8) » retirés.
#   - item_game : game_id = 'xy', game_index = plus petit index PKHeX de l'objet, price = prix d'achat PokeAPI X / Y si connu,
#     extra = {"pocket": …} (+ unreleased pour les 35 index Unreleased).
# Les 1 924 objets et 4 000 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9N = collections.Counter()

_SRC9N = CACHE / "pkhex-src" / "ItemStorage6XY.cs"
_TXT9N = _SRC9N.read_text(encoding="utf-8")
_d_is6xy = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage6XY.cs", "26.10.18", file_sha(_SRC9N))
_d_pkitems_9n = pkdoc("items")
_d_pknames_9n = pkdoc("item_names")
_d_pkprices_9n = pkdoc("item_prices")

def _list9n(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9N, re.S)
    if _m:
        _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
        return [int(x) for x in re.findall(r"\b\d+\b", _body)]
    raise AssertionError(f"lot 9n: list {name} not found")

_POCKETS9N = ["General", "Key", "Machine", "Medicine", "Berry"]
_pocket9n = {}
_entries9n = 0
for _p in _POCKETS9N:
    for _x in _list9n(_p):
        if _x == 0:
            continue
        _entries9n += 1
        if _x in _pocket9n:
            assert (_x, _pocket9n[_x], _p) == (571, "General", "Medicine"), f"lot 9n: index {_x} in two pockets"
            continue
        _pocket9n[_x] = _p
_unrel9n = set(_list9n("Unreleased"))
assert _entries9n == 544, _entries9n
assert len(_pocket9n) == 543, len(_pocket9n)
assert collections.Counter(_pocket9n.values()) == {"General": 289, "Key": 32, "Machine": 105, "Medicine": 50, "Berry": 67}, \
    collections.Counter(_pocket9n.values())
assert len(_unrel9n) == 35 and _unrel9n <= set(_pocket9n), sorted(_unrel9n)
assert sorted(_unrel9n) == [5, 16, *range(492, 501), *range(548, 564), 576, 584, 585, *range(587, 591), 715], sorted(_unrel9n)
assert all(_i not in _pocket9n for _i in (706, 707, 716, 717))

# index moderne → id PokeAPI (génération 6)
_idx6_9n = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "6":
        _idx6_9n[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9N = NMI["en"]["items"]

def _map9n(i):
    nm = _MODERN9N[i]
    c = sorted(set(_idx6_9n.get(i, [])))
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

_ALIAS9N = {723: 2279, 925: 671}          # Baie Selro → 2279 ; Pointeau ADN (2) → 671
_ALIAS9N[929] = 919          # Bicyclette (2) (713, bike--yellow) → bike--green (Bicyclette 450)
_ALIAS9N[930] = 734          # Holokit (2) (714, holo-caster--red) → holo-caster (Holokit 641)
assert _map9n(713) == 929 and _map9n(450) == 919 and _map9n(714) == 930 and _map9n(641) == 734
assert _map9n(629) == 925 and _map9n(628) == 671 and _map9n(686) == 723

_groups9n = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9n = []
for _i in sorted(_pocket9n):
    _pid = _map9n(_i)
    if _pid is None:
        _unmapped9n.append(_i)
        continue
    _groups9n[_ALIAS9N.get(_pid, _pid)].append(_i)
assert _unmapped9n == [], _unmapped9n
assert len(_groups9n) == 540, len(_groups9n)
assert sum(len(v) - 1 for v in _groups9n.values()) == 3
assert sorted(_groups9n[671]) == [628, 629]
assert sorted(_groups9n[919]) == [450, 713], _groups9n[919]
assert sorted(_groups9n[734]) == [641, 714], _groups9n[734]
assert 2279 in _groups9n and _groups9n[2279] == [686]
assert not any(_p in _groups9n for _p in (723, 925, 929, 930)), "lot 9n: state duplicates must be merged"

_STATE9N = re.compile(r"\s*(?:\(2\)|\(G6-8\))\s*$")
def _nm9n(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9N.sub("", v) if v else None

_items9n = list(out["item"][1])
_have9n = {r[0] for r in _items9n}
_slugs9n = {r[1] for r in _items9n}
_before_items9n = {r[0]: tuple(r) for r in _items9n}
assert len(_have9n) == 1924, len(_have9n)

for _iid in sorted(_groups9n):
    if _iid in _have9n:
        P9N["items_existing"] += 1
        continue
    assert _iid < 10000, _iid
    _idxs = sorted(_groups9n[_iid])
    _i0 = _idxs[0]
    _slug = pk_items[_iid]["identifier"]
    _cat = pk_icat.get(pk_items[_iid]["category_id"])
    _obs = [("pkhex", d_nmi, nname(_nm9n("en", _i0)))]
    if pk_item_names[_iid].get("en"):
        _obs.append(("pokeapi", _d_pkitems_9n, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9n, f"lot 9n: slug clash {_iid} {_slug}"
    _slugs9n.add(_slug)
    _items9n.append([_iid, _slug, _cat, None])
    _have9n.add(_iid)
    P9N["items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9n(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9n, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9n: missing name {_iid} {_lang}"
        P9N["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9n, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9n[r[0]] for r in out["item"][1] if r[0] in _before_items9n)
assert P9N["items_existing"] + P9N["items_added_pokeapi"] == 540, dict(P9N)
assert len(out["item"][1]) == 1924 + P9N["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (xy)
_price9n = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "15" and _r["purchase_price"]:
        _price9n[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9N = {2279: 723}

_ig9n = list(out["item_game"][1])
_ig_before9n = [tuple(r) for r in _ig9n]
_seen9n = {(r[0], r[1]) for r in _ig9n}
assert len(_ig9n) == 4000, len(_ig9n)
for _iid in sorted(_groups9n):
    assert (_iid, "xy") not in _seen9n
    _idxs = sorted(_groups9n[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "xy")
    resolve("item_game", _rk, "*", [("pkhex", _d_is6xy, True)])
    _price = _price9n.get(_PRICE_ALIAS9N.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9n, _price)])
        P9N["price_known"] += 1
    _extra = {"pocket": _pocket9n[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9N["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9n for _i in _idxs):
        _extra["unreleased"] = True
        P9N["unreleased"] += 1
    _ig9n.append([_iid, "xy", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9n.add((_iid, "xy"))
    P9N["item_game_xy_added"] += 1
assert [tuple(r) for r in _ig9n[:4000]] == _ig_before9n
_ig9n.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9n)

print("phase9n", json.dumps(dict(sorted(P9N.items())), ensure_ascii=False))
