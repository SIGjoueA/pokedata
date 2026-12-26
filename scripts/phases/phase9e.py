# Lot 9e — chantier « objets jeu par jeu », lot #2 : tous les objets du sac de Légendes Pokémon : Z-A (za, DLC Méga-Dimension inclus non séparé).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9d.
# Sources :
#   - PKHeX (rang 1) : ItemStorage9ZA.cs (PKHeX.Core 26.10.18), 8 poches Medicine, Balls, Other, Treasure, Key, Berry, TM,
#     MegaStones = 535 index ; liste Unreleased = [16] (Cherish Ball, signalé dans extra.unreleased).
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 9 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 30 = legends-za, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 9), sinon par nom anglais ; mêmes alias canoniques que le lot 8v
#     (Baie Selro 723 → 2279).
#   - doublons d'état hors PokeAPI fusionnés sur l'objet canonique (plus petit index PKHeX, les autres dans
#     extra.alt_game_indices) : Cherished Ring (-) 2612 → 2596, et les 5 Canari Plush niveaux (2)/(3) → niveau (1)
#     (Red 2621/2622 → 2620, Gold 2624/2625 → 2623, Pink 2627/2628 → 2626, Green 2630/2631 → 2629, Blue 2633/2634 → 2632).
#     535 index → 524 objets (459 ids PokeAPI : 437 existants + 22 nouveaux ; 65 objets hors PokeAPI).
#   - objets hors PokeAPI : id = 10000 + index PKHeX moderne (aucune collision avec les 93 objets hors PokeAPI de SV,
#     ids PokeAPI ≤ 2279) ; slug kebab-case du nom anglais nettoyé ; catégorie dérivée de la poche
#     (Medicine → medicine, Berry → hyper-berries, Key → event-items, Other → other).
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; les marqueurs internes PKHeX « (1) » / « (2) » /
#     « (3) » / « (-) » / « (ZA) » (Canari Plush, Cherished Ring, Seed of Mastery, Dirty Scarf FR) sont retirés.
#   - item_game : game_id = 'za' (DLC Méga-Dimension inclus non séparé, même règle que sv au lot 8v), game_index = index
#     PKHeX ZA (le plus petit en cas de doublon d'état), price = prix d'achat PokeAPI legends-za si connu sinon NULL,
#     extra = {"pocket": …}.
# Les 1 226 objets et 1 276 lignes item_game (champions + sv) existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9E = collections.Counter()
_SRC9E = CACHE / "pkhex-src" / "ItemStorage9ZA.cs"
_TXT9E = _SRC9E.read_text(encoding="utf-8")
_d_is9za = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage9ZA.cs", "26.10.18", file_sha(_SRC9E))
_d_pkitems_9e = pkdoc("items")
_d_pknames_9e = pkdoc("item_names")
_d_pkprices_9e = pkdoc("item_prices")

_POCKETS9E = ["Medicine", "Balls", "Other", "Treasure", "Key", "Berry", "TM", "MegaStones"]
_pocket9e = {}
for _p in _POCKETS9E:
    _m = re.search(r"ReadOnlySpan<ushort>\s+" + _p + r"\s*=>[^\[]*\[(.*?)\]\s*;", _TXT9E, re.S)
    assert _m, f"lot 9e: pocket {_p} not found"
    _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
    for _x in re.findall(r"\b\d+\b", _body):
        _pocket9e.setdefault(int(_x), _p)
_pocket9e.pop(0, None)
_m_unrel9e = re.search(r"ReadOnlySpan<ushort>\s+Unreleased\s*=>[^\[]*\[(.*?)\]\s*;", _TXT9E, re.S)
assert _m_unrel9e, "lot 9e: Unreleased not found"
_body_unrel9e = "\n".join(re.sub(r"//.*$", "", l) for l in _m_unrel9e.group(1).splitlines())
_unrel9e = {int(x) for x in re.findall(r"\b\d+\b", _body_unrel9e)}
assert len(_pocket9e) == 535, len(_pocket9e)
assert _unrel9e == {16}, sorted(_unrel9e)

# index moderne → id PokeAPI (génération 9)
_idx9_9e = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "9":
        _idx9_9e[int(_r["game_index"])].append(int(_r["item_id"]))
_ALIAS9E = {723: 2279, 925: 671, 991: 989, 992: 990, 1641: 1658, 1642: 1658}
# doublons d'état hors PokeAPI (index PKHeX → index PKHeX canonique)
_STATE_MERGE9E = {
    2612: 2596,                          # Cherished Ring (-) → Cherished Ring
    2621: 2620, 2622: 2620,              # Red Canari Plush (2)/(3) → (1)
    2624: 2623, 2625: 2623,              # Gold Canari Plush (2)/(3) → (1)
    2627: 2626, 2628: 2626,              # Pink Canari Plush (2)/(3) → (1)
    2630: 2629, 2631: 2629,              # Green Canari Plush (2)/(3) → (1)
    2633: 2632, 2634: 2632,              # Blue Canari Plush (2)/(3) → (1)
}
_MODERN9E = NMI["en"]["items"]

def _map9e(i):
    nm = _MODERN9E[i]
    c = sorted(set(_idx9_9e.get(i, [])))
    if len(c) == 1:
        return c[0]
    if len(c) > 1:
        for x in c:
            if nname(pk_item_names[x].get("en")) == nname(nm):
                return x
        return c[0]
    c = sorted(set(pk_item_by_name.get(nname(nm), [])))
    if not c:
        c = sorted(set(pk_item_by_name.get(nname(re.sub(r"\s*\(.*\)\s*$", "", nm)), [])))
    return c[0] if c else None

_groups9e = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9e = []
for _i in sorted(_pocket9e):
    _pid = _map9e(_i)
    if _pid is None:
        _unmapped9e.append(_i)
        _canon_i = _STATE_MERGE9E.get(_i, _i)
        _groups9e[10000 + _canon_i].append(_i)
    else:
        _groups9e[_ALIAS9E.get(_pid, _pid)].append(_i)
assert len(_unmapped9e) == 76, len(_unmapped9e)
assert len(_groups9e) == 524, len(_groups9e)
assert sum(1 for k in _groups9e if k < 10000) == 459
assert sum(1 for k in _groups9e if k >= 10000) == 65

_STATE9E = re.compile(r"\s*(?:\([123-]\)|\(ZA\))\s*$")
def _nm9e(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9E.sub("", v) if v else None

def _slug9e(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9E = {
    "Medicine": "medicine",
    "Berry": "hyper-berries",
    "Key": "event-items",
    "Other": "other",
}

_items9e = list(out["item"][1])
_have9e = {r[0] for r in _items9e}
_slugs9e = {r[1] for r in _items9e}
_before_items9e = {r[0]: tuple(r) for r in _items9e}
assert len(_have9e) == 1226, len(_have9e)

for _iid in sorted(_groups9e):
    if _iid in _have9e:
        P9E["items_existing"] += 1
        continue
    _idxs = sorted(_groups9e[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9e(_nm9e("en", _i0))
        _cat = _POCKET_CAT9E[_pocket9e[_i0]]
        _obs = [("pkhex", d_nmi, nname(_nm9e("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", d_nmi, nname(_nm9e("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9e, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9e, f"lot 9e: slug clash {_iid} {_slug}"
    _slugs9e.add(_slug)
    _items9e.append([_iid, _slug, _cat, None])
    _have9e.add(_iid)
    P9E["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9e(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9e, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9e: missing name {_iid} {_lang}"
        P9E["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9e, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9e[r[0]] for r in out["item"][1] if r[0] in _before_items9e)
assert len(out["item"][1]) == 1313, len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (za)
_price9e = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "30" and _r["purchase_price"]:
        _price9e[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9E = {2279: 723}

_ig9e = list(out["item_game"][1])
_ig_before9e = [tuple(r) for r in _ig9e]
_seen9e = {(r[0], r[1]) for r in _ig9e}
assert len(_ig9e) == 1276, len(_ig9e)
for _iid in sorted(_groups9e):
    assert (_iid, "za") not in _seen9e
    _idxs = sorted(_groups9e[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "za")
    resolve("item_game", _rk, "*", [("pkhex", _d_is9za, True)])
    _price = _price9e.get(_PRICE_ALIAS9E.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9e, _price)])
        P9E["price_known"] += 1
    _extra = {"pocket": _pocket9e[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9E["state_duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9e for _i in _idxs):
        _extra["unreleased"] = True
        P9E["unreleased"] += 1
    _ig9e.append([_iid, "za", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9e.add((_iid, "za"))
    P9E["item_game_za_added"] += 1
assert [tuple(r) for r in _ig9e[:1276]] == _ig_before9e
_ig9e.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9e)

print("phase9e", json.dumps(dict(sorted(P9E.items())), ensure_ascii=False))
