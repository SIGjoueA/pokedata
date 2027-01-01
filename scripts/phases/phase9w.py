# Lot 9w — chantier « objets jeu par jeu », lot #15 : tous les objets du sac de Pokémon Émeraude (e).
# Seul e est traité dans ce lot (frlg : lot suivant).
# Modèles : lots 9v (Rubis / Saphir) et 9t (Platine).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9v.
# Sources :
#   - PKHeX (rang 1) : ItemStorage3E.cs (PKHeX.Core 26.10.18) : Key propre à Émeraude ; General (poche general),
#     Machine (CT + CS), Berry, Balls et la liste Unreleased repris statiquement de ItemStorage3RS.cs.
#     284 entrées, 284 index distincts ; aucun index dans deux poches.
#     Liste Unreleased = 5 (Safari Ball), 44 (Berry Juice) ; les deux sont dans le sac E.
#     Aucun index marqué « Illegal ». Ticketmystik 370, Ticketaurora 371 et Vieillecarte 376 sont des objets
#     d'événement (catégorie PokeAPI event-items), mais PKHeX ne les marque pas Unreleased.
#     Par rapport à RS : ajoute 370, 371, 372, 375, 376 ; retire 276 (Gemme Rouge) et 277 (Gemme Bleue).
#   - PKHeX (rang 1) : noms de la gén. 3, ressources text_ItemsG3_<langue>.txt (10 langues). Les index internes de la
#     gén. 3 diffèrent de la liste moderne (names_moves_items.json), qui n'est donc pas utilisée pour les noms.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 3), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 6 = Émeraude, prix d'achat).
# Règles :
#   - index gén. 3 → id PokeAPI par item_game_indices (gén. 3), contrôlé par le nom anglais.
#     Cherch'Objet 261 : PokeAPI donne deux ids en gén. 3, 465 (Dowsing Machine) et 476 (Basement Key, erreur d'index :
#     la Clé Sous-Sol est l'index 271) → 465, retenu par le nom (Cherch'Objet = nom français de 465 ; Itemfinder en gén. 3).
#     Clé Sous-Sol 271 : absente de item_game_indices gén. 3 ; le nom anglais « Basement Key » correspond à 476, 921 et 931 ;
#     931 (basement-key--new-mauville) est retenu, la clé propre à Hoenn, comme au lot 9v ;
#     son nom japonais gén. 3 « ちかのカギ » est celui de 931 (476 et 921 : « ちかのかぎ »).
#     Lettres de gén. 3 121–132 → 515–526 ; Dent Océan 192 → 203, Écaille Océan 193 → 204, CS01–CS08 339–346 → 397–404.
#     Vélo de Course 259 → 527 et Vélo Cross 272 → 528 (objets distincts de la Bicyclette 919).
#     Clé du Hangar 285 → 440 (PokeAPI gén. 3), comme en RS.
#     Objets supplémentaires d'Émeraude : 370 → 556, 371 → 557, 372 → 558, 375 → 561, 376 → 562.
#   - 284 index → 284 objets (aucun doublon d'état). Tous les objets existent dans PokeAPI.
#   - noms : PKHeX gén. 3 prioritaire (game-data), PokeAPI en complément ; aucun marqueur de nom dans le sac E.
#     Règle du lot 9s : les noms sont génériques (translation.game_id vide) ; aucun nom propre à e n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer. Émeraude n'existe que dans 6 langues :
#     ja, en, fr, de, it, es.
#   - item_game : game_id = 'e', game_index = index PKHeX gén. 3, price = prix d'achat PokeAPI Émeraude si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 111 objets et 8 189 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9W = collections.Counter()

assert any(r[0] == "e" for r in out["game"][1])
_SRC9W = CACHE / "pkhex-src" / "ItemStorage3E.cs"
_SRC9W_RS = CACHE / "pkhex-src" / "ItemStorage3RS.cs"
_TXT9W = _SRC9W.read_text(encoding="utf-8")
_TXT9W_RS = _SRC9W_RS.read_text(encoding="utf-8")
assert "public sealed class ItemStorage3E : IItemStorage" in _TXT9W
assert "using static PKHeX.Core.ItemStorage3RS;" in _TXT9W
assert "public sealed class ItemStorage3RS : IItemStorage" in _TXT9W_RS
_d_is3e_9w = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage3E.cs", "26.10.18", file_sha(_SRC9W))
_d_is3rs_9w = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage3RS.cs", "26.10.18", file_sha(_SRC9W_RS))
_d_pkitems_9w = pkdoc("items")
_d_pknames_9w = pkdoc("item_names")
_d_pkprices_9w = pkdoc("item_prices")

def _list9w(name):
    # Key est défini dans ItemStorage3E.cs ; les autres listes et Unreleased viennent de ItemStorage3RS.cs
    _txt = _TXT9W if name == "Key" else _TXT9W_RS
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _txt, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9w: list {name} not found")

_POCKETS9W = [("General", "General", "Items"), ("Key", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Berry", "Berry", "Berries"), ("Balls", "Balls", "Balls")]
_selected9w = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(\w+),", _TXT9W))
assert {k: v for k, v in _selected9w.items() if k != "PCItems"} == {_t: _src for _src, _, _t in _POCKETS9W}, _selected9w
_pocket9w = {}
_entries9w = 0
for _src, _p, _ in _POCKETS9W:
    for _x in _list9w(_src):
        if _x == 0:
            continue
        _entries9w += 1
        if _x in _pocket9w:
            # un index présent dans deux poches ne compte qu'une fois
            raise AssertionError(f"lot 9w: index {_x} in two pockets")
        _pocket9w[_x] = _p
_unrel_all9w = set(_list9w("Unreleased"))
assert sorted(_unrel_all9w) == [5, 44], sorted(_unrel_all9w)
_unrel9w = _unrel_all9w & set(_pocket9w)
assert sorted(_unrel9w) == [5, 44], sorted(_unrel9w)
assert _entries9w == 284, _entries9w
assert len(_pocket9w) == 284, len(_pocket9w)
assert collections.Counter(_pocket9w.values()) == {"General": 139, "Key": 32, "Machine": 58, "Berry": 43, "Balls": 12}, \
    collections.Counter(_pocket9w.values())
assert "illegal" not in (_TXT9W + _TXT9W_RS).lower()
assert set(_pocket9w) - set(_pocket9v) == {370, 371, 372, 375, 376}
assert set(_pocket9v) - set(_pocket9w) == {276, 277}

def _rdtext9w(p):
    _b = p.read_bytes()
    if _b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return _b.decode("utf-16")
    return _b.decode("utf-8-sig")

_G3_9W = {}
_d_g3_9w = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_ItemsG3_{_l}.txt"
    _G3_9W[_l] = [_x.strip() for _x in _rdtext9w(_f).splitlines()]
    assert len(_G3_9W[_l]) == 377, (_l, len(_G3_9W[_l]))
    _d_g3_9w[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen3/text_ItemsG3_{_l}.txt",
                       "26.10.18", file_sha(_f))
_EN9W = _G3_9W["en"]
assert _EN9W[261] == "Itemfinder" and _EN9W[271] == "Basement Key" and _G3_9W["ja"][271] == "ちかのカギ"
assert [_EN9W[_i] for _i in range(121, 133)] == ["Orange Mail", "Harbor Mail", "Glitter Mail", "Mech Mail", "Wood Mail", "Wave Mail",
                                                "Bead Mail", "Shadow Mail", "Tropic Mail", "Dream Mail", "Fab Mail", "Retro Mail"]

_LANGS9W = [_l for _l in LANGS if any(_g == "e" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9W) == {"ja", "en", "fr", "de", "it", "es"}, _LANGS9W

_STATE9W = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G3\)|\(RS\)|\(RSE\)|\(FRLG\)|\(E\))\s*$")
def _nm9w(lang, i):
    v = _G3_9W[lang][i] if lang in _G3_9W and i < len(_G3_9W[lang]) else None
    if not v or set(v) <= {"?"} or v.startswith("？"):
        return None
    return _STATE9W.sub("", v) or None

assert not any(_STATE9W.search(v) for _i in _pocket9w for _g in _G3_9W.values() for v in [_g[_i]])

_idx3_9w = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "3":
        _idx3_9w[int(_r["game_index"])].append(int(_r["item_id"]))

def _map9w(i):
    nm = _EN9W[i]
    if i == 261:
        # Cherch'Objet : PokeAPI associe aussi 476 (Clé Sous-Sol) à l'index 261 en gén. 3
        assert sorted(set(_idx3_9w[i])) == [465, 476]
        return 465
    if i == 271:
        # Clé Sous-Sol : absente de item_game_indices gén. 3 ; clé de New Mauville, propre à Hoenn
        assert 271 not in _idx3_9w
        assert sorted(set(pk_item_by_name.get(nname(nm), []))) == [476, 921, 931]
        return 931
    c = sorted(set(_idx3_9w.get(i, [])))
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

assert all(len(set(_idx3_9w[_i])) == 1 for _i in _pocket9w if _i not in (261, 271))
assert [_map9w(_i) for _i in range(121, 133)] == list(range(515, 527))
assert _map9w(192) == 203 and _map9w(193) == 204
assert [_map9w(_i) for _i in range(339, 347)] == list(range(397, 405))
assert _map9w(259) == 527 and _map9w(272) == 528
assert {370: _map9w(370), 371: _map9w(371), 372: _map9w(372), 375: _map9w(375), 376: _map9w(376)} == {
    370: 556, 371: 557, 372: 558, 375: 561, 376: 562}
assert _map9w(285) == 440
# contrôle par le nom anglais : seuls les noms gén. 3 différents du nom PokeAPI moderne sont attendus
_NAMEDIFF9W = {18, 76, 79, 225, 261}
assert {_i for _i in _pocket9w if nname(_EN9W[_i]) != nname(pk_item_names[_map9w(_i)].get("en"))} == _NAMEDIFF9W, \
    sorted(_i for _i in _pocket9w if nname(_EN9W[_i]) != nname(pk_item_names[_map9w(_i)].get("en")))

_groups9w = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9w = []
for _i in sorted(_pocket9w):
    _pid = _map9w(_i)
    if _pid is None:
        _unmapped9w.append(_i)
        _groups9w[10000 + _i].append(_i)
    else:
        _groups9w[_pid].append(_i)
assert _unmapped9w == [], _unmapped9w
assert len(_groups9w) == 284, len(_groups9w)
assert {k: v for k, v in _groups9w.items() if len(v) > 1} == {}
assert not any(_p >= 10000 for _p in _groups9w)

def _slug9w(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9W = {"General": "loot", "Key": "event-items"}

_items9w = list(out["item"][1])
_have9w = {r[0] for r in _items9w}
_slugs9w = {r[1] for r in _items9w}
_before_items9w = {r[0]: tuple(r) for r in _items9w}
assert len(_have9w) == 2111, len(_have9w)

for _iid in sorted(_groups9w):
    if _iid in _have9w:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9w[_iid][0] not in _unmapped9w, f"lot 9w: id collision {_iid}"
        P9W["items_existing"] += 1
        continue
    _idxs = sorted(_groups9w[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9w(_nm9w("en", _i0))
        _cat = _POCKET_CAT9W[_pocket9w[_i0]]
        _obs = [("pkhex", _d_g3_9w["en"], nname(_nm9w("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _d_g3_9w["en"], nname(_nm9w("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9w, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9w, f"lot 9w: slug clash {_iid} {_slug}"
    _slugs9w.add(_slug)
    _items9w.append([_iid, _slug, _cat, None])
    _have9w.add(_iid)
    P9W["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9w(_lang, _i0)
        if _v:
            _o.append(("pkhex", _d_g3_9w[_lang], _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9w, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9w: missing name {_iid} {_lang}"
        P9W["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9w, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9w[r[0]] for r in out["item"][1] if r[0] in _before_items9w)
assert P9W["items_existing"] + P9W["items_added_pokeapi"] == 284, dict(P9W)
assert P9W["items_existing"] == 279 and P9W["items_added_pokeapi"] == 5, dict(P9W)
assert len(out["item"][1]) == 2111 + P9W["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (e)
_price9w = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "6" and _r["purchase_price"]:
        _price9w[int(_r["item_id"])] = int(_r["purchase_price"])

_ig9w = list(out["item_game"][1])
_ig_before9w = [tuple(r) for r in _ig9w]
_seen9w = {(r[0], r[1]) for r in _ig9w}
assert len(_ig9w) == 8189, len(_ig9w)
for _iid in sorted(_groups9w):
    assert (_iid, "e") not in _seen9w
    _idxs = sorted(_groups9w[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "e")
    if _pocket9w[_i0] == "Key":
        resolve("item_game", _rk, "*", [("pkhex", _d_is3e_9w, True)])
    else:
        resolve("item_game", _rk, "*", [("pkhex", _d_is3e_9w, True), ("pkhex", _d_is3rs_9w, True)])
    _price = _price9w.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9w, _price)])
        P9W["price_known"] += 1
    _extra = {"pocket": _pocket9w[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9W["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9w for _i in _idxs):
        _extra["unreleased"] = True
        P9W["unreleased"] += 1
    _ig9w.append([_iid, "e", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9w.add((_iid, "e"))
    P9W["item_game_e_added"] += 1
assert [tuple(r) for r in _ig9w[:8189]] == _ig_before9w
_ig9w.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9w)

print("phase9w", json.dumps(dict(sorted(P9W.items())), ensure_ascii=False))
