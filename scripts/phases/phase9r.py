# Lot 9r — chantier « objets jeu par jeu », lot #10 : tous les objets du sac de Pokémon Noir 2 / Blanc 2 (b2w2).
# Seul b2w2 est traité dans ce lot.
# Modèles : lots 9q (Noir / Blanc) et 9p (Diamant Étincelant / Perle Scintillante).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9q.
# Sources :
#   - PKHeX (rang 1) : ItemStorage5.cs (PKHeX.Core 26.10.18), poches communes General, Machine, Medicine, Berry et liste Unreleased,
#     et ItemStorage5B2W2.cs, poche Key propre à Noir 2 / Blanc 2.
#     500 entrées, 499 index distincts (Bonbon Rage 504 figure dans Key et dans Medicine : poche Medicine retenue,
#     comme en bw / sm / usum / xy / oras / sw) ; liste Unreleased = 17 index. Aucun index marqué « Illegal ».
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne ; items_en.json (contexte gen5) identique
#     pour les 499 index.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 5 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 14 = Noir 2 / Blanc 2, prix d'achat).
# Règles (identiques aux lots précédents) :
#   - index → id PokeAPI par item_game_indices (gén. 5), sinon par nom anglais ; en cas d'ambiguïté, le nom anglais tranche
#     (Écaille Océan 227 → 204, PokeAPI associant aussi par erreur 203 ; CT29 356 → 333, et non Clé Ascenseur 547).
#     Bicyclette 450 → 919 (bike--green), l'objet existant utilisé en bw / xy et bdsp (PokeAPI gén. 5 donne 427 bicycle).
#     Plume Lune 453 → 430 (lunar-wing), existant : PokeAPI donne un seul id pour cet index (nom renommé dans les jeux suivants).
#     Pointeau ADN 628 → 671, et non 924 (dna-splicers--merge), par le nom anglais.
#   - CS01–CS06 420–425 → 397–402 ; CT93–CT95 618–620 → 659–661.
#   - fusions déjà établies : Vokit (F) 626 (xtransceiver--red 922 / xtransceiver--yellow 923) → 662 (xtransceiver, Vokit (M) 621) ;
#     Pointeau ADN (2) 629 (925 dna-splicers--split) → 671 (Pointeau ADN 628).
#   - nouvelle fusion : Objet Trouvé (F) 637 (927 dropped-item--yellow) → 679 (dropped-item, Objet Trouvé (M) 636 ;
#     PokeAPI associe aussi 926 dropped-item--red à 636). Comme Vokit, ce sont deux variantes du même objet clé selon le sexe
#     du joueur ; mêmes noms dans les 10 langues. Index 637 rangé dans extra.alt_game_indices.
#   - Mouchoir Sale 634 → 677 (grubby-hanky) ; distinct de 12613 (dirty-scarf, za), qui a le même nom français seulement.
#   - Miroir Sacré 638 → 681 (reveal-glass), sur lequel s'appuie la correction Avatar du lot 9n.
#   - 499 index → 496 objets (3 doublons fusionnés). Tous les objets existent dans PokeAPI.
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs internes « (M) », « (F) », « (2) » et « (G5) » retirés.
#   - item_game : game_id = 'b2w2', game_index = plus petit index PKHeX de l'objet, price = prix d'achat PokeAPI Noir 2 / Blanc 2 si connu,
#     extra = {"pocket": …} (+ unreleased pour les 17 index Unreleased).
# Les 2 046 objets et 6 077 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9R = collections.Counter()

_SRC9R = CACHE / "pkhex-src" / "ItemStorage5.cs"
_SRC9R_B2W2 = CACHE / "pkhex-src" / "ItemStorage5B2W2.cs"
_TXT9R = _SRC9R.read_text(encoding="utf-8")
_TXT9R_B2W2 = _SRC9R_B2W2.read_text(encoding="utf-8")
assert "class ItemStorage5B2W2 : ItemStorage5" in _TXT9R_B2W2
assert not re.search(r"static ReadOnlySpan<ushort>\s+Key\b", _TXT9R)
_d_is5_9r = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage5.cs", "26.10.18", file_sha(_SRC9R))
_d_is5b2w2 = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage5B2W2.cs", "26.10.18", file_sha(_SRC9R_B2W2))
_EN9R = json.load(open(DUMP / "items_en.json", encoding="utf-8"))["gen5"]
_d_pkitems_9r = pkdoc("items")
_d_pknames_9r = pkdoc("item_names")
_d_pkprices_9r = pkdoc("item_prices")

def _list9r(name):
    _src = _TXT9R_B2W2 if name == "Key" else _TXT9R
    # accepte aussi la forme décompilée « new ushort[N] { … } »
    _src = re.sub(r"new ushort\[\d+\]\s*(?=\{)", "", _src)
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _src, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9r: list {name} not found")

_POCKETS9R = ["General", "Key", "Machine", "Medicine", "Berry"]
_pocket9r = {}
_entries9r = 0
for _p in _POCKETS9R:
    for _x in _list9r(_p):
        if _x == 0:
            continue
        _entries9r += 1
        if _x in _pocket9r:
            # Bonbon Rage : une seule fois, dans la poche Medicine retenue aux lots précédents
            assert (_x, _pocket9r[_x], _p) == (504, "Key", "Medicine"), f"lot 9r: index {_x} in two pockets"
            P9R["cross_pocket_duplicates"] += 1
        _pocket9r[_x] = _p
_unrel9r = set(_list9r("Unreleased"))
assert _entries9r == 500, _entries9r
assert len(_pocket9r) == 499, len(_pocket9r)
assert collections.Counter(_pocket9r.values()) == {"General": 261, "Key": 26, "Machine": 101, "Medicine": 47, "Berry": 64}, \
    collections.Counter(_pocket9r.values())
assert sorted(_unrel9r) == [5, 16, *range(260, 265), *range(492, 501), 576], sorted(_unrel9r)
assert _unrel9r <= set(_pocket9r)
assert "illegal" not in (_TXT9R + _TXT9R_B2W2).lower()
# objets clé propres à Noir / Blanc absents de Noir 2 / Blanc 2 ; Miroir Sacré présent
assert all(_i not in _pocket9r for _i in (533, 574, 579, 623, 624, 625))
assert _pocket9r.get(638) == "Key"

# index moderne → id PokeAPI (génération 5)
_idx5_9r = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "5":
        _idx5_9r[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9R = NMI["en"]["items"]
assert all(_EN9R[_i] == _MODERN9R[_i] for _i in _pocket9r)

_STATE9R = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G5\))\s*$")
def _nm9r(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9R.sub("", v) if v else None

def _map9r(i):
    nm = _MODERN9R[i]
    if i == 450:
        # Bicyclette : réutilise l'objet existant 919 de xy et bdsp
        assert sorted(set(_idx5_9r[i])) == [427]
        return 919
    if i == 626:
        # Vokit (F) → Vokit (621)
        assert sorted(set(_idx5_9r[i])) == [922, 923]
        return 662
    c = sorted(set(_idx5_9r.get(i, [])))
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

_ALIAS9R = {723: 2279, 925: 671, 927: 679}  # Baie Selro → 2279 ; Pointeau ADN (2) → 671 ; Objet Trouvé (F) 927 → 679
assert sorted(set(_idx5_9r[227])) == [203, 204] and _map9r(227) == 204 and _map9r(226) == 203
assert sorted(set(_idx5_9r[356])) == [333, 547] and _map9r(356) == 333
assert [_map9r(_i) for _i in range(420, 426)] == list(range(397, 403))
assert [_map9r(_i) for _i in (618, 619, 620)] == [659, 660, 661]
assert _map9r(621) == 662
assert sorted(set(_idx5_9r[628])) == [671, 924] and _map9r(628) == 671 and _map9r(629) == 925
assert sorted(set(_idx5_9r[636])) == [679, 926] and _map9r(636) == 679 and _map9r(637) == 927
assert _map9r(453) == 430 and _map9r(638) == 681
assert all(_nm9r(_l, 628) == _nm9r(_l, 629) for _l in LANGS)
assert all(_nm9r(_l, 636) == _nm9r(_l, 637) for _l in LANGS)
assert all(_nm9r(_l, 621) == _nm9r(_l, 626) for _l in LANGS)

_groups9r = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9r = []
for _i in sorted(_pocket9r):
    _pid = _map9r(_i)
    if _pid is None:
        _unmapped9r.append(_i)
        _groups9r[10000 + _i].append(_i)
    else:
        _groups9r[_ALIAS9R.get(_pid, _pid)].append(_i)
assert _unmapped9r == [], _unmapped9r
assert len(_groups9r) == 496, len(_groups9r)
assert {k: v for k, v in _groups9r.items() if len(v) > 1} == {662: [621, 626], 671: [628, 629], 679: [636, 637]}
assert not any(_p in _groups9r for _p in (427, 547, 723, 922, 923, 924, 925, 926, 927))
assert all(_pocket9r[_v[0]] == _pocket9r[_v[-1]] for _v in _groups9r.values())

def _slug9r(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9R = {"Treasure": "loot", "Key": "event-items"}

_items9r = list(out["item"][1])
_have9r = {r[0] for r in _items9r}
_slugs9r = {r[1] for r in _items9r}
_before_items9r = {r[0]: tuple(r) for r in _items9r}
assert len(_have9r) == 2046, len(_have9r)

for _iid in sorted(_groups9r):
    if _iid in _have9r:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9r[_iid][0] not in _unmapped9r, f"lot 9r: id collision {_iid}"
        P9R["items_existing"] += 1
        continue
    _idxs = sorted(_groups9r[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9r(_nm9r("en", _i0))
        _cat = _POCKET_CAT9R[_pocket9r[_i0]]
        _obs = [("pkhex", d_nmi, nname(_nm9r("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", d_nmi, nname(_nm9r("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9r, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9r, f"lot 9r: slug clash {_iid} {_slug}"
    _slugs9r.add(_slug)
    _items9r.append([_iid, _slug, _cat, None])
    _have9r.add(_iid)
    P9R["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9r(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9r, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9r: missing name {_iid} {_lang}"
        P9R["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9r, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9r[r[0]] for r in out["item"][1] if r[0] in _before_items9r)
assert P9R["items_existing"] + P9R["items_added_pokeapi"] == 496, dict(P9R)
assert P9R["items_existing"] == 489 and P9R["items_added_pokeapi"] == 7, dict(P9R)
assert len(out["item"][1]) == 2046 + P9R["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (b2w2)
_price9r = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "14" and _r["purchase_price"]:
        _price9r[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9R = {2279: 723}

_ig9r = list(out["item_game"][1])
_ig_before9r = [tuple(r) for r in _ig9r]
_seen9r = {(r[0], r[1]) for r in _ig9r}
assert len(_ig9r) == 6077, len(_ig9r)
for _iid in sorted(_groups9r):
    assert (_iid, "b2w2") not in _seen9r
    _idxs = sorted(_groups9r[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "b2w2")
    resolve("item_game", _rk, "*", [("pkhex", _d_is5b2w2 if _pocket9r[_i0] == "Key" else _d_is5_9r, True)])
    _price = _price9r.get(_PRICE_ALIAS9R.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9r, _price)])
        P9R["price_known"] += 1
    _extra = {"pocket": _pocket9r[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9R["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9r for _i in _idxs):
        _extra["unreleased"] = True
        P9R["unreleased"] += 1
    _ig9r.append([_iid, "b2w2", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9r.add((_iid, "b2w2"))
    P9R["item_game_b2w2_added"] += 1
assert [tuple(r) for r in _ig9r[:6077]] == _ig_before9r
_ig9r.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9r)

print("phase9r", json.dumps(dict(sorted(P9R.items())), ensure_ascii=False))
