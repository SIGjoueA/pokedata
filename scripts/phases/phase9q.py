# Lot 9q — chantier « objets jeu par jeu », lot #9 : tous les objets du sac de Pokémon Noir / Blanc (bw).
# Noir 2 / Blanc 2 (b2w2) est un lot à part et n'est pas traité ici (accord séparé requis).
# Modèles : lots 9p (Diamant Étincelant / Perle Scintillante), 9o (Rubis Oméga / Saphir Alpha) et 9n (X / Y).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9p.
# Sources :
#   - PKHeX (rang 1) : ItemStorage5.cs (PKHeX.Core 26.10.18), poches communes General, Machine, Medicine, Berry et liste Unreleased,
#     et ItemStorage5BW.cs, poche Key propre à Noir / Blanc. ItemStorage5B2W2.cs n'est pas utilisé.
#     492 entrées, 491 index distincts (Bonbon Rage 504 figure dans Key et dans Medicine : poche Medicine retenue,
#     comme en sm / usum / xy / oras / sw) ; liste Unreleased = 17 index. Aucun index marqué « Illegal ».
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne ; items_en.json (contexte gen5) identique
#     pour les 491 index.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 5 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 11 = Noir / Blanc, prix d'achat).
# Règles (identiques aux lots précédents) :
#   - index → id PokeAPI par item_game_indices (gén. 5), sinon par nom anglais ; en cas d'ambiguïté, le nom anglais tranche
#     (Écaille Océan 227 → 204, PokeAPI associant aussi par erreur 203 ; CT29 356 → 333, et non Clé Ascenseur 547).
#     Bicyclette 450 → 919 (bike--green), l'objet existant utilisé en xy et bdsp (PokeAPI gén. 5 donne 427 bicycle).
#   - CS01–CS06 420–425 → 397–402 ; CT93–CT95 618–620 → 659–661.
#   - nouvelle fusion : Vokit (F) 626 (xtransceiver--red 922 / xtransceiver--yellow 923) → 662 (xtransceiver, Vokit (M) 621).
#     Ce sont les deux variantes du même objet clé, remises selon le sexe du joueur ; mêmes noms dans les 10 langues.
#     Index 626 rangé dans extra.alt_game_indices. Courrier 1, 2 et 3 (623–625) restent distincts.
#   - 491 index → 490 objets (1 doublon fusionné). Tous les objets existent dans PokeAPI.
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs internes « (M) » et « (F) » retirés.
#   - item_game : game_id = 'bw', game_index = plus petit index PKHeX de l'objet, price = prix d'achat PokeAPI Noir / Blanc si connu,
#     extra = {"pocket": …} (+ unreleased pour les 17 index Unreleased).
# Les 2 019 objets et 5 587 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9Q = collections.Counter()

_SRC9Q = CACHE / "pkhex-src" / "ItemStorage5.cs"
_SRC9Q_BW = CACHE / "pkhex-src" / "ItemStorage5BW.cs"
_TXT9Q = _SRC9Q.read_text(encoding="utf-8")
_TXT9Q_BW = _SRC9Q_BW.read_text(encoding="utf-8")
assert "class ItemStorage5BW : ItemStorage5" in _TXT9Q_BW
assert not re.search(r"static ReadOnlySpan<ushort>\s+Key\b", _TXT9Q)
_d_is5_9q = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage5.cs", "26.10.18", file_sha(_SRC9Q))
_d_is5bw = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage5BW.cs", "26.10.18", file_sha(_SRC9Q_BW))
_EN9Q = json.load(open(DUMP / "items_en.json", encoding="utf-8"))["gen5"]
_d_pkitems_9q = pkdoc("items")
_d_pknames_9q = pkdoc("item_names")
_d_pkprices_9q = pkdoc("item_prices")

def _list9q(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9Q_BW if name == "Key" else _TXT9Q, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9q: list {name} not found")

_POCKETS9Q = ["General", "Key", "Machine", "Medicine", "Berry"]
_pocket9q = {}
_entries9q = 0
for _p in _POCKETS9Q:
    for _x in _list9q(_p):
        if _x == 0:
            continue
        _entries9q += 1
        if _x in _pocket9q:
            # Bonbon Rage : une seule fois, dans la poche Medicine retenue aux lots précédents
            assert (_x, _pocket9q[_x], _p) == (504, "Key", "Medicine"), f"lot 9q: index {_x} in two pockets"
            P9Q["cross_pocket_duplicates"] += 1
        _pocket9q[_x] = _p
_unrel9q = set(_list9q("Unreleased"))
assert _entries9q == 492, _entries9q
assert len(_pocket9q) == 491, len(_pocket9q)
assert collections.Counter(_pocket9q.values()) == {"General": 261, "Key": 18, "Machine": 101, "Medicine": 47, "Berry": 64}, \
    collections.Counter(_pocket9q.values())
assert sorted(_unrel9q) == [5, 16, *range(260, 265), *range(492, 501), 576], sorted(_unrel9q)
assert _unrel9q <= set(_pocket9q)
assert "illegal" not in (_TXT9Q + _TXT9Q_BW).lower()
# objets clé propres à Noir 2 / Blanc 2 exclus
assert all(_i not in _pocket9q for _i in (453, 458, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638))

# index moderne → id PokeAPI (génération 5)
_idx5_9q = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "5":
        _idx5_9q[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9Q = NMI["en"]["items"]
assert all(_EN9Q[_i] == _MODERN9Q[_i] for _i in _pocket9q)

_STATE9Q = re.compile(r"\s*(?:\([1-4]\)|\([MF]\))\s*$")
def _nm9q(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9Q.sub("", v) if v else None

def _map9q(i):
    nm = _MODERN9Q[i]
    if i == 450:
        # Bicyclette : réutilise l'objet existant 919 de xy et bdsp
        assert sorted(set(_idx5_9q[i])) == [427]
        return 919
    if i == 626:
        # Vokit (F) → Vokit (621)
        assert sorted(set(_idx5_9q[i])) == [922, 923]
        return 662
    c = sorted(set(_idx5_9q.get(i, [])))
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

_ALIAS9Q = {723: 2279, 925: 671}          # Baie Selro → 2279 ; Pointeau ADN (2) → 671
assert sorted(set(_idx5_9q[227])) == [203, 204] and _map9q(227) == 204 and _map9q(226) == 203
assert sorted(set(_idx5_9q[356])) == [333, 547] and _map9q(356) == 333
assert [_map9q(_i) for _i in range(420, 426)] == list(range(397, 403))
assert [_map9q(_i) for _i in (618, 619, 620)] == [659, 660, 661]
assert _map9q(621) == 662
assert all(_nm9q(_l, 621) == _nm9q(_l, 626) for _l in LANGS)

_groups9q = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9q = []
for _i in sorted(_pocket9q):
    _pid = _map9q(_i)
    if _pid is None:
        _unmapped9q.append(_i)
        _groups9q[10000 + _i].append(_i)
    else:
        _groups9q[_ALIAS9Q.get(_pid, _pid)].append(_i)
assert _unmapped9q == [], _unmapped9q
assert len(_groups9q) == 490, len(_groups9q)
assert {k: v for k, v in _groups9q.items() if len(v) > 1} == {662: [621, 626]}
assert not any(_p in _groups9q for _p in (427, 547, 723, 922, 923, 925))
assert all(_pocket9q[_v[0]] == _pocket9q[_v[-1]] for _v in _groups9q.values())

_items9q = list(out["item"][1])
_have9q = {r[0] for r in _items9q}
_slugs9q = {r[1] for r in _items9q}
_before_items9q = {r[0]: tuple(r) for r in _items9q}
assert len(_have9q) == 2019, len(_have9q)

for _iid in sorted(_groups9q):
    if _iid in _have9q:
        P9Q["items_existing"] += 1
        continue
    assert _iid < 10000, _iid
    _idxs = sorted(_groups9q[_iid])
    _i0 = _idxs[0]
    _slug = pk_items[_iid]["identifier"]
    _cat = pk_icat.get(pk_items[_iid]["category_id"])
    _obs = [("pkhex", d_nmi, nname(_nm9q("en", _i0)))]
    if pk_item_names[_iid].get("en"):
        _obs.append(("pokeapi", _d_pkitems_9q, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9q, f"lot 9q: slug clash {_iid} {_slug}"
    _slugs9q.add(_slug)
    _items9q.append([_iid, _slug, _cat, None])
    _have9q.add(_iid)
    P9Q["items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9q(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9q, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9q: missing name {_iid} {_lang}"
        P9Q["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9q, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9q[r[0]] for r in out["item"][1] if r[0] in _before_items9q)
assert P9Q["items_existing"] + P9Q["items_added_pokeapi"] == 490, dict(P9Q)
assert P9Q["items_existing"] == 463 and P9Q["items_added_pokeapi"] == 27, dict(P9Q)
assert len(out["item"][1]) == 2019 + P9Q["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (bw)
_price9q = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "11" and _r["purchase_price"]:
        _price9q[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9Q = {2279: 723}

_ig9q = list(out["item_game"][1])
_ig_before9q = [tuple(r) for r in _ig9q]
_seen9q = {(r[0], r[1]) for r in _ig9q}
assert len(_ig9q) == 5587, len(_ig9q)
for _iid in sorted(_groups9q):
    assert (_iid, "bw") not in _seen9q
    _idxs = sorted(_groups9q[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "bw")
    resolve("item_game", _rk, "*", [("pkhex", _d_is5bw if _pocket9q[_i0] == "Key" else _d_is5_9q, True)])
    _price = _price9q.get(_PRICE_ALIAS9Q.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9q, _price)])
        P9Q["price_known"] += 1
    _extra = {"pocket": _pocket9q[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9Q["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9q for _i in _idxs):
        _extra["unreleased"] = True
        P9Q["unreleased"] += 1
    _ig9q.append([_iid, "bw", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9q.add((_iid, "bw"))
    P9Q["item_game_bw_added"] += 1
assert [tuple(r) for r in _ig9q[:5587]] == _ig_before9q
_ig9q.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9q)

print("phase9q", json.dumps(dict(sorted(P9Q.items())), ensure_ascii=False))
