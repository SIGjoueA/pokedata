# Lot 9v — chantier « objets jeu par jeu », lot #14 : tous les objets du sac de Pokémon Rubis / Saphir (rs).
# Seul rs est traité dans ce lot (e et frlg : lots suivants).
# Modèles : lots 9u (HeartGold / SoulSilver) et 9s (Diamant / Perle).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9u.
# Sources :
#   - PKHeX (rang 1) : ItemStorage3RS.cs (PKHeX.Core 26.10.18) : General (poche general), Key, Machine (CT + CS),
#     Berry, Balls. 281 entrées, 281 index distincts ; aucun index dans deux poches.
#     Liste Unreleased = 5 (Safari Ball), 44 (Berry Juice) ; les deux sont dans le sac RS.
#     Aucun index marqué « Illegal ».
#   - PKHeX (rang 1) : noms de la gén. 3, ressources text_ItemsG3_<langue>.txt (10 langues). Les index internes de la
#     gén. 3 diffèrent de la liste moderne (names_moves_items.json), qui n'est donc pas utilisée pour les noms.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 3), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 5 = Rubis / Saphir, prix d'achat).
# Règles :
#   - index gén. 3 → id PokeAPI par item_game_indices (gén. 3), contrôlé par le nom anglais.
#     Cherch'Objet 261 : PokeAPI donne deux ids en gén. 3, 465 (Dowsing Machine) et 476 (Basement Key, erreur d'index :
#     la Clé Sous-Sol est l'index 271) → 465, retenu par le nom (Cherch'Objet = nom français de 465 ; Itemfinder en gén. 3).
#     Clé Sous-Sol 271 : absente de item_game_indices gén. 3 ; le nom anglais « Basement Key » correspond à 476, 921 et 931 ;
#     931 (basement-key--new-mauville) est retenu, la clé propre à Hoenn, comme la Clé du Hangar (OR/AS) → 932 au lot 9o ;
#     son nom japonais gén. 3 « ちかのカギ » est celui de 931 (476 et 921 : « ちかのかぎ »).
#     Lettres de gén. 3 121–132 → 515–526 : PokeAPI leur donne des ids propres à la gén. 3, comme les Lettres de gén. 4
#     137–148 → 114–125. Dent Océan 192 → 203, Écaille Océan 193 → 204, CS01–CS08 339–346 → 397–404.
#     Vélo de Course 259 → 527 et Vélo Cross 272 → 528 (objets distincts de la Bicyclette 919).
#   - 281 index → 281 objets (aucun doublon d'état). Tous les objets existent dans PokeAPI.
#   - noms : PKHeX gén. 3 prioritaire (game-data), PokeAPI en complément ; aucun marqueur de nom dans le sac RS.
#     Règle du lot 9s : les noms sont génériques (translation.game_id vide) ; aucun nom propre à rs n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer. RS n'existe que dans 6 langues :
#     ja, en, fr, de, it, es.
#   - item_game : game_id = 'rs', game_index = index PKHeX gén. 3, price = prix d'achat PokeAPI RS si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 092 objets et 7 908 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9V = collections.Counter()

_SRC9V = CACHE / "pkhex-src" / "ItemStorage3RS.cs"
_TXT9V = _SRC9V.read_text(encoding="utf-8")
assert "public sealed class ItemStorage3RS : IItemStorage" in _TXT9V
_d_is3rs_9v = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage3RS.cs", "26.10.18", file_sha(_SRC9V))
_d_pkitems_9v = pkdoc("items")
_d_pknames_9v = pkdoc("item_names")
_d_pkprices_9v = pkdoc("item_prices")

def _list9v(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9V, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9v: list {name} not found")

_POCKETS9V = [("General", "General", "Items"), ("Key", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Berry", "Berry", "Berries"), ("Balls", "Balls", "Balls")]
_selected9v = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(\w+),", _TXT9V))
assert {k: v for k, v in _selected9v.items() if k != "PCItems"} == {_t: _src for _src, _, _t in _POCKETS9V}, _selected9v
_pocket9v = {}
_entries9v = 0
for _src, _p, _ in _POCKETS9V:
    for _x in _list9v(_src):
        if _x == 0:
            continue
        _entries9v += 1
        if _x in _pocket9v:
            # un index présent dans deux poches ne compte qu'une fois
            raise AssertionError(f"lot 9v: index {_x} in two pockets")
        _pocket9v[_x] = _p
_unrel_all9v = set(_list9v("Unreleased"))
assert sorted(_unrel_all9v) == [5, 44], sorted(_unrel_all9v)
_unrel9v = _unrel_all9v & set(_pocket9v)
assert sorted(_unrel9v) == [5, 44], sorted(_unrel9v)
assert _entries9v == 281, _entries9v
assert len(_pocket9v) == 281, len(_pocket9v)
assert collections.Counter(_pocket9v.values()) == {"General": 139, "Key": 29, "Machine": 58, "Berry": 43, "Balls": 12}, \
    collections.Counter(_pocket9v.values())
assert "illegal" not in _TXT9V.lower()

def _rdtext9v(p):
    _b = p.read_bytes()
    if _b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return _b.decode("utf-16")
    return _b.decode("utf-8-sig")

_G3_9V = {}
_d_g3_9v = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_ItemsG3_{_l}.txt"
    _G3_9V[_l] = [_x.strip() for _x in _rdtext9v(_f).splitlines()]
    assert len(_G3_9V[_l]) == 377, (_l, len(_G3_9V[_l]))
    _d_g3_9v[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen3/text_ItemsG3_{_l}.txt",
                       "26.10.18", file_sha(_f))
_EN9V = _G3_9V["en"]
assert _EN9V[261] == "Itemfinder" and _EN9V[271] == "Basement Key" and _G3_9V["ja"][271] == "ちかのカギ"
assert [_EN9V[_i] for _i in range(121, 133)] == ["Orange Mail", "Harbor Mail", "Glitter Mail", "Mech Mail", "Wood Mail", "Wave Mail",
                                                "Bead Mail", "Shadow Mail", "Tropic Mail", "Dream Mail", "Fab Mail", "Retro Mail"]

_LANGS9V = [_l for _l in LANGS if any(_g == "rs" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9V) == {"ja", "en", "fr", "de", "it", "es"}, _LANGS9V

_STATE9V = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G3\)|\(RS\)|\(RSE\)|\(FRLG\)|\(E\))\s*$")
def _nm9v(lang, i):
    v = _G3_9V[lang][i] if lang in _G3_9V and i < len(_G3_9V[lang]) else None
    if not v or set(v) <= {"?"} or v.startswith("？"):
        return None
    return _STATE9V.sub("", v) or None

_idx3_9v = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "3":
        _idx3_9v[int(_r["game_index"])].append(int(_r["item_id"]))

def _map9v(i):
    nm = _EN9V[i]
    if i == 261:
        # Cherch'Objet : PokeAPI associe aussi 476 (Clé Sous-Sol) à l'index 261 en gén. 3
        assert sorted(set(_idx3_9v[i])) == [465, 476]
        return 465
    if i == 271:
        # Clé Sous-Sol : absente de item_game_indices gén. 3 ; clé de New Mauville, propre à Hoenn
        assert 271 not in _idx3_9v
        assert sorted(set(pk_item_by_name.get(nname(nm), []))) == [476, 921, 931]
        return 931
    c = sorted(set(_idx3_9v.get(i, [])))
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

assert all(len(set(_idx3_9v[_i])) == 1 for _i in _pocket9v if _i not in (261, 271))
assert [_map9v(_i) for _i in range(121, 133)] == list(range(515, 527))
assert _map9v(192) == 203 and _map9v(193) == 204
assert [_map9v(_i) for _i in range(339, 347)] == list(range(397, 405))
assert _map9v(259) == 527 and _map9v(272) == 528
# contrôle par le nom anglais : seuls les noms gén. 3 différents du nom PokeAPI moderne sont attendus
_NAMEDIFF9V = {18, 76, 79, 225, 261}
assert {_i for _i in _pocket9v if nname(_EN9V[_i]) != nname(pk_item_names[_map9v(_i)].get("en"))} == _NAMEDIFF9V, \
    sorted(_i for _i in _pocket9v if nname(_EN9V[_i]) != nname(pk_item_names[_map9v(_i)].get("en")))

_groups9v = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9v = []
for _i in sorted(_pocket9v):
    _pid = _map9v(_i)
    if _pid is None:
        _unmapped9v.append(_i)
        _groups9v[10000 + _i].append(_i)
    else:
        _groups9v[_pid].append(_i)
assert _unmapped9v == [], _unmapped9v
assert len(_groups9v) == 281, len(_groups9v)
assert {k: v for k, v in _groups9v.items() if len(v) > 1} == {}
assert not any(_p >= 10000 for _p in _groups9v)

def _slug9v(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9V = {"General": "loot", "Key": "event-items"}

_items9v = list(out["item"][1])
_have9v = {r[0] for r in _items9v}
_slugs9v = {r[1] for r in _items9v}
_before_items9v = {r[0]: tuple(r) for r in _items9v}
assert len(_have9v) == 2092, len(_have9v)

for _iid in sorted(_groups9v):
    if _iid in _have9v:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9v[_iid][0] not in _unmapped9v, f"lot 9v: id collision {_iid}"
        P9V["items_existing"] += 1
        continue
    _idxs = sorted(_groups9v[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9v(_nm9v("en", _i0))
        _cat = _POCKET_CAT9V[_pocket9v[_i0]]
        _obs = [("pkhex", _d_g3_9v["en"], nname(_nm9v("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _d_g3_9v["en"], nname(_nm9v("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9v, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9v, f"lot 9v: slug clash {_iid} {_slug}"
    _slugs9v.add(_slug)
    _items9v.append([_iid, _slug, _cat, None])
    _have9v.add(_iid)
    P9V["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9v(_lang, _i0)
        if _v:
            _o.append(("pkhex", _d_g3_9v[_lang], _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9v, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9v: missing name {_iid} {_lang}"
        P9V["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9v, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9v[r[0]] for r in out["item"][1] if r[0] in _before_items9v)
assert P9V["items_existing"] + P9V["items_added_pokeapi"] == 281, dict(P9V)
assert P9V["items_existing"] == 262 and P9V["items_added_pokeapi"] == 19, dict(P9V)
assert len(out["item"][1]) == 2092 + P9V["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (rs)
_price9v = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "5" and _r["purchase_price"]:
        _price9v[int(_r["item_id"])] = int(_r["purchase_price"])

_ig9v = list(out["item_game"][1])
_ig_before9v = [tuple(r) for r in _ig9v]
_seen9v = {(r[0], r[1]) for r in _ig9v}
assert len(_ig9v) == 7908, len(_ig9v)
for _iid in sorted(_groups9v):
    assert (_iid, "rs") not in _seen9v
    _idxs = sorted(_groups9v[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "rs")
    resolve("item_game", _rk, "*", [("pkhex", _d_is3rs_9v, True)])
    _price = _price9v.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9v, _price)])
        P9V["price_known"] += 1
    _extra = {"pocket": _pocket9v[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9V["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9v for _i in _idxs):
        _extra["unreleased"] = True
        P9V["unreleased"] += 1
    _ig9v.append([_iid, "rs", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9v.add((_iid, "rs"))
    P9V["item_game_rs_added"] += 1
assert [tuple(r) for r in _ig9v[:7908]] == _ig_before9v
_ig9v.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9v)

print("phase9v", json.dumps(dict(sorted(P9V.items())), ensure_ascii=False))
