# Lot 9u — chantier « objets jeu par jeu », lot #13 : tous les objets du sac de Pokémon Or HeartGold / Argent SoulSilver (hgss).
# Seul hgss est traité dans ce lot (dp : lot 9s ; pt : lot 9t).
# Modèles : lots 9t (Platine) et 9s (Diamant / Perle).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9t.
# Sources :
#   - PKHeX (rang 1) : ItemStorage4HGSS.cs (PKHeX.Core 26.10.18) choisit les listes de HGSS : KeyHGSS (poche key) et
#     BallsHGSS (poche balls), définies dans ItemStorage4HGSS.cs, puis, dans ItemStorage4.cs, GeneralPt (poche general),
#     Machine, Mail, Medicine, Berry, Battle.
#     451 entrées, 451 index distincts ; aucun index dans deux poches.
#     Liste Unreleased = 5, 16, 147, 499, 500 ; 16, 147, 499 et 500 sont dans le sac HGSS ; la Safari Ball n'est pas ajoutée.
#     Aucun index marqué « Illegal ».
#     Les Noigrumes 485–491 sont rangées dans la Boîte Noigrume (SAV4HGSS.GetApricornCount), pas dans les poches du sac ;
#     comme les autres objets absents de la table de sac PKHeX, elles ne sont pas ajoutées.
#   - PKHeX (rang 1) : names_moves_items.json ; Lettres gén. 4 137–148 : ressources text_Mail4_<langue>.txt.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 4), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 10 = HeartGold / SoulSilver, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 4). Mêmes rattachements qu'au lot 9t :
#     Lettres 137–148 → 114–125, Dent Océan 226 → 203, Écaille Océan 227 → 204, CT29 356 → 333,
#     Bicyclette 450 → 919 (bike--green), CS01–CS08 420–427 → 397–404 (sans note BDSP).
#     Plume Lune 453 → 430 : règle conservée, mais cet objet n'est pas dans le sac HGSS.
#   - 451 index → 451 objets (aucun doublon d'état). Tous les objets existent dans PokeAPI.
#   - Bonbon Rage 504 : seulement dans la poche key de HGSS (dans bw/b2w2 il est à la fois Key et Medicine).
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs « (G4) », « (HG/SS) », « (DPPt) » et « (Pt) » retirés.
#     Règle du lot 9s : les noms sont génériques (translation.game_id vide) ; aucun nom propre à hgss n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer, y compris pour les 12 Lettres de gén. 4
#     (PKHeX mail4 donne les 10 langues). HGSS n'existe que dans 7 langues : ja, en, fr, de, it, es, ko.
#   - item_game : game_id = 'hgss', game_index = index PKHeX, price = prix d'achat PokeAPI HGSS si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 073 objets et 7 457 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9U = collections.Counter()

_SRC9U = CACHE / "pkhex-src" / "ItemStorage4.cs"
_SRC9U_HS = CACHE / "pkhex-src" / "ItemStorage4HGSS.cs"
_TXT9U = _SRC9U.read_text(encoding="utf-8")
_TXT9U_HS = _SRC9U_HS.read_text(encoding="utf-8")
assert "class ItemStorage4HGSS : ItemStorage4, IItemStorage" in _TXT9U_HS
_d_is4_9u = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage4.cs", "26.10.18", file_sha(_SRC9U))
_d_is4hs_9u = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage4HGSS.cs", "26.10.18", file_sha(_SRC9U_HS))
_EN9U = json.load(open(DUMP / "items_en.json", encoding="utf-8"))["gen4"]
_d_pkitems_9u = pkdoc("items")
_d_pknames_9u = pkdoc("item_names")
_d_pkprices_9u = pkdoc("item_prices")

def _list9u(name):
    # KeyHGSS et BallsHGSS sont définis dans ItemStorage4HGSS.cs ; les autres listes sont dans ItemStorage4.cs
    _txt = _TXT9U_HS if name in ("KeyHGSS", "BallsHGSS") else _TXT9U
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _txt, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9u: list {name} not found")

# liste PKHeX → poche normalisée (mêmes noms que les poches BDSP ; Mail est propre à la gén. 4)
_POCKETS9U = [("GeneralPt", "General", "Items"), ("KeyHGSS", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Mail", "Mail", "MailItems"), ("Medicine", "Medicine", "Medicine"), ("Berry", "Berry", "Berries"),
              ("BallsHGSS", "Balls", "Balls"), ("Battle", "Battle", "BattleItems")]
_selected9u = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(\w+),", _TXT9U_HS))
assert _selected9u == {_t: _src for _src, _, _t in _POCKETS9U}, _selected9u
_pocket9u = {}
_entries9u = 0
for _src, _p, _ in _POCKETS9U:
    for _x in _list9u(_src):
        if _x == 0:
            continue
        _entries9u += 1
        if _x in _pocket9u:
            # un index présent dans deux poches ne compte qu'une fois
            _prev9u = _pocket9u[_x]
            assert _x == 504 and {_prev9u, _p} == {"Key", "Medicine"}, f"lot 9u: index {_x} in two pockets"
            P9U["cross_pocket_duplicates"] += 1
            _pocket9u[_x] = "Medicine"
            continue
        _pocket9u[_x] = _p
_unrel_all9u = set(_list9u("Unreleased"))
assert sorted(_unrel_all9u) == [5, 16, 147, 499, 500], sorted(_unrel_all9u)
_unrel9u = _unrel_all9u & set(_pocket9u)
assert sorted(_unrel9u) == [16, 147, 499, 500], sorted(_unrel9u)
assert _entries9u == 451, _entries9u
assert len(_pocket9u) == 451, len(_pocket9u)
assert collections.Counter(_pocket9u.values()) == {"General": 162, "Key": 38, "Machine": 100, "Mail": 12, "Medicine": 38,
                                                   "Berry": 64, "Balls": 24, "Battle": 13}, collections.Counter(_pocket9u.values())
assert "illegal" not in (_TXT9U + _TXT9U_HS).lower()
# HGSS par rapport à Platine : 28 objets clé de Sinnoh absents ; 26 objets clé HGSS et 9 Balls ajoutés.
_ADDED9U = set(range(468, 485)) | {501, 502, 503, 504, 532, 533, 534, 535, 536} | set(range(492, 501))
_REMOVED9U = set(range(428, 434)) | {436} | set(range(438, 444)) | {448, 449} | set(range(451, 456)) | set(range(457, 464)) | {467}
assert set(_pocket9u) - set(_pocket9t) == _ADDED9U, sorted(set(_pocket9u) - set(_pocket9t))
assert set(_pocket9t) - set(_pocket9u) == _REMOVED9U, sorted(set(_pocket9t) - set(_pocket9u))
assert all(_pocket9u[_i] == _p for _i, _p in _pocket9t.items() if _i in _pocket9u)
assert all(_i not in _pocket9u for _i in (5, 618, *range(485, 492), *range(505, 532)))

_idx4_9u = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "4":
        _idx4_9u[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9U = NMI["en"]["items"]
_MAIL9U = set(range(137, 149))
assert {_i for _i in _pocket9u if _EN9U[_i] != _MODERN9U[_i]} == _MAIL9U

_LANGS9U = [_l for _l in LANGS if any(_g == "hgss" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9U) == {"ja", "en", "fr", "de", "it", "es", "ko"}, _LANGS9U
_mailnames9u = {}
_d_mail9u = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_Mail4_{_l}.txt"
    _v = [_x.strip() for _x in _f.read_text(encoding="utf-8-sig").splitlines() if _x.strip()]
    assert len(_v) == 12, (_l, _v)
    _mailnames9u[_l] = dict(zip(range(137, 149), _v))
    _d_mail9u[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen4/text_Mail4_{_l}.txt",
                        "26.10.18", file_sha(_f))
assert all(_mailnames9u["en"][_i] == _EN9U[_i] for _i in _MAIL9U)

_STATE9U = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G4\)|\(HG/SS\)|\(DPPt\)|\(Pt\))\s*$")
def _nm9u(lang, i):
    if i in _MAIL9U:
        return _mailnames9u.get(lang, {}).get(i)
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9U.sub("", v) if v else None

def _pkd9u(lang, i):
    return _d_mail9u[lang] if i in _MAIL9U else d_nmi

def _map9u(i):
    nm = _EN9U[i]
    if i == 450:
        # Bicyclette : réutilise l'objet existant 919 de xy, bdsp, bw, b2w2, dp et pt
        assert sorted(set(_idx4_9u[i])) == [427]
        return 919
    c = sorted(set(_idx4_9u.get(i, [])))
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

assert all(_map9u(_i) == _map9t(_i) for _i in _pocket9u if _i in _pocket9t)

_ALIAS9U = {723: 2279, 925: 671, 927: 679}
assert all(len(set(_idx4_9u[_i])) == 1 for _i in _pocket9u)
assert _map9u(227) == 204 and _map9u(226) == 203 and _map9u(356) == 333
assert [_map9u(_i) for _i in range(420, 428)] == list(range(397, 405))
assert [_map9u(_i) for _i in range(137, 149)] == list(range(114, 126))
assert 453 not in _pocket9u and _map9u(453) == 430

_groups9u = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9u = []
for _i in sorted(_pocket9u):
    _pid = _map9u(_i)
    if _pid is None:
        _unmapped9u.append(_i)
        _groups9u[10000 + _i].append(_i)
    else:
        _groups9u[_ALIAS9U.get(_pid, _pid)].append(_i)
assert _unmapped9u == [], _unmapped9u
assert len(_groups9u) == 451, len(_groups9u)
assert {k: v for k, v in _groups9u.items() if len(v) > 1} == {}
assert [_map9u(_i) for _i in range(492, 501)] == [453, 450, 449, 452, 455, 454, 451, 457, 456]
assert not any(_p in _groups9u for _p in (427, 547, 723, *range(568, 580)))

def _slug9u(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9U = {"Treasure": "loot", "Key": "event-items"}

_items9u = list(out["item"][1])
_have9u = {r[0] for r in _items9u}
_slugs9u = {r[1] for r in _items9u}
_before_items9u = {r[0]: tuple(r) for r in _items9u}
assert len(_have9u) == 2073, len(_have9u)

for _iid in sorted(_groups9u):
    if _iid in _have9u:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9u[_iid][0] not in _unmapped9u, f"lot 9u: id collision {_iid}"
        P9U["items_existing"] += 1
        continue
    _idxs = sorted(_groups9u[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9u(_nm9u("en", _i0))
        _cat = _POCKET_CAT9U[_pocket9u[_i0]]
        _obs = [("pkhex", _pkd9u("en", _i0), nname(_nm9u("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _pkd9u("en", _i0), nname(_nm9u("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9u, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9u, f"lot 9u: slug clash {_iid} {_slug}"
    _slugs9u.add(_slug)
    _items9u.append([_iid, _slug, _cat, None])
    _have9u.add(_iid)
    P9U["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9u(_lang, _i0)
        if _v:
            _o.append(("pkhex", _pkd9u(_lang, _i0), _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9u, pk_item_names[_iid][_lang]))
        if _i0 in _MAIL9U and not _o:
            continue
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9u: missing name {_iid} {_lang}"
        P9U["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9u, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9u[r[0]] for r in out["item"][1] if r[0] in _before_items9u)
assert P9U["items_existing"] + P9U["items_added_pokeapi"] == 451, dict(P9U)
assert P9U["items_existing"] == 432 and P9U["items_added_pokeapi"] == 19, dict(P9U)
assert len(out["item"][1]) == 2073 + P9U["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (hgss)
_price9u = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "10" and _r["purchase_price"]:
        _price9u[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9U = {2279: 723}

_ig9u = list(out["item_game"][1])
_ig_before9u = [tuple(r) for r in _ig9u]
_seen9u = {(r[0], r[1]) for r in _ig9u}
assert len(_ig9u) == 7457, len(_ig9u)
for _iid in sorted(_groups9u):
    assert (_iid, "hgss") not in _seen9u
    _idxs = sorted(_groups9u[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "hgss")
    resolve("item_game", _rk, "*", [("pkhex", _d_is4_9u, True), ("pkhex", _d_is4hs_9u, True)])
    _price = _price9u.get(_PRICE_ALIAS9U.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9u, _price)])
        P9U["price_known"] += 1
    _extra = {"pocket": _pocket9u[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9U["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9u for _i in _idxs):
        _extra["unreleased"] = True
        P9U["unreleased"] += 1
    _ig9u.append([_iid, "hgss", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9u.add((_iid, "hgss"))
    P9U["item_game_hgss_added"] += 1
assert [tuple(r) for r in _ig9u[:7457]] == _ig_before9u
_ig9u.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9u)

print("phase9u", json.dumps(dict(sorted(P9U.items())), ensure_ascii=False))
