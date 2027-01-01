# Lot 9z — chantier « objets jeu par jeu », lot #18 : tous les objets du sac de Pokémon Cristal (c).
# Seul c est traité dans ce lot (pas rb ni y).
# Modèle : lot 9y (Or / Argent).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9y.
# Sources :
#   - PKHeX (rang 1) : ItemStorage2.cs (PKHeX.Core 26.10.18), poches d'InstanceC : General, KeyCrystal, Machine (CT + CS), Balls.
#     Le PC de Cristal ne fait que réunir ces mêmes poches.
#     221 entrées, 221 index distincts ; aucun index dans deux poches.
#     PKHeX ne définit ni liste Unreleased ni index « Illegal » pour la gén. 2.
#     GS Ball 115 : lié dans PKHeX à l'événement mobile de Cristal (SAV2.IsEnabledGSBallMobileEvent), non marqué Unreleased.
#   - PKHeX (rang 1) : noms de la gén. 2, ressources text_ItemsG2_<langue>.txt (10 langues).
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 2), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 4 = Cristal, prix d'achat).
# Règles :
#   - mêmes rattachements qu'au lot 9y pour les 217 index communs, dont les 15 objets hors PokeAPI réutilisés.
#   - objets propres à Cristal : Glas Transparent 70 → 474 ; Carte Bleue 116 → 472
#     (PokeAPI donne aussi 34, Poudrénergie, dont l'index est 121) → 472, par le nom anglais ;
#     GS Ball 115 → 10115 et Ticket Œuf 129 → 10129, absents de PokeAPI, 10000 + index gén. 2.
#   - 221 index → 221 objets (aucun doublon d'état).
#   - noms : PKHeX gén. 2 prioritaire (game-data), PokeAPI en complément ; astérisques marquant les objets propres à Cristal retirés.
#     Règle du lot 9s : les noms sont génériques (translation.game_id vide) ; aucun nom propre à c n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer. Cristal existe dans 6 langues :
#     ja, en, fr, de, it, es.
#   - item_game : game_id = 'c', game_index = index PKHeX gén. 2, price = prix d'achat PokeAPI Cristal si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 148 objets et 8 974 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9Z = collections.Counter()

assert any(r[0] == "c" for r in out["game"][1])
_SRC9Z = CACHE / "pkhex-src" / "ItemStorage2.cs"
_TXT9Z = _SRC9Z.read_text(encoding="utf-8")
assert "public sealed class ItemStorage2 : IItemStorage" in _TXT9Z
assert "public static readonly ItemStorage2 InstanceC = new(true);" in _TXT9Z
_d_is2_9z = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage2.cs", "26.10.18", file_sha(_SRC9Z))
_d_pkitems_9z = pkdoc("items")
_d_pknames_9z = pkdoc("item_names")
_d_pkprices_9z = pkdoc("item_prices")

def _list9z(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9Z, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9z: list {name} not found")

_POCKETS9Z = [("General", "General", "Items"), ("KeyCrystal", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Balls", "Balls", "Balls")]
_selected9z = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(.+),\s*$", _TXT9Z, re.M))
assert _selected9z == {"Items": "General", "KeyItems": "Crystal ? KeyCrystal : KeyGS", "TMHMs": "Machine",
                       "Balls": "Balls", "PCItems": "Crystal ? PCItemsC : PCItemsGS"}, _selected9z
assert "private static ReadOnlySpan<ushort> PCItemsGS => PCItemsC.AsSpan(..^ExtraKeyCrystal);" in _TXT9Z
assert "private static readonly ushort[] PCItemsC  = [..General, ..Balls, ..Machine, ..KeyCrystal];" in _TXT9Z

_pocket9z = {}
_entries9z = 0
for _src, _p, _ in _POCKETS9Z:
    for _x in _list9z(_src):
        if _x == 0:
            continue
        _entries9z += 1
        if _x in _pocket9z:
            # un index présent dans deux poches ne compte qu'une fois
            raise AssertionError(f"lot 9z: index {_x} in two pockets")
        _pocket9z[_x] = _p
assert not re.search(r"\bUnreleased\b", _TXT9Z)
_unrel9z = set()
assert _entries9z == 221, _entries9z
assert len(_pocket9z) == 221, len(_pocket9z)
assert collections.Counter(_pocket9z.values()) == {"General": 131, "Key": 22, "Machine": 57, "Balls": 11}, \
    collections.Counter(_pocket9z.values())
assert "illegal" not in _TXT9Z.lower()
assert set(_list9z("KeyCrystal")) - set(_list9z("KeyGS")) == {70, 115, 116, 129}
assert not ({0, 6, 177, 195, 220} & set(_pocket9z))
assert set(_pocket9z) == set(_pocket9y) | {70, 115, 116, 129}
assert _list9z("KeyCrystal")[:-4] == _list9z("KeyGS")

def _rdtext9z(p):
    _b = p.read_bytes()
    if _b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return _b.decode("utf-16")
    return _b.decode("utf-8-sig")

_G2_9Z = {}
_d_g2_9z = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_ItemsG2_{_l}.txt"
    _G2_9Z[_l] = [_x.strip() for _x in _rdtext9z(_f).splitlines()]
    assert len(_G2_9Z[_l]) == 255, (_l, len(_G2_9Z[_l]))
    _d_g2_9z[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen2/text_ItemsG2_{_l}.txt",
                       "26.10.18", file_sha(_f))
_EN9Z = _G2_9Z["en"]
assert _EN9Z[21] == "Max Elixer" and _EN9Z[65] == "Elixer" and _EN9Z[121] == "EnergyPowder" and _EN9Z[221] == "TM29"
_MAIL9Z = [158, *range(181, 190)]
assert [_EN9Z[_i] for _i in _MAIL9Z] == ["Flower Mail", "Surf Mail", "Litebluemail", "Portraitmail", "Lovely Mail",
                                        "Eon Mail", "Morph Mail", "Bluesky Mail", "Music Mail", "Mirage Mail"]

_LANGS9Z = [_l for _l in LANGS if any(_g == "c" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9Z) == {"ja", "en", "fr", "de", "it", "es"}, _LANGS9Z

_STATE9Z = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G2\)|\(GS\)|\(GSC\))\s*$|\*+$")
def _nm9z(lang, i):
    v = _G2_9Z[lang][i] if lang in _G2_9Z and i < len(_G2_9Z[lang]) else None
    if not v or set(v) <= {"?"} or v.startswith("？"):
        return None
    return _STATE9Z.sub("", v) or None

assert {_i for _i in _pocket9z for _g in _G2_9Z.values() if _STATE9Z.search(_g[_i])} == {70, 115, 116, 129}

_idx2_9z = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "2":
        _idx2_9z[int(_r["game_index"])].append(int(_r["item_id"]))

def _map9z(i):
    nm = _nm9z("en", i)
    if i == 21:
        # Élixir Max : PokeAPI associe l'index 21 à 40 (Élixir), qui est l'index 65
        assert sorted(set(_idx2_9z[i])) == [40]
        assert pk_items[41]["identifier"] == "max-elixir"
        assert _G2_9Z["ja"][21] == pk_item_names[41]["ja"]
        return 41
    if i == 121:
        # Poudrénergie : l'index 121 manque dans PokeAPI gén. 2, qui associe 34 à l'index 116 (Carte Bleue, Cristal)
        assert not _idx2_9z.get(i)
        assert sorted(set(pk_item_by_name.get(nname(nm), []))) == [34]
        return 34
    c = sorted(set(_idx2_9z.get(i, [])))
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

assert {i: sorted(set(_idx2_9z[i])) for i in _pocket9z if len(set(_idx2_9z[i])) > 1} == {116: [34, 472], 221: [198, 333]}
assert {_i: _map9z(_i) for _i in (70, 115, 116, 129)} == {70: 474, 115: None, 116: 472, 129: None}
assert not _idx2_9z.get(115) and not _idx2_9z.get(129)
assert all(_map9z(_i) == _map9y(_i) for _i in _pocket9y)
assert _map9z(221) == 333 and _map9z(82) == 198
assert {_i: _map9z(_i) for _i in (7, 55, 68, 127, 133, 175)} == {7: 427, 55: 465, 68: 433, 127: 475, 133: 476, 175: 448}
assert [_map9z(_i) for _i in range(243, 250)] == list(range(397, 404))
_tm9z = 305
for _i in _list9z("Machine")[:50]:
    assert _map9z(_i) == _tm9z and _EN9Z[_i] == f"TM{_tm9z - 304:02d}", (_i, _tm9z)
    _tm9z += 1
assert _tm9z == 355
_BERRIES9Z = {74: 128, 78: 126, 79: 130, 80: 129, 83: 133, 84: 127, 109: 134, 150: 131, 173: 132, 174: 135}
assert {_i: _map9z(_i) for _i in _BERRIES9Z} == _BERRIES9Z
assert {_i: _map9z(_i) for _i in (157, 159, 160, 161, 164, 165, 166)} == {157: 452, 159: 450, 160: 449, 161: 453, 164: 454, 165: 451, 166: 455}
assert {_i: _map9z(_i) for _i in (60, 75, 104)} == {60: 1030, 75: 1029, 104: 228}

# contrôle par le nom anglais : seuls les noms gén. 2 différents du nom PokeAPI moderne sont attendus
_NAMEDIFF9Z = {13, 21, 51, 53, 55, 65, 74, 78, 79, 80, 83, 84, 89, 92, 93, 97, 99, 101, 104, 105, 109, 150, 173, 174}
assert {_i for _i in _pocket9z if _map9z(_i) is not None and nname(_nm9z("en", _i)) != nname(pk_item_names[_map9z(_i)].get("en"))} == _NAMEDIFF9Z

_groups9z = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9z = []
for _i in sorted(_pocket9z):
    _pid = _map9z(_i)
    if _pid is None:
        _unmapped9z.append(_i)
        _groups9z[10000 + _i].append(_i)
    else:
        _groups9z[_pid].append(_i)
assert _unmapped9z == sorted([*_unmapped9y, 115, 129]), _unmapped9z
assert len(_groups9z) == 221, len(_groups9z)
assert {k: v for k, v in _groups9z.items() if len(v) > 1} == {}
# aucun objet hors PokeAPI ne doit prendre un id déjà utilisé par PokeAPI ou par un objet existant
assert not any(10000 + _i in pk_items for _i in _unmapped9z)

def _slug9z(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

# même règle que 9x : catégorie déduite de la poche
_POCKET_CAT9Z = {"General": "loot", "Key": "event-items"}

_items9z = list(out["item"][1])
_have9z = {r[0] for r in _items9z}
_slugs9z = {r[1] for r in _items9z}
_before_items9z = {r[0]: tuple(r) for r in _items9z}
assert len(_have9z) == 2148, len(_have9z)

for _iid in sorted(_groups9z):
    if _iid in _have9z:
        # un objet hors PokeAPI ne réutilise un id existant que si c'est le même objet au même index gén. 2 (lot 9y)
        if _iid >= 10000 and _groups9z[_iid][0] in _unmapped9z:
            _i0 = _groups9z[_iid][0]
            _prev = [r for r in out["item_game"][1] if r[0] == _iid and r[1] == "gs"]
            if not (_i0 in _unmapped9y and len(_prev) == 1 and _prev[0][2] == _i0
                    and _before_items9z[_iid][1] == _slug9z(_nm9z("en", _i0))):
                raise AssertionError(f"lot 9z: id collision {_iid}")
        P9Z["items_existing"] += 1
        continue
    _idxs = sorted(_groups9z[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9z(_nm9z("en", _i0))
        _cat = _POCKET_CAT9Z[_pocket9z[_i0]]
        _obs = [("pkhex", _d_g2_9z["en"], nname(_nm9z("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _d_g2_9z["en"], nname(_nm9z("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9z, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9z, f"lot 9z: slug clash {_iid} {_slug}"
    _slugs9z.add(_slug)
    _items9z.append([_iid, _slug, _cat, None])
    _have9z.add(_iid)
    P9Z["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9z(_lang, _i0)
        if _v:
            _o.append(("pkhex", _d_g2_9z[_lang], _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9z, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9z: missing name {_iid} {_lang}"
        P9Z["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9z, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9z[r[0]] for r in out["item"][1] if r[0] in _before_items9z)
assert sum(P9Z[k] for k in ("items_existing", "items_added_pokeapi", "items_added_non_pokeapi")) == 221, dict(P9Z)
assert P9Z["items_existing"] == 219 and P9Z["items_added_pokeapi"] == 0 and P9Z["items_added_non_pokeapi"] == 2, dict(P9Z)
assert len(out["item"][1]) == 2148 + P9Z["items_added_pokeapi"] + P9Z["items_added_non_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (c)
_price9z = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "4" and _r["purchase_price"]:
        _price9z[int(_r["item_id"])] = int(_r["purchase_price"])

_ig9z = list(out["item_game"][1])
_ig_before9z = [tuple(r) for r in _ig9z]
_seen9z = {(r[0], r[1]) for r in _ig9z}
assert len(_ig9z) == 8974, len(_ig9z)
for _iid in sorted(_groups9z):
    assert (_iid, "c") not in _seen9z
    _idxs = sorted(_groups9z[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "c")
    resolve("item_game", _rk, "*", [("pkhex", _d_is2_9z, True)])
    _price = _price9z.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9z, _price)])
        P9Z["price_known"] += 1
    _extra = {"pocket": _pocket9z[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9Z["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9z for _i in _idxs):
        _extra["unreleased"] = True
        P9Z["unreleased"] += 1
    _ig9z.append([_iid, "c", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9z.add((_iid, "c"))
    P9Z["item_game_c_added"] += 1
assert [tuple(r) for r in _ig9z[:8974]] == _ig_before9z
_ig9z.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9z)

print("phase9z", json.dumps(dict(sorted(P9Z.items())), ensure_ascii=False))
