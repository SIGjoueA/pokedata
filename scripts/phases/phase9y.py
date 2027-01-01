# Lot 9y — chantier « objets jeu par jeu », lot #17 : tous les objets du sac de Pokémon Or / Argent (gs).
# Seul gs est traité dans ce lot (pas c, Cristal).
# Modèles : lots 9x (Rouge Feu / Vert Feuille) et 9v (Rubis / Saphir).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9x.
# Sources :
#   - PKHeX (rang 1) : ItemStorage2.cs (PKHeX.Core 26.10.18), poches d'InstanceGS : General, KeyGS, Machine (CT + CS), Balls.
#     Le PC de GS ne fait que réunir ces mêmes poches. KeyCrystal n'est pas utilisé.
#     217 entrées, 217 index distincts ; aucun index dans deux poches.
#     PKHeX ne définit ni liste Unreleased ni index « Illegal » pour la gén. 2.
#   - PKHeX (rang 1) : noms de la gén. 2, ressources text_ItemsG2_<langue>.txt (10 langues).
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 2), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 3 = Or / Argent, prix d'achat).
# Règles :
#   - index gén. 2 → id PokeAPI par item_game_indices (gén. 2), contrôlé par le nom anglais.
#     CT29 221 : PokeAPI donne 198 (Roche Royale, dont l'index est 82) et 333 (TM29) → 333, par le nom anglais.
#     Élixir Max 21 : PokeAPI l'associe à 40 (Élixir, index 65) → 41 (Max Elixir), par le nom anglais.
#     Poudrénergie 121 : index absent de PokeAPI gén. 2 (34 y est associé par erreur à 116, Carte Bleue)
#     → 34 (Energy Powder), unique correspondance par le nom anglais.
#   - Baies de gén. 2 et Ruban Rose : PokeAPI ne leur donne pas d'ids dédiés et les associe aux objets actuels
#     (Baie Miracle 109 → 134, MysteryBerry 150 → 131, Baie Dorée 174 → 135, Ruban Rose 104 → 228) ; ce rattachement est suivi.
#   - 15 objets propres à la gén. 2 absents de PokeAPI (10 Lettres, ADN Berzerk, Coffre Normal, Coffre Luxe,
#     Ruban à Pois, Morceau de Brique) → 10000 + index gén. 2, ces objets n'ayant pas d'index PKHeX moderne.
#   - Bicyclette 7 → 427 ; Clé Sous-Sol 133 → 476 (tunnel de Doublonville, comme en hgss) ; CS01–CS07 243–249 → 397–403.
#   - 217 index → 217 objets (aucun doublon d'état).
#   - noms : PKHeX gén. 2 prioritaire (game-data), PokeAPI en complément ; aucun marqueur de nom dans le sac Or / Argent.
#     Règle du lot 9s : les noms sont génériques (translation.game_id vide) ; aucun nom propre à gs n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer. Or / Argent existe dans 7 langues :
#     ja, en, fr, de, it, es, ko.
#   - item_game : game_id = 'gs', game_index = index PKHeX gén. 2, price = prix d'achat PokeAPI Or / Argent si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 131 objets et 8 757 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9Y = collections.Counter()

assert any(r[0] == "gs" for r in out["game"][1])
_SRC9Y = CACHE / "pkhex-src" / "ItemStorage2.cs"
_TXT9Y = _SRC9Y.read_text(encoding="utf-8")
assert "public sealed class ItemStorage2 : IItemStorage" in _TXT9Y
assert "public static readonly ItemStorage2 InstanceGS = new(false);" in _TXT9Y
_d_is2_9y = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage2.cs", "26.10.18", file_sha(_SRC9Y))
_d_pkitems_9y = pkdoc("items")
_d_pknames_9y = pkdoc("item_names")
_d_pkprices_9y = pkdoc("item_prices")

def _list9y(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9Y, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9y: list {name} not found")

_POCKETS9Y = [("General", "General", "Items"), ("KeyGS", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Balls", "Balls", "Balls")]
_selected9y = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(.+),\s*$", _TXT9Y, re.M))
assert _selected9y == {"Items": "General", "KeyItems": "Crystal ? KeyCrystal : KeyGS", "TMHMs": "Machine",
                       "Balls": "Balls", "PCItems": "Crystal ? PCItemsC : PCItemsGS"}, _selected9y
assert "private static ReadOnlySpan<ushort> PCItemsGS => PCItemsC.AsSpan(..^ExtraKeyCrystal);" in _TXT9Y
assert "private static readonly ushort[] PCItemsC  = [..General, ..Balls, ..Machine, ..KeyCrystal];" in _TXT9Y

_pocket9y = {}
_entries9y = 0
for _src, _p, _ in _POCKETS9Y:
    for _x in _list9y(_src):
        if _x == 0:
            continue
        _entries9y += 1
        if _x in _pocket9y:
            # un index présent dans deux poches ne compte qu'une fois
            raise AssertionError(f"lot 9y: index {_x} in two pockets")
        _pocket9y[_x] = _p
assert not re.search(r"\bUnreleased\b", _TXT9Y)
_unrel9y = set()
assert _entries9y == 217, _entries9y
assert len(_pocket9y) == 217, len(_pocket9y)
assert collections.Counter(_pocket9y.values()) == {"General": 131, "Key": 18, "Machine": 57, "Balls": 11}, \
    collections.Counter(_pocket9y.values())
assert "illegal" not in _TXT9Y.lower()
assert set(_list9y("KeyCrystal")) - set(_list9y("KeyGS")) == {70, 115, 116, 129}
assert not ({70, 115, 116, 129, 177} & set(_pocket9y))
assert _list9y("KeyCrystal")[:-4] == _list9y("KeyGS")

def _rdtext9y(p):
    _b = p.read_bytes()
    if _b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return _b.decode("utf-16")
    return _b.decode("utf-8-sig")

_G2_9Y = {}
_d_g2_9y = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_ItemsG2_{_l}.txt"
    _G2_9Y[_l] = [_x.strip() for _x in _rdtext9y(_f).splitlines()]
    assert len(_G2_9Y[_l]) == 255, (_l, len(_G2_9Y[_l]))
    _d_g2_9y[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen2/text_ItemsG2_{_l}.txt",
                       "26.10.18", file_sha(_f))
_EN9Y = _G2_9Y["en"]
assert _EN9Y[21] == "Max Elixer" and _EN9Y[65] == "Elixer" and _EN9Y[121] == "EnergyPowder" and _EN9Y[221] == "TM29"
_MAIL9Y = [158, *range(181, 190)]
assert [_EN9Y[_i] for _i in _MAIL9Y] == ["Flower Mail", "Surf Mail", "Litebluemail", "Portraitmail", "Lovely Mail",
                                        "Eon Mail", "Morph Mail", "Bluesky Mail", "Music Mail", "Mirage Mail"]

_LANGS9Y = [_l for _l in LANGS if any(_g == "gs" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9Y) == {"ja", "en", "fr", "de", "it", "es", "ko"}, _LANGS9Y

_STATE9Y = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G2\)|\(GS\)|\(GSC\))\s*$|\*+$")
def _nm9y(lang, i):
    v = _G2_9Y[lang][i] if lang in _G2_9Y and i < len(_G2_9Y[lang]) else None
    if not v or set(v) <= {"?"} or v.startswith("？"):
        return None
    return _STATE9Y.sub("", v) or None

assert not any(_STATE9Y.search(v) for _i in _pocket9y for _g in _G2_9Y.values() for v in [_g[_i]])

_idx2_9y = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "2":
        _idx2_9y[int(_r["game_index"])].append(int(_r["item_id"]))

def _map9y(i):
    nm = _EN9Y[i]
    if i == 21:
        # Élixir Max : PokeAPI associe l'index 21 à 40 (Élixir), qui est l'index 65
        assert sorted(set(_idx2_9y[i])) == [40]
        assert pk_items[41]["identifier"] == "max-elixir"
        assert _G2_9Y["ja"][21] == pk_item_names[41]["ja"]
        return 41
    if i == 121:
        # Poudrénergie : l'index 121 manque dans PokeAPI gén. 2, qui associe 34 à l'index 116 (Carte Bleue, Cristal)
        assert not _idx2_9y.get(i)
        assert sorted(set(pk_item_by_name.get(nname(nm), []))) == [34]
        return 34
    c = sorted(set(_idx2_9y.get(i, [])))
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

assert {i: sorted(set(_idx2_9y[i])) for i in _pocket9y if len(set(_idx2_9y[i])) > 1} == {221: [198, 333]}
assert _map9y(221) == 333 and _map9y(82) == 198
assert {_i: _map9y(_i) for _i in (7, 55, 68, 127, 133, 175)} == {7: 427, 55: 465, 68: 433, 127: 475, 133: 476, 175: 448}
assert [_map9y(_i) for _i in range(243, 250)] == list(range(397, 404))
_tm9y = 305
for _i in _list9y("Machine")[:50]:
    assert _map9y(_i) == _tm9y and _EN9Y[_i] == f"TM{_tm9y - 304:02d}", (_i, _tm9y)
    _tm9y += 1
assert _tm9y == 355
_BERRIES9Y = {74: 128, 78: 126, 79: 130, 80: 129, 83: 133, 84: 127, 109: 134, 150: 131, 173: 132, 174: 135}
assert {_i: _map9y(_i) for _i in _BERRIES9Y} == _BERRIES9Y
assert {_i: _map9y(_i) for _i in (157, 159, 160, 161, 164, 165, 166)} == {157: 452, 159: 450, 160: 449, 161: 453, 164: 454, 165: 451, 166: 455}
assert {_i: _map9y(_i) for _i in (60, 75, 104)} == {60: 1030, 75: 1029, 104: 228}

# contrôle par le nom anglais : seuls les noms gén. 2 différents du nom PokeAPI moderne sont attendus
_NAMEDIFF9Y = {13, 21, 51, 53, 55, 65, 74, 78, 79, 80, 83, 84, 89, 92, 93, 97, 99, 101, 104, 105, 109, 150, 173, 174}
assert {_i for _i in _pocket9y if _map9y(_i) is not None and nname(_EN9Y[_i]) != nname(pk_item_names[_map9y(_i)].get("en"))} == _NAMEDIFF9Y

_groups9y = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9y = []
for _i in sorted(_pocket9y):
    _pid = _map9y(_i)
    if _pid is None:
        _unmapped9y.append(_i)
        _groups9y[10000 + _i].append(_i)
    else:
        _groups9y[_pid].append(_i)
assert _unmapped9y == sorted([152, 167, 168, 170, 180, *_MAIL9Y]), _unmapped9y
assert len(_groups9y) == 217, len(_groups9y)
assert {k: v for k, v in _groups9y.items() if len(v) > 1} == {}
# aucun objet hors PokeAPI ne doit prendre un id déjà utilisé par PokeAPI ou par un objet existant
assert not any(10000 + _i in pk_items for _i in _unmapped9y)

def _slug9y(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

# même règle que 9x : catégorie déduite de la poche
_POCKET_CAT9Y = {"General": "loot", "Key": "event-items"}

_items9y = list(out["item"][1])
_have9y = {r[0] for r in _items9y}
_slugs9y = {r[1] for r in _items9y}
_before_items9y = {r[0]: tuple(r) for r in _items9y}
assert len(_have9y) == 2131, len(_have9y)

for _iid in sorted(_groups9y):
    if _iid in _have9y:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9y[_iid][0] not in _unmapped9y, f"lot 9y: id collision {_iid}"
        P9Y["items_existing"] += 1
        continue
    _idxs = sorted(_groups9y[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9y(_nm9y("en", _i0))
        _cat = _POCKET_CAT9Y[_pocket9y[_i0]]
        _obs = [("pkhex", _d_g2_9y["en"], nname(_nm9y("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _d_g2_9y["en"], nname(_nm9y("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9y, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9y, f"lot 9y: slug clash {_iid} {_slug}"
    _slugs9y.add(_slug)
    _items9y.append([_iid, _slug, _cat, None])
    _have9y.add(_iid)
    P9Y["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9y(_lang, _i0)
        if _v:
            _o.append(("pkhex", _d_g2_9y[_lang], _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9y, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9y: missing name {_iid} {_lang}"
        P9Y["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9y, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9y[r[0]] for r in out["item"][1] if r[0] in _before_items9y)
assert sum(P9Y[k] for k in ("items_existing", "items_added_pokeapi", "items_added_non_pokeapi")) == 217, dict(P9Y)
assert P9Y["items_existing"] == 200 and P9Y["items_added_pokeapi"] == 2 and P9Y["items_added_non_pokeapi"] == 15, dict(P9Y)
assert len(out["item"][1]) == 2131 + P9Y["items_added_pokeapi"] + P9Y["items_added_non_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (gs)
_price9y = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "3" and _r["purchase_price"]:
        _price9y[int(_r["item_id"])] = int(_r["purchase_price"])

_ig9y = list(out["item_game"][1])
_ig_before9y = [tuple(r) for r in _ig9y]
_seen9y = {(r[0], r[1]) for r in _ig9y}
assert len(_ig9y) == 8757, len(_ig9y)
for _iid in sorted(_groups9y):
    assert (_iid, "gs") not in _seen9y
    _idxs = sorted(_groups9y[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "gs")
    resolve("item_game", _rk, "*", [("pkhex", _d_is2_9y, True)])
    _price = _price9y.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9y, _price)])
        P9Y["price_known"] += 1
    _extra = {"pocket": _pocket9y[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9Y["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9y for _i in _idxs):
        _extra["unreleased"] = True
        P9Y["unreleased"] += 1
    _ig9y.append([_iid, "gs", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9y.add((_iid, "gs"))
    P9Y["item_game_gs_added"] += 1
assert [tuple(r) for r in _ig9y[:8757]] == _ig_before9y
_ig9y.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9y)

print("phase9y", json.dumps(dict(sorted(P9Y.items())), ensure_ascii=False))
