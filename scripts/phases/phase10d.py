# Lot 10d — chantier « objets jeu par jeu », lot #22 : tous les objets de la besace de Légendes Pokémon : Arceus (la).
# Seul la est traité dans ce lot.
# Modèle : lot 10c (Let's Go, Pikachu / Évoli) ; objets hors PokeAPI selon la règle générale (lots 8v, 9e, 9p).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 10c.
# Sources :
#   - PKHeX (rang 1) : ItemStorage8LA.cs (PKHeX.Core 26.10.18, source officielle). Poches de la besace : General (166 index,
#     objets courants, aussi utilisée par le stockage PCItems) et Key (77 index, objets clés) ; la liste Recipe (43 index,
#     poche Treasure = recettes d'artisanat, bloc KItemRecipe) est exclue. Liste Unreleased = [1785] (Strange Ball).
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 8 : index interne ↔ id PokeAPI), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 24 = legends-arceus).
#   - Bulbapedia : « List of items by pocket in Pokémon Legends: Arceus » (285 index = PKHeX sans 1622), pages Snowball,
#     Seed of Mastery, Dire Hit, Secret Medicine, Strange Ball, Satchel.
# Règles :
#   - recettes exclues (décision) : le lot ne couvre que les objets de la besace, comme les Noigrumes de HGSS restés hors poches.
#   - 1622 « Poké Ball (-) (LA) » exclu : état inutilisé (voir doc).
#   - index moderne → id PokeAPI par item_game_indices (gén. 8) ; 1785 → 2219 (lastrange-ball, déjà en base via sv), pas 1663.
#   - Balls Hisui : ids PokeAPI propres 2220–2229 conservés (objets différents des Balls modernes).
#   - Muscle + (LA) 1616 → 56 (dire-hit) ; Remède Secret (LA) 1763 → 441 (secret-potion), même objet.
#   - Boule de Neige (LA) 1689 → 11689 et Graine Maîtrise 1621 → 11621 : objets distincts de 689 et 12558 (décision).
#   - Objets Perdus (1)–(5) 1765–1769 : cinq états du même objet, fusionnés sur 11765.
#   - objets hors PokeAPI : id = 10000 + index PKHeX moderne ; slug kebab-case du nom anglais nettoyé, suffixe « --hisui »
#     (désambiguïsation Bulbapedia « Snowball (Hisui) ») quand le slug existe déjà ; catégorie déduite de la poche.
#   - item_game : game_id = 'la', game_index = plus petit index PKHeX, price = prix d'achat PokeAPI LA si connu,
#     extra = {"pocket": …} (+ unreleased pour 1785, + alt_game_indices pour les Objets Perdus).
# Les 2 274 objets, leurs noms et les 9 722 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P10D = collections.Counter()

_games10d = [dict(zip(out["game"][0], r)) for r in out["game"][1]]
_la10d = [g for g in _games10d if g["id"] == "la"]
assert len(_la10d) == 1 and int(_la10d[0]["generation_id"]) == 8 and _la10d[0]["pokeapi_version_group"] == "legends-arceus", _la10d

_SRC10D = CACHE / "pkhex-src" / "ItemStorage8LA.cs"
_TXT10D = _SRC10D.read_text(encoding="utf-8")
assert "public sealed class ItemStorage8LA : IItemStorage" in _TXT10D
_d_is8la = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage8LA.cs", "26.10.18", file_sha(_SRC10D))
_d_pkidx_10d = pkdoc("item_game_indices")
_d_pkitems_10d = pkdoc("items")
_d_pknames_10d = pkdoc("item_names")
_d_pkprices_10d = pkdoc("item_prices")

def _list10d(name):
    _m = re.search(r"ReadOnlySpan<ushort>\s+" + name + r"\s*=>\s*(?:new ushort\[\d+\]\s*)?[[{](.*?)[]}]s*;", _TXT10D, re.S)
    assert _m, f"lot 10d: list {name} not found"
    _body = "\n".join(re.sub(r"//.*$", "", l) for l in _m.group(1).splitlines())
    # en C#, les zéros initiaux restent décimaux
    return [int(x) for x in re.findall(r"\b\d+\b", _body)]

_pocket10d = {}
for _p in ["General", "Key"]:
    for _x in _list10d(_p):
        assert _x not in _pocket10d, f"lot 10d: index {_x} in two pockets"
        _pocket10d[_x] = _p
assert collections.Counter(_pocket10d.values()) == {"General": 166, "Key": 77}, collections.Counter(_pocket10d.values())
_recipe10d = set(_list10d("Recipe"))
assert len(_recipe10d) == 43 and not (_recipe10d & set(_pocket10d))
_unrel10d = set(_list10d("Unreleased"))
assert _unrel10d == {1785}, _unrel10d
assert "InventoryType.Treasure => Recipe" in _TXT10D

# exclusions : recettes (hors besace) et 1622 (état inutilisé)
_EXCL10D = {1622}
assert _EXCL10D <= {i for i, p in _pocket10d.items() if p == "Key"}
assert NMI["en"]["items"][1622] == "Poké Ball (-) (LA)" and NMI["en"]["items"][1623] == "???"
for _x in _EXCL10D:
    del _pocket10d[_x]
assert len(_pocket10d) == 242, len(_pocket10d)

_idx8_10d = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "8":
        _idx8_10d[int(_r["game_index"])].append(int(_r["item_id"]))

_LINK10D = {1616: 56, 1763: 441}          # objets existants reliés (même objet)
_DISTINCT10D = {1689: 689, 1621: 12558}   # objets distincts d'un objet existant de même nom (décision)
_MERGE10D = {1766: 1765, 1767: 1765, 1768: 1765, 1769: 1765}   # Objets Perdus (2)–(5) → (1)
assert not _idx8_10d.get(1616) and not _idx8_10d.get(1763) and not _idx8_10d.get(1689) and not _idx8_10d.get(1621)
assert sorted(set(_idx8_10d[1785])) == [1663, 2219]
assert {1710: 2220, 1711: 2221, 1712: 2222, 1748: 2223, 1749: 2224, 1750: 2225, 1713: 2226, 1746: 2227, 1747: 2228,
        1771: 2229, 1780: 1662, 1828: 1664} == {_i: _idx8_10d[_i][0] for _i in
        [1710, 1711, 1712, 1748, 1749, 1750, 1713, 1746, 1747, 1771, 1780, 1828]}

_groups10d = collections.defaultdict(list)   # item id -> [pkhex indices]
for _i in sorted(_pocket10d):
    if _i in _LINK10D:
        _pid = _LINK10D[_i]
    elif _i == 1785:
        _pid = 2219
    else:
        _c = sorted(set(_idx8_10d.get(_i, [])))
        assert len(_c) <= 1, (_i, _c)
        _pid = _c[0] if _c else 10000 + _MERGE10D.get(_i, _i)
    _groups10d[_pid].append(_i)
assert len(_groups10d) == 238, len(_groups10d)
assert sorted(_groups10d[11765]) == [1765, 1766, 1767, 1768, 1769]
assert _groups10d[2219] == [1785] and _groups10d[56] == [1616] and _groups10d[441] == [1763]
assert _groups10d[11689] == [1689] and _groups10d[11621] == [1621]
assert not ({1663, 689, 12558, 4, 3, 2, 452} & set(_groups10d))

_STATE10D = re.compile(r"\s*(?:\(LA\)|\([1-5]\))\s*$")
def _nm10d(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    if not v:
        return None
    if 1787 <= i <= 1807:
        return v   # Vieux Poèmes : le numéro fait partie du nom (fr « Vieux Poème (1) »)
    return _STATE10D.sub("", v)

def _slug10d(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT10D = {"General": "other", "Key": "event-items"}
_SLUG_SUFFIX10D = {11621: "--hisui", 11689: "--hisui"}

_items10d = list(out["item"][1])
_have10d = {r[0] for r in _items10d}
_slugs10d = {r[1] for r in _items10d}
_before_items10d = {r[0]: tuple(r) for r in _items10d}
assert len(_have10d) == 2274, len(_have10d)
assert 56 in _have10d and 441 in _have10d and 2219 in _have10d and 689 in _have10d and 12558 in _have10d

for _iid in sorted(_groups10d):
    if _iid in _have10d:
        P10D["items_existing"] += 1
        continue
    assert _iid not in _before_items10d, f"lot 10d: id collision {_iid}"
    _idxs = sorted(_groups10d[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        assert _iid == 10000 + _i0, (_iid, _i0)
        _slug = _slug10d(_nm10d("en", _i0))
        if _slug in _slugs10d:
            assert _iid in _SLUG_SUFFIX10D, f"lot 10d: slug clash {_iid} {_slug}"
            _slug += _SLUG_SUFFIX10D[_iid]
        _cat = _POCKET_CAT10D[_pocket10d[_i0]]
        _obs = [("pkhex", d_nmi, nname(_nm10d("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", d_nmi, nname(_nm10d("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_10d, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs10d, f"lot 10d: slug clash {_iid} {_slug}"
    _slugs10d.add(_slug)
    _items10d.append([_iid, _slug, _cat, None])
    _have10d.add(_iid)
    P10D["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm10d(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_10d, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 10d: missing name {_iid} {_lang}"
        P10D["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items10d, key=lambda r: r[0]))
assert all(tuple(r) == _before_items10d[r[0]] for r in out["item"][1] if r[0] in _before_items10d)
assert P10D["items_added_pokeapi"] == 12, dict(P10D)

# ----------------------------------------------------------------------------- item_game (la)
_price10d = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "24" and _r["purchase_price"]:
        _price10d[int(_r["item_id"])] = int(_r["purchase_price"])
assert set(_price10d) == {2, 3, 452}, _price10d   # Balls modernes, absentes de la besace de LA : aucun prix appliqué

_NOTE10D = {
    1689: (11689, "pkhex", "Légendes Arceus, index 1689 = Snowball (LA) (PKHeX) → 11689, objet distinct de la Boule de Neige 689 "
           "(objet tenu) : dans LA, la Boule de Neige se lance pour étourdir un Pokémon (Bulbapedia, Snowball). "
           "L'audit variants.json proposait 689 ; décision : objet distinct. Aucun id PokeAPI pour l'index 1689."),
    1621: (11621, "pkhex", "Légendes Arceus, index 1621 = Seed of Mastery (PKHeX) → 11621, objet distinct de la Graine Maîtrise "
           "12558 de Légendes Z-A (index 2558) : le jeu les sépare par leur index (Bulbapedia, Seed of Mastery). "
           "Décision : objet distinct. Aucun id PokeAPI pour l'index 1621."),
}

_ig10d = list(out["item_game"][1])
_ig_before10d = [tuple(r) for r in _ig10d]
_seen10d = {(r[0], r[1]) for r in _ig10d}
assert len(_ig10d) == 9722, len(_ig10d)
assert not any(r[1] == "la" for r in _ig10d)
for _iid in sorted(_groups10d):
    assert (_iid, "la") not in _seen10d
    _idxs = sorted(_groups10d[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "la")
    resolve("item_game", _rk, "*", [("pkhex", _d_is8la, True)])
    if _i0 in _NOTE10D:
        _chosen, _src, _note = _NOTE10D[_i0]
        assert _chosen == _iid
        discreps.append(("item_game", _rk, "item_id", canon(_iid), "manual",
                         canon([{"source": _src, "value": _DISTINCT10D[_i0], "document_id": d_nmi}]), _note))
        P10D["discrepancies"] += 1
    if _i0 == 1785:
        discreps.append(("item_game", _rk, "item_id", canon(2219), "game-data",
                         canon([{"source": "pokeapi", "value": 1663, "document_id": _d_pkidx_10d}]),
                         "Légendes Arceus, index 1785 = Strange Ball (PKHeX) → 2219 (lastrange-ball), déjà relié à sv avec "
                         "unreleased ; PokeAPI associe aussi l'index 1785 de gén. 8 à 1663 (strange-ball)."))
        P10D["discrepancies"] += 1
    _extra = {"pocket": _pocket10d[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P10D["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel10d for _i in _idxs):
        _extra["unreleased"] = True
        P10D["unreleased"] += 1
    _ig10d.append([_iid, "la", _i0, None, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen10d.add((_iid, "la"))
    P10D["item_game_la_added"] += 1
assert [tuple(r) for r in _ig10d[:9722]] == _ig_before10d
assert P10D["item_game_la_added"] == 238 and P10D["discrepancies"] == 3 and P10D["duplicates_merged"] == 4 \
    and P10D["unreleased"] == 1, dict(P10D)
_ig10d.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig10d)

print("phase10d", json.dumps(dict(sorted(P10D.items())), ensure_ascii=False))
