# Lot 9p — chantier « objets jeu par jeu », lot #8 : tous les objets du sac de Pokémon Diamant Étincelant / Perle Scintillante (bdsp).
# Modèles : lot 9o (Rubis Oméga / Saphir Alpha) et lot 9e (Légendes Z-A, objets hors PokeAPI). Seul bdsp est traité.
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9o.
# Sources :
#   - PKHeX (rang 1) : ItemStorage8BDSP.cs (PKHeX.Core 26.10.18), 8 poches General, Balls, Battle, Key, Medicine, Berry,
#     Treasure, Machine ; 472 entrées, 472 index distincts ; liste Unreleased = 15 index.
#     DisallowHeldTreasure n'est pas une poche. Aucun index marqué « Illegal ».
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne ; items_en.json (contexte gen8b)
#     pour les noms anglais propres à BDSP.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 8 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 23 = Diamant Étincelant / Perle Scintillante, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 8), sinon par nom anglais ; alias canoniques des lots précédents
#     (Baie Selro 686 → 723 → 2279). Bicyclette 450 → 919 (bike--green), par le nom anglais, comme en xy.
#   - CS01–CS08 420–427 → 397–404. CS07 426 et CS08 427 n'ont pas de correspondance en gén. 8 : id PokeAPI du même objet
#     par le nom anglais (identique à la gén. 4). Dans BDSP, ces anciennes CS s'appellent CT93–CT100 ; elles sont distinctes
#     des CT93–CT100 des jeux suivants (659–661, 745–749). Note dans extra.note.
#   - objets hors PokeAPI (1808–1822) : aucun équivalent dans PokeAPI ni dans item ; règle générale id = 10000 + index PKHeX
#     moderne → 11808–11822 ; slug kebab-case du nom anglais ; catégorie dérivée de la poche (Treasure → loot, Key → event-items).
#   - 472 index → 472 objets (aucun doublon d'état dans le sac BDSP).
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs internes « (G4) », « (HG/SS) », « (DPPt) »
#     et « (Pt) » retirés.
#   - item_game : game_id = 'bdsp', game_index = plus petit index PKHeX de l'objet, price = prix d'achat PokeAPI BDSP si connu,
#     extra = {"pocket": …} (+ unreleased pour les 15 index Unreleased).
# Les 1 983 objets et 5 115 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9P = collections.Counter()

_SRC9P = CACHE / "pkhex-src" / "ItemStorage8BDSP.cs"
_TXT9P = _SRC9P.read_text(encoding="utf-8")
_d_is8bdsp = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage8BDSP.cs", "26.10.18", file_sha(_SRC9P))
_SRC9P_EN = DUMP / "items_en.json"
_d_en8bdsp = doc("pkhex", f"{PKXREV} · GameInfo.Strings.Items (items_en.json)", PKXREV, file_sha(_SRC9P_EN))
_EN9P = json.load(open(_SRC9P_EN, encoding="utf-8"))["gen8b"]
_d_pkitems_9p = pkdoc("items")
_d_pknames_9p = pkdoc("item_names")
_d_pkprices_9p = pkdoc("item_prices")

def _list9p(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9P, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9p: list {name} not found")

_POCKETS9P = ["General", "Balls", "Battle", "Key", "Medicine", "Berry", "Treasure", "Machine"]
_pocket9p = {}
_entries9p = 0
for _p in _POCKETS9P:
    for _x in _list9p(_p):
        if _x == 0:
            continue
        _entries9p += 1
        if _x in _pocket9p:
            # un index présent dans deux poches ne compte qu'une fois (première poche retenue)
            P9P["cross_pocket_duplicates"] += 1
            continue
        _pocket9p[_x] = _p
_unrel9p = set(_list9p("Unreleased"))
assert _entries9p == 472, _entries9p
assert len(_pocket9p) == 472, len(_pocket9p)
assert collections.Counter(_pocket9p.values()) == {"General": 179, "Balls": 27, "Battle": 9, "Key": 32, "Medicine": 29,
                                                   "Berry": 65, "Treasure": 31, "Machine": 100}, collections.Counter(_pocket9p.values())
assert sorted(_unrel9p) == [5, 16, 44, 499, 500, 537, *range(565, 571), 576, 849, 851], sorted(_unrel9p)
assert _unrel9p <= set(_pocket9p)
assert "illegal" not in _TXT9P.lower()

_idx8_9p = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "8":
        _idx8_9p[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9P = NMI["en"]["items"]

_STATE9P = re.compile(r"\s*(?:\([1-4]\)|\(G4\)|\(HG/SS\)|\(DPPt\)|\(Pt\))\s*$")
def _nm9p(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9P.sub("", v) if v else None

def _map9p(i):
    nm = _MODERN9P[i]
    c = sorted(set(_idx8_9p.get(i, [])))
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

_ALIAS9P = {723: 2279, 925: 671}          # Baie Selro → 2279 ; Pointeau ADN (2) → 671
assert not _idx8_9p.get(426) and not _idx8_9p.get(427)
assert [_map9p(_i) for _i in range(420, 428)] == list(range(397, 405))
assert _map9p(450) == 919 and _map9p(686) == 723

_groups9p = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9p = []
for _i in sorted(_pocket9p):
    _pid = _map9p(_i)
    if _pid is None:
        _unmapped9p.append(_i)
        _groups9p[10000 + _i].append(_i)
    else:
        _groups9p[_ALIAS9P.get(_pid, _pid)].append(_i)
assert _unmapped9p == list(range(1808, 1823)), _unmapped9p
assert len(_groups9p) == 472, len(_groups9p)
assert sum(len(v) - 1 for v in _groups9p.values()) == 0
assert _groups9p[2279] == [686]
assert not any(_p in _groups9p for _p in (723, 925))
assert not any(659 <= _p <= 661 or 745 <= _p <= 749 for _p in _groups9p)

def _slug9p(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9P = {"Treasure": "loot", "Key": "event-items"}

_items9p = list(out["item"][1])
_have9p = {r[0] for r in _items9p}
_slugs9p = {r[1] for r in _items9p}
_before_items9p = {r[0]: tuple(r) for r in _items9p}
assert len(_have9p) == 1983, len(_have9p)

# aucun équivalent existant, dans aucune langue, pour les objets hors PokeAPI
def _exact9p(s):
    return unicodedata.normalize("NFKC", s).casefold().strip()

_existing_names9p = {(r[3], _exact9p(r[6])) for r in tr_rows if r[0] == "item" and r[2] == "name" and r[6]}
for _i in _unmapped9p:
    assert 10000 + _i not in _have9p, f"lot 9p: id collision {10000 + _i}"
    for _lang in LANGS:
        _v = _nm9p(_lang, _i)
        assert _v and (_lang, _exact9p(_v)) not in _existing_names9p, f"lot 9p: existing equivalent {_i} {_lang} {_v}"

for _iid in sorted(_groups9p):
    if _iid in _have9p:
        P9P["items_existing"] += 1
        continue
    _idxs = sorted(_groups9p[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9p(_nm9p("en", _i0))
        _cat = _POCKET_CAT9P[_pocket9p[_i0]]
        _obs = [("pkhex", d_nmi, nname(_nm9p("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", d_nmi, nname(_nm9p("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9p, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9p, f"lot 9p: slug clash {_iid} {_slug}"
    _slugs9p.add(_slug)
    _items9p.append([_iid, _slug, _cat, None])
    _have9p.add(_iid)
    P9P["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9p(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9p, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9p: missing name {_iid} {_lang}"
        P9P["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9p, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9p[r[0]] for r in out["item"][1] if r[0] in _before_items9p)
assert P9P["items_existing"] == 436 and P9P["items_added_pokeapi"] == 21 and P9P["items_added_non_pokeapi"] == 15, dict(P9P)
assert len(out["item"][1]) == 1983 + 36, len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (bdsp)
_price9p = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "23" and _r["purchase_price"]:
        _price9p[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9P = {2279: 723}

_ig9p = list(out["item_game"][1])
_ig_before9p = [tuple(r) for r in _ig9p]
_seen9p = {(r[0], r[1]) for r in _ig9p}
assert len(_ig9p) == 5115, len(_ig9p)
for _iid in sorted(_groups9p):
    assert (_iid, "bdsp") not in _seen9p
    _idxs = sorted(_groups9p[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "bdsp")
    resolve("item_game", _rk, "*", [("pkhex", _d_is8bdsp, True)])
    _price = _price9p.get(_PRICE_ALIAS9P.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9p, _price)])
        P9P["price_known"] += 1
    _extra = {"pocket": _pocket9p[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9P["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9p for _i in _idxs):
        _extra["unreleased"] = True
        P9P["unreleased"] += 1
    if 420 <= _i0 <= 427:
        _hm = _i0 - 419
        _tm = _i0 - 420 + 93
        assert _EN9P[_i0] == f"TM{_tm}", ( _i0, _EN9P[_i0])
        _extra["note"] = (f"Ancienne CS{_hm:02d} (HM{_hm:02d}), appelée CT{_tm} (TM{_tm}) dans Diamant Étincelant / Perle Scintillante ; "
                          f"distincte de la CT{_tm} des jeux suivants.")
        resolve("item_game", _rk, "extra", [("pkhex", _d_en8bdsp, _EN9P[_i0])])
    _ig9p.append([_iid, "bdsp", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9p.add((_iid, "bdsp"))
    P9P["item_game_bdsp_added"] += 1
assert [tuple(r) for r in _ig9p[:5115]] == _ig_before9p
_ig9p.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9p)

print("phase9p", json.dumps(dict(sorted(P9P.items())), ensure_ascii=False))
