# Lot 9i — chantier « objets jeu par jeu », lot #3 : tous les objets du sac de Pokémon Épée / Bouclier (sw, DLC L'île solitaire de l'Armure
# et Les terres enneigées de la Couronne inclus non séparés).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9g.
# Sources :
#   - PKHeX (rang 1) : ItemStorage8SWSH.cs (PKHeX.Core 26.10.18), 9 poches General, Balls, Battle, Key, MachineRecord, Medicine,
#     Berry, Ingredients, Treasure = 964 index ; liste Unreleased = 18 index (16, 298–313, 500) ; Cristaux Dynamax 1279–1578 dont
#     seuls 1279–1290 sont obtenables (IsDynamaxCrystalAvailable, DMAX_LEGAL_END = 1290) : 1291–1578 (288) signalés
#     extra.unreleased = true, comme les 18 index Unreleased.
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 8 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 20 = Épée / Bouclier, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 8), sinon par nom anglais ; mêmes alias canoniques que le lot 8v
#     (Baie Selro 723 → 2279 ; Pointeau ADN 925 → 671 ; Necrosol / Necroluna 991 / 992 → 989 / 990 ; Rênes de l'Unité
#     1641 / 1642 → 1658). Les 964 index ont tous un id PokeAPI : aucun objet ≥ 10000.
#   - doublons d'état fusionnés sur l'objet canonique (plus petit index PKHeX, les autres dans extra.alt_game_indices) :
#     Pointeau ADN (2) 629 → 671, Necrosol (2) 945 → 989, Necroluna (2) 946 → 990, Rênes de l'Unité (1)/(2)/(3)
#     1590/1591/1607 → 1658 (game_index 1590), Moticyclette (2)/(3)/(4) 1266/1585/1586 → 1081 (PokeAPI 1143).
#     964 index → 956 objets (465 item existants + 491 nouveaux item PokeAPI).
#   - choix : Boîte Pokémon (2) (1075) et Canne à Pêche (SW/SH) (1080) gardent leurs ids PokeAPI propres à SWSH, 1139
#     (pokemon-box-link) et 1142 (fishing-rod--galar) ; la fusion de variants.json (1075 → 1007, 1080 → 879) n'est pas appliquée,
#     comme aux lots 8v et 9e.
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; les marqueurs internes PKHeX « (1) » à « (4) »,
#     « (SW/SH) » (1080) et « (G8) » (noms FR de 1262 / 1263) sont retirés ; le « (?) » de Note Légende (?) (1596) est conservé.
#   - item_game : game_id = 'sw' (DLC non séparés), game_index = index PKHeX SWSH (le plus petit en cas de doublon d'état),
#     price = prix d'achat PokeAPI SWSH si connu sinon NULL, extra = {"pocket": …}.
# Les 1 313 objets et 1 800 lignes item_game (champions + sv + za) existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9I = collections.Counter()
_SRC9I = CACHE / "pkhex-src" / "ItemStorage8SWSH.cs"
_TXT9I = _SRC9I.read_text(encoding="utf-8")
_d_is8swsh = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage8SWSH.cs", "26.10.18", file_sha(_SRC9I))
_d_pkitems_9i = pkdoc("items")
_d_pknames_9i = pkdoc("item_names")
_d_pkprices_9i = pkdoc("item_prices")

_POCKETS9I = ["General", "Balls", "Battle", "Key", "MachineRecord", "Medicine", "Berry", "Ingredients", "Treasure"]
_pocket9i = {}
for _p in _POCKETS9I:
    _m = re.search(r"ReadOnlySpan<ushort>\s+" + _p + r"\s*=>[^\[]*\[(.*?)\]\s*;", _TXT9I, re.S)
    assert _m, f"lot 9i: pocket {_p} not found"
    _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
    for _x in re.findall(r"\b\d+\b", _body):
        assert int(_x) not in _pocket9i or int(_x) == 0, f"lot 9i: index {_x} in two pockets"
        _pocket9i.setdefault(int(_x), _p)
_pocket9i.pop(0, None)
_m_unrel9i = re.search(r"ReadOnlySpan<ushort>\s+Unreleased\s*=>[^\[]*\[(.*?)\]\s*;", _TXT9I, re.S)
assert _m_unrel9i, "lot 9i: Unreleased not found"
_body_unrel9i = "\n".join(re.sub(r"//.*$", "", l) for l in _m_unrel9i.group(1).splitlines())
_unrel9i = {int(x) for x in re.findall(r"\b\d+\b", _body_unrel9i)}
assert len(_pocket9i) == 964, len(_pocket9i)
assert _unrel9i == {16, *range(298, 314), 500}, sorted(_unrel9i)
assert "DMAX_LEGAL_END = 1290" in _TXT9I and "DMAX_END = 1578" in _TXT9I and "DMAX_START = 1279" in _TXT9I
assert all(_i in _pocket9i for _i in range(1279, 1579))
_unrel9i |= set(range(1291, 1579))          # Cristaux Dynamax non obtenables (PKHeX IsDynamaxCrystalAvailable)
assert len(_unrel9i) == 306, len(_unrel9i)

# index moderne → id PokeAPI (génération 8)
_idx8_9i = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "8":
        _idx8_9i[int(_r["game_index"])].append(int(_r["item_id"]))
_ALIAS9I = {723: 2279, 925: 671, 991: 989, 992: 990, 1641: 1658, 1642: 1658,
            1324: 1143, 1636: 1143, 1637: 1143}   # Moticyclette (2)/(3)/(4) → Moticyclette (1143)
_MODERN9I = NMI["en"]["items"]

def _map9i(i):
    nm = _MODERN9I[i]
    c = sorted(set(_idx8_9i.get(i, [])))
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

_groups9i = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9i = []
for _i in sorted(_pocket9i):
    _pid = _map9i(_i)
    if _pid is None:
        _unmapped9i.append(_i)
        continue
    _groups9i[_ALIAS9I.get(_pid, _pid)].append(_i)
assert _unmapped9i == [], _unmapped9i
assert len(_groups9i) == 956, len(_groups9i)
assert sum(len(v) - 1 for v in _groups9i.values()) == 8
assert sorted(_groups9i[1143]) == [1081, 1266, 1585, 1586], _groups9i[1143]
assert sorted(_groups9i[1658]) == [1590, 1591, 1607], _groups9i[1658]
assert sorted(_groups9i[671]) == [628, 629]
assert 1139 in _groups9i and 1142 in _groups9i

_STATE9I = re.compile(r"\s*(?:\([1-4]\)|\(SW/SH\)|\(G8\))\s*$")
def _nm9i(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9I.sub("", v) if v else None

_items9i = list(out["item"][1])
_have9i = {r[0] for r in _items9i}
_slugs9i = {r[1] for r in _items9i}
_before_items9i = {r[0]: tuple(r) for r in _items9i}
assert len(_have9i) == 1313, len(_have9i)

for _iid in sorted(_groups9i):
    if _iid in _have9i:
        P9I["items_existing"] += 1
        continue
    assert _iid < 10000, _iid
    _idxs = sorted(_groups9i[_iid])
    _i0 = _idxs[0]
    _slug = pk_items[_iid]["identifier"]
    _cat = pk_icat.get(pk_items[_iid]["category_id"])
    _obs = [("pkhex", d_nmi, nname(_nm9i("en", _i0)))]
    if pk_item_names[_iid].get("en"):
        _obs.append(("pokeapi", _d_pkitems_9i, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9i, f"lot 9i: slug clash {_iid} {_slug}"
    _slugs9i.add(_slug)
    _items9i.append([_iid, _slug, _cat, None])
    _have9i.add(_iid)
    P9I["items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9i(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9i, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9i: missing name {_iid} {_lang}"
        P9I["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9i, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9i[r[0]] for r in out["item"][1] if r[0] in _before_items9i)
assert len(out["item"][1]) == 1804, len(out["item"][1])
assert P9I["items_existing"] == 465 and P9I["items_added_pokeapi"] == 491, dict(P9I)

# ----------------------------------------------------------------------------- item_game (sw)
_price9i = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "20" and _r["purchase_price"]:
        _price9i[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9I = {2279: 723}

_ig9i = list(out["item_game"][1])
_ig_before9i = [tuple(r) for r in _ig9i]
_seen9i = {(r[0], r[1]) for r in _ig9i}
assert len(_ig9i) == 1800, len(_ig9i)
for _iid in sorted(_groups9i):
    assert (_iid, "sw") not in _seen9i
    _idxs = sorted(_groups9i[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "sw")
    resolve("item_game", _rk, "*", [("pkhex", _d_is8swsh, True)])
    _price = _price9i.get(_PRICE_ALIAS9I.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9i, _price)])
        P9I["price_known"] += 1
    _extra = {"pocket": _pocket9i[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9I["state_duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9i for _i in _idxs):
        _extra["unreleased"] = True
        P9I["unreleased"] += 1
    _ig9i.append([_iid, "sw", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9i.add((_iid, "sw"))
    P9I["item_game_sw_added"] += 1
assert [tuple(r) for r in _ig9i[:1800]] == _ig_before9i
_ig9i.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9i)

print("phase9i", json.dumps(dict(sorted(P9I.items())), ensure_ascii=False))
