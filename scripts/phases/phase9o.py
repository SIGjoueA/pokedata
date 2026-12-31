# Lot 9o — chantier « objets jeu par jeu », lot #7 : tous les objets du sac de Pokémon Rubis Oméga / Saphir Alpha (oras).
# Modèle : lot 9n (X / Y). Seul oras est traité.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9n.
# Sources :
#   - PKHeX (rang 1) : ItemStorage6AO.cs (PKHeX.Core 26.10.18), poches General, Key, Machine, Medicine ;
#     Berry et Unreleased sont repris de ItemStorage6XY.cs (using static).
#     580 entrées, 579 index distincts (Pretty Feather 571 figure dans General et dans Medicine : poche General retenue,
#     comme en sm / usum / xy) ; liste Unreleased = 35 index.
#     Les objets clé commentés « Illegal » (716, 717, 723, 745–750, 766) ne sont pas dans le sac.
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 6 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 16 = Rubis Oméga / Saphir Alpha, prix d'achat).
# Règles (identiques aux lots 9k / 9m / 9n) :
#   - index → id PokeAPI par item_game_indices (gén. 6), sinon par nom anglais ; alias canoniques des lots précédents
#     (Baie Selro 686 → 723 → 2279 ; Pointeau ADN (2) 629 → 925 → 671).
#   - nouvelle fusion : Météorite (2), (3), (4) 751 / 771 / 772 → 935 / 936 / 937 (meteorite--2/--3/--4)
#     → 537 (meteorite, Météorite (1) 729). Ce sont quatre états successifs de la même météorite dans l'aventure ;
#     index 751, 771, 772 rangés dans extra.alt_game_indices. Éclat Météorite 774 → 815 reste distinct.
#   - 579 index → 575 objets (4 doublons fusionnés : Pointeau ADN (2) + 3 Météorites).
#   - choix : Clé du Hangar (OR/AS) 734 est ambigu dans item_game_indices (920 storage-key--galactic-warehouse,
#     932 storage-key--sea-mauville) → 932, la clé propre à OR/AS. Passe Bateau (OR/AS) 736 garde son id propre 933.
#     Costume Live 739 → 780 (contest-costume--jacket) et Costume Live (2) / Robe Live 740 → 934
#     (contest-costume--dress) restent distincts : deux tenues différentes, aux noms différents dans les autres langues.
#   - flûtes 65–67 : poche Medicine, comme indiqué par ItemStorage6AO (General en xy).
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs internes PKHeX « (1) » à « (4) »,
#     « (G6-8) » et « (OR/AS) » retirés.
#   - item_game : game_id = 'oras', game_index = plus petit index PKHeX de l'objet, price = prix d'achat PokeAPI ORAS si connu,
#     extra = {"pocket": …} (+ unreleased pour les 35 index Unreleased).
# Les 1 952 objets et 4 540 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9O = collections.Counter()

_SRC9O = CACHE / "pkhex-src" / "ItemStorage6AO.cs"
_SRC9O_XY = CACHE / "pkhex-src" / "ItemStorage6XY.cs"
_TXT9O = _SRC9O.read_text(encoding="utf-8")
_TXT9O_XY = _SRC9O_XY.read_text(encoding="utf-8")
assert "using static PKHeX.Core.ItemStorage6XY;" in _TXT9O
_d_is6ao = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage6AO.cs", "26.10.18", file_sha(_SRC9O))
_d_pkitems_9o = pkdoc("items")
_d_pknames_9o = pkdoc("item_names")
_d_pkprices_9o = pkdoc("item_prices")

def _list9o(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9O_XY if name in ("Berry", "Unreleased") else _TXT9O, re.S)
    if _m:
        _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
        return [int(x) for x in re.findall(r"\b\d+\b", _body)]
    raise AssertionError(f"lot 9o: list {name} not found")

_POCKETS9O = ["General", "Key", "Machine", "Medicine", "Berry"]
_pocket9o = {}
_entries9o = 0
for _p in _POCKETS9O:
    for _x in _list9o(_p):
        if _x == 0:
            continue
        _entries9o += 1
        if _x in _pocket9o:
            assert (_x, _pocket9o[_x], _p) == (571, "General", "Medicine"), f"lot 9o: index {_x} in two pockets"
            continue
        _pocket9o[_x] = _p
_unrel9o = set(_list9o("Unreleased"))
assert _entries9o == 580, _entries9o
assert len(_pocket9o) == 579, len(_pocket9o)
assert collections.Counter(_pocket9o.values()) == {"General": 305, "Key": 47, "Machine": 107, "Medicine": 53, "Berry": 67}, \
    collections.Counter(_pocket9o.values())
assert len(_unrel9o) == 35 and _unrel9o <= set(_pocket9o), sorted(_unrel9o)
assert sorted(_unrel9o) == [5, 16, *range(492, 501), *range(548, 564), 576, 584, 585, *range(587, 591), 715], sorted(_unrel9o)
assert all(_i not in _pocket9o for _i in (716, 717, 723, 745, 746, 747, 748, 749, 750, 766))

# index moderne → id PokeAPI (génération 6)
_idx6_9o = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "6":
        _idx6_9o[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9O = NMI["en"]["items"]

def _map9o(i):
    nm = _MODERN9O[i]
    if i == 734:
        # Clé du Hangar (OR/AS) : la clé de Lavandia Sea, pas celle de la Team Galaxie
        assert sorted(set(_idx6_9o[i])) == [920, 932]
        return 932
    c = sorted(set(_idx6_9o.get(i, [])))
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

_ALIAS9O = {723: 2279, 925: 671}          # Baie Selro → 2279 ; Pointeau ADN (2) → 671
for _a in (935, 936, 937):
    _ALIAS9O[_a] = 537       # Météorite (2) / (3) / (4) → Météorite (537)
assert [_map9o(_i) for _i in (729, 751, 771, 772, 774)] == [537, 935, 936, 937, 815]
assert _map9o(739) == 780 and _map9o(740) == 934 and _map9o(736) == 933
assert _map9o(629) == 925 and _map9o(628) == 671 and _map9o(686) == 723

_groups9o = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9o = []
for _i in sorted(_pocket9o):
    _pid = _map9o(_i)
    if _pid is None:
        _unmapped9o.append(_i)
        continue
    _groups9o[_ALIAS9O.get(_pid, _pid)].append(_i)
assert _unmapped9o == [], _unmapped9o
assert len(_groups9o) == 575, len(_groups9o)
assert sum(len(v) - 1 for v in _groups9o.values()) == 4
assert sorted(_groups9o[671]) == [628, 629]
assert sorted(_groups9o[537]) == [729, 751, 771, 772], _groups9o[537]
assert 2279 in _groups9o and _groups9o[2279] == [686]
assert not any(_p in _groups9o for _p in (723, 925, 935, 936, 937)), "lot 9o: state duplicates must be merged"

_STATE9O = re.compile(r"\s*(?:\([1-4]\)|\(G6-8\)|\(OR/AS\))\s*$")
def _nm9o(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9O.sub("", v) if v else None

_items9o = list(out["item"][1])
_have9o = {r[0] for r in _items9o}
_slugs9o = {r[1] for r in _items9o}
_before_items9o = {r[0]: tuple(r) for r in _items9o}
assert len(_have9o) == 1952, len(_have9o)

for _iid in sorted(_groups9o):
    if _iid in _have9o:
        P9O["items_existing"] += 1
        continue
    assert _iid < 10000, _iid
    _idxs = sorted(_groups9o[_iid])
    _i0 = _idxs[0]
    _slug = pk_items[_iid]["identifier"]
    _cat = pk_icat.get(pk_items[_iid]["category_id"])
    _obs = [("pkhex", d_nmi, nname(_nm9o("en", _i0)))]
    if pk_item_names[_iid].get("en"):
        _obs.append(("pokeapi", _d_pkitems_9o, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9o, f"lot 9o: slug clash {_iid} {_slug}"
    _slugs9o.add(_slug)
    _items9o.append([_iid, _slug, _cat, None])
    _have9o.add(_iid)
    P9O["items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9o(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9o, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9o: missing name {_iid} {_lang}"
        P9O["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9o, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9o[r[0]] for r in out["item"][1] if r[0] in _before_items9o)
assert P9O["items_existing"] + P9O["items_added_pokeapi"] == 575, dict(P9O)
assert len(out["item"][1]) == 1952 + P9O["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (oras)
_price9o = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "16" and _r["purchase_price"]:
        _price9o[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9O = {2279: 723}

_ig9o = list(out["item_game"][1])
_ig_before9o = [tuple(r) for r in _ig9o]
_seen9o = {(r[0], r[1]) for r in _ig9o}
assert len(_ig9o) == 4540, len(_ig9o)
for _iid in sorted(_groups9o):
    assert (_iid, "oras") not in _seen9o
    _idxs = sorted(_groups9o[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "oras")
    resolve("item_game", _rk, "*", [("pkhex", _d_is6ao, True)])
    _price = _price9o.get(_PRICE_ALIAS9O.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9o, _price)])
        P9O["price_known"] += 1
    _extra = {"pocket": _pocket9o[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9O["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9o for _i in _idxs):
        _extra["unreleased"] = True
        P9O["unreleased"] += 1
    _ig9o.append([_iid, "oras", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9o.add((_iid, "oras"))
    P9O["item_game_oras_added"] += 1
assert [tuple(r) for r in _ig9o[:4540]] == _ig_before9o
_ig9o.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9o)

print("phase9o", json.dumps(dict(sorted(P9O.items())), ensure_ascii=False))
