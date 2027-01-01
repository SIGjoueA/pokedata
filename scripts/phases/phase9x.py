# Lot 9x — chantier « objets jeu par jeu », lot #16 : tous les objets du sac de Pokémon Rouge Feu / Vert Feuille (frlg).
# Seul frlg est traité dans ce lot (pas frlgsw).
# Modèles : lots 9w (Émeraude) et 9v (Rubis / Saphir).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9w.
# Sources :
#   - PKHeX (rang 1) : ItemStorage3FRLG.cs (PKHeX.Core 26.10.18) : Key propre à Rouge Feu / Vert Feuille ; General,
#     Machine (CT + CS), Berry, Balls et la liste Unreleased repris statiquement de ItemStorage3RS.cs.
#     284 entrées, 284 index distincts ; aucun index dans deux poches.
#     Liste Unreleased = 5 (Safari Ball), 44 (Berry Juice) ; les deux sont dans le sac RFVF.
#     Le même fichier contient ItemStorage3FRLG_VC (réédition Switch), dont la liste Unreleased propre n'est pas utilisée.
#     Aucun index marqué « Illegal ». Ticketmystik 370 et Ticketaurora 371 sont des objets d'événement
#     (catégorie PokeAPI event-items), mais PKHeX ne les marque pas Unreleased.
#   - PKHeX (rang 1) : noms de la gén. 3, ressources text_ItemsG3_<langue>.txt (10 langues). Les index internes de la
#     gén. 3 diffèrent de la liste moderne (names_moves_items.json), qui n'est donc pas utilisée pour les noms.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 3), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 7 = Rouge Feu / Vert Feuille, prix d'achat).
# Règles :
#   - index gén. 3 → id PokeAPI par item_game_indices (gén. 3), contrôlé par le nom anglais.
#     Cherch'Objet 261 : PokeAPI donne deux ids en gén. 3, 465 (Dowsing Machine) et 476 (Basement Key, erreur d'index :
#     la Clé Sous-Sol est l'index 271) → 465, retenu par le nom (Cherch'Objet = nom français de 465 ; Itemfinder en gén. 3).
#     Colis Chen 349 : PokeAPI donne 436 (Parcel), dont les textes décrivent le colis de Sinnoh (aucun texte FRLG) ;
#     543 (oaks-parcel) n'a pas d'index PokeAPI, mais porte exactement le nom « Oak's Parcel » / « Colis Chen » et la
#     description de Rouge Feu / Vert Feuille → 543, l'objet propre à Kanto (même logique que la Clé Sous-Sol 271 → 931).
#     Lettres de gén. 3 121–132 → 515–526 ; Dent Océan 192 → 203, Écaille Océan 193 → 204, CS01–CS08 339–346 → 397–404.
#     Bicyclette 360 → 427 (bicycle), distincte de 919 (bike--green) et des Vélos de Course 527 et Cross 528 (absents de RFVF).
#     Carte Magnétique 355 → 475, Tri-Passe 367 → 553, Passe Prisme 368 → 554, Pokéflûte 350 → 544,
#     Passe Bateau 265 → 433 (Passe Bateau de Kanto ; 933 = Hoenn). Clé Sous-Sol 271 absente du sac RFVF.
#   - 284 index → 284 objets (aucun doublon d'état). Tous les objets existent dans PokeAPI.
#   - noms : PKHeX gén. 3 prioritaire (game-data), PokeAPI en complément ; aucun marqueur de nom dans le sac RFVF.
#     Règle du lot 9s : les noms sont génériques (translation.game_id vide) ; aucun nom propre à frlg n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer. RFVF n'existe que dans 6 langues :
#     ja, en, fr, de, it, es.
#   - item_game : game_id = 'frlg', game_index = index PKHeX gén. 3, price = prix d'achat PokeAPI RFVF si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 116 objets et 8 473 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9X = collections.Counter()

assert any(r[0] == "frlg" for r in out["game"][1])
_SRC9X = CACHE / "pkhex-src" / "ItemStorage3FRLG.cs"
_SRC9X_RS = CACHE / "pkhex-src" / "ItemStorage3RS.cs"
_TXT9X = _SRC9X.read_text(encoding="utf-8")
# Seule la classe ItemStorage3FRLG (GBA) est lue ; ItemStorage3FRLG_VC concerne la réédition Switch.
_TXT9X, _sep9x, _vc9x = _TXT9X.partition("public sealed class ItemStorage3FRLG_VC")
assert _sep9x
_TXT9X_RS = _SRC9X_RS.read_text(encoding="utf-8")
assert "public sealed class ItemStorage3FRLG : IItemStorage" in _TXT9X
assert "using static PKHeX.Core.ItemStorage3RS;" in _TXT9X
assert "public sealed class ItemStorage3RS : IItemStorage" in _TXT9X_RS
_d_is3frlg_9x = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage3FRLG.cs", "26.10.18", file_sha(_SRC9X))
_d_is3rs_9x = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage3RS.cs", "26.10.18", file_sha(_SRC9X_RS))
_d_pkitems_9x = pkdoc("items")
_d_pknames_9x = pkdoc("item_names")
_d_pkprices_9x = pkdoc("item_prices")

def _list9x(name):
    # Key est défini dans ItemStorage3FRLG.cs ; les autres listes et Unreleased viennent de ItemStorage3RS.cs
    _txt = _TXT9X if name == "Key" else _TXT9X_RS
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _txt, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9x: list {name} not found")

_POCKETS9X = [("General", "General", "Items"), ("Key", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Berry", "Berry", "Berries"), ("Balls", "Balls", "Balls")]
_selected9x = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(\w+),", _TXT9X))
assert {k: v for k, v in _selected9x.items() if k != "PCItems"} == {_t: _src for _src, _, _t in _POCKETS9X}, _selected9x
_pocket9x = {}
_entries9x = 0
for _src, _p, _ in _POCKETS9X:
    for _x in _list9x(_src):
        if _x == 0:
            continue
        _entries9x += 1
        if _x in _pocket9x:
            # un index présent dans deux poches ne compte qu'une fois
            raise AssertionError(f"lot 9x: index {_x} in two pockets")
        _pocket9x[_x] = _p
_unrel_all9x = set(_list9x("Unreleased"))
assert sorted(_unrel_all9x) == [5, 44], sorted(_unrel_all9x)
_unrel9x = _unrel_all9x & set(_pocket9x)
assert sorted(_unrel9x) == [5, 44], sorted(_unrel9x)
assert _entries9x == 284, _entries9x
assert len(_pocket9x) == 284, len(_pocket9x)
assert collections.Counter(_pocket9x.values()) == {"General": 139, "Key": 32, "Machine": 58, "Berry": 43, "Balls": 12}, \
    collections.Counter(_pocket9x.values())
assert "illegal" not in (_TXT9X + _TXT9X_RS).lower()
assert set(_pocket9x) - (set(_pocket9v) | set(_pocket9w)) == set(range(349, 370)) | {373, 374}
assert set(_pocket9w) - set(_pocket9x) == {259, 266, *range(268, 276), *range(278, 289), 375, 376}

def _rdtext9x(p):
    _b = p.read_bytes()
    if _b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return _b.decode("utf-16")
    return _b.decode("utf-8-sig")

_G3_9X = {}
_d_g3_9x = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_ItemsG3_{_l}.txt"
    _G3_9X[_l] = [_x.strip() for _x in _rdtext9x(_f).splitlines()]
    assert len(_G3_9X[_l]) == 377, (_l, len(_G3_9X[_l]))
    _d_g3_9x[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen3/text_ItemsG3_{_l}.txt",
                       "26.10.18", file_sha(_f))
_EN9X = _G3_9X["en"]
assert _EN9X[261] == "Itemfinder" and _EN9X[271] == "Basement Key" and _G3_9X["ja"][271] == "ちかのカギ"
assert [_EN9X[_i] for _i in range(121, 133)] == ["Orange Mail", "Harbor Mail", "Glitter Mail", "Mech Mail", "Wood Mail", "Wave Mail",
                                                "Bead Mail", "Shadow Mail", "Tropic Mail", "Dream Mail", "Fab Mail", "Retro Mail"]

_LANGS9X = [_l for _l in LANGS if any(_g == "frlg" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9X) == {"ja", "en", "fr", "de", "it", "es"}, _LANGS9X

_STATE9X = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G3\)|\(RS\)|\(RSE\)|\(FRLG\)|\(E\))\s*$")
def _nm9x(lang, i):
    v = _G3_9X[lang][i] if lang in _G3_9X and i < len(_G3_9X[lang]) else None
    if not v or set(v) <= {"?"} or v.startswith("？"):
        return None
    return _STATE9X.sub("", v) or None

assert not any(_STATE9X.search(v) for _i in _pocket9x for _g in _G3_9X.values() for v in [_g[_i]])

_idx3_9x = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "3":
        _idx3_9x[int(_r["game_index"])].append(int(_r["item_id"]))

def _map9x(i):
    nm = _EN9X[i]
    if i == 261:
        # Cherch'Objet : PokeAPI associe aussi 476 (Clé Sous-Sol) à l'index 261 en gén. 3
        assert sorted(set(_idx3_9x[i])) == [465, 476]
        return 465
    if i == 349:
        # Colis Chen : PokeAPI associe l'index 349 à 436 (Colis de Sinnoh) ; 543 est le Colis Chen de RFVF
        assert sorted(set(_idx3_9x[i])) == [436]
        assert sorted(set(pk_item_by_name.get(nname(nm), []))) == [543]
        assert pk_items[543]["identifier"] == "oaks-parcel"
        return 543
    c = sorted(set(_idx3_9x.get(i, [])))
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

assert all(len(set(_idx3_9x[_i])) == 1 for _i in _pocket9x if _i != 261)
assert [_map9x(_i) for _i in range(121, 133)] == list(range(515, 527))
assert _map9x(192) == 203 and _map9x(193) == 204
assert [_map9x(_i) for _i in range(339, 347)] == list(range(397, 405))
_KANTO9X = {265: 433, 349: 543, 350: 544, 351: 445, 352: 545, 353: 546, 354: 103, 355: 475, 356: 547,
            357: 101, 358: 102, 359: 548, 360: 427, 361: 419, 362: 420, 363: 549, 364: 550, 365: 551,
            366: 552, 367: 553, 368: 554, 369: 555, 370: 556, 371: 557, 372: 558, 373: 559, 374: 560}
assert {_i: _map9x(_i) for _i in _KANTO9X} == _KANTO9X
assert all(_map9x(_i) == _map9w(_i) for _i in set(_pocket9x) & set(_pocket9w))
assert all(_map9x(_i) == _map9v(_i) for _i in set(_pocket9x) & set(_pocket9v))

# contrôle par le nom anglais : seuls les noms gén. 3 différents du nom PokeAPI moderne sont attendus
_NAMEDIFF9X = {18, 76, 79, 225, 261}
assert {_i for _i in _pocket9x if nname(_EN9X[_i]) != nname(pk_item_names[_map9x(_i)].get("en"))} == _NAMEDIFF9X, \
    sorted(_i for _i in _pocket9x if nname(_EN9X[_i]) != nname(pk_item_names[_map9x(_i)].get("en")))

_groups9x = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9x = []
for _i in sorted(_pocket9x):
    _pid = _map9x(_i)
    if _pid is None:
        _unmapped9x.append(_i)
        _groups9x[10000 + _i].append(_i)
    else:
        _groups9x[_pid].append(_i)
assert _unmapped9x == [], _unmapped9x
assert len(_groups9x) == 284, len(_groups9x)
assert {k: v for k, v in _groups9x.items() if len(v) > 1} == {}
assert not any(_p >= 10000 for _p in _groups9x)

def _slug9x(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9X = {"General": "loot", "Key": "event-items"}

_items9x = list(out["item"][1])
_have9x = {r[0] for r in _items9x}
_slugs9x = {r[1] for r in _items9x}
_before_items9x = {r[0]: tuple(r) for r in _items9x}
assert len(_have9x) == 2116, len(_have9x)

for _iid in sorted(_groups9x):
    if _iid in _have9x:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9x[_iid][0] not in _unmapped9x, f"lot 9x: id collision {_iid}"
        P9X["items_existing"] += 1
        continue
    _idxs = sorted(_groups9x[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9x(_nm9x("en", _i0))
        _cat = _POCKET_CAT9X[_pocket9x[_i0]]
        _obs = [("pkhex", _d_g3_9x["en"], nname(_nm9x("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _d_g3_9x["en"], nname(_nm9x("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9x, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9x, f"lot 9x: slug clash {_iid} {_slug}"
    _slugs9x.add(_slug)
    _items9x.append([_iid, _slug, _cat, None])
    _have9x.add(_iid)
    P9X["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9x(_lang, _i0)
        if _v:
            _o.append(("pkhex", _d_g3_9x[_lang], _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9x, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9x: missing name {_iid} {_lang}"
        P9X["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9x, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9x[r[0]] for r in out["item"][1] if r[0] in _before_items9x)
assert P9X["items_existing"] + P9X["items_added_pokeapi"] == 284, dict(P9X)
assert P9X["items_existing"] == 269 and P9X["items_added_pokeapi"] == 15, dict(P9X)
assert len(out["item"][1]) == 2116 + P9X["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (frlg)
_price9x = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "7" and _r["purchase_price"]:
        _price9x[int(_r["item_id"])] = int(_r["purchase_price"])

_ig9x = list(out["item_game"][1])
_ig_before9x = [tuple(r) for r in _ig9x]
_seen9x = {(r[0], r[1]) for r in _ig9x}
assert len(_ig9x) == 8473, len(_ig9x)
for _iid in sorted(_groups9x):
    assert (_iid, "frlg") not in _seen9x
    _idxs = sorted(_groups9x[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "frlg")
    if _pocket9x[_i0] == "Key":
        resolve("item_game", _rk, "*", [("pkhex", _d_is3frlg_9x, True)])
    else:
        resolve("item_game", _rk, "*", [("pkhex", _d_is3frlg_9x, True), ("pkhex", _d_is3rs_9x, True)])
    _price = _price9x.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9x, _price)])
        P9X["price_known"] += 1
    _extra = {"pocket": _pocket9x[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9X["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9x for _i in _idxs):
        _extra["unreleased"] = True
        P9X["unreleased"] += 1
    _ig9x.append([_iid, "frlg", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9x.add((_iid, "frlg"))
    P9X["item_game_frlg_added"] += 1
assert [tuple(r) for r in _ig9x[:8473]] == _ig_before9x
_ig9x.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9x)

print("phase9x", json.dumps(dict(sorted(P9X.items())), ensure_ascii=False))
