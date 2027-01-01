# Lot 9t — chantier « objets jeu par jeu », lot #12 : tous les objets du sac de Pokémon Platine (pt).
# Seul pt est traité dans ce lot (hgss n'est pas traité ; dp l'a été au lot 9s).
# Modèles : lots 9s (Diamant / Perle) et 9r (Noir 2 / Blanc 2).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9s.
# Sources :
#   - PKHeX (rang 1) : ItemStorage4Pt.cs (PKHeX.Core 26.10.18) choisit les listes de Platine : GeneralPt (poche general),
#     KeyPt (poche key, définie dans ItemStorage4Pt.cs), puis, dans ItemStorage4.cs, Machine, Mail, Medicine, Berry,
#     BallsDPPt (poche balls), Battle. Ni GeneralDP ni la liste HGSS ne sont utilisées.
#     444 entrées, 444 index distincts ; aucun index dans deux poches.
#     Liste Unreleased = 5, 16, 147, 499, 500 ; seuls 16 et 147 sont dans le sac Pt, les autres ne sont pas ajoutés.
#     Aucun index marqué « Illegal ».
#   - PKHeX (rang 1) : names_moves_items.json ; Lettres gén. 4 137–148 : ressources text_Mail4_<langue>.txt.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 4), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 9 = Platine, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 4). Mêmes rattachements qu'au lot 9s :
#     Lettres 137–148 → 114–125, Dent Océan 226 → 203, Écaille Océan 227 → 204, CT29 356 → 333,
#     Bicyclette 450 → 919 (bike--green), Plume Lune 453 → 430 (lunar-wing), CS01–CS08 420–427 → 397–404 (sans note BDSP).
#     Objets ajoutés dans Platine : Orbe Platiné 112 → 442, Magnéto VS 465 → 443, Gracidée 466 → 444, Clé Secrète 467 → 445.
#   - 444 index → 444 objets (aucun doublon d'état). Tous les objets existent dans PokeAPI et déjà dans item.
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs « (G4) », « (HG/SS) », « (DPPt) » et « (Pt) » retirés.
#     Règle du lot 9s : les noms sont génériques (translation.game_id vide) ; aucun nom propre à pt n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer, y compris pour les 12 Lettres de gén. 4
#     (PKHeX mail4 donne les 10 langues). Platine n'existe que dans 7 langues : ja, en, fr, de, it, es, ko.
#   - item_game : game_id = 'pt', game_index = index PKHeX, price = prix d'achat PokeAPI Platine si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 073 objets et 7 013 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9T = collections.Counter()

_SRC9T = CACHE / "pkhex-src" / "ItemStorage4.cs"
_SRC9T_PT = CACHE / "pkhex-src" / "ItemStorage4Pt.cs"
_TXT9T = _SRC9T.read_text(encoding="utf-8")
_TXT9T_PT = _SRC9T_PT.read_text(encoding="utf-8")
assert "class ItemStorage4Pt : ItemStorage4, IItemStorage" in _TXT9T_PT
_d_is4_9t = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage4.cs", "26.10.18", file_sha(_SRC9T))
_d_is4pt_9t = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage4Pt.cs", "26.10.18", file_sha(_SRC9T_PT))
_EN9T = json.load(open(DUMP / "items_en.json", encoding="utf-8"))["gen4"]
_d_pkitems_9t = pkdoc("items")
_d_pknames_9t = pkdoc("item_names")
_d_pkprices_9t = pkdoc("item_prices")

def _list9t(name):
    # KeyPt est défini dans ItemStorage4Pt.cs ; les autres listes sont dans ItemStorage4.cs
    _txt = _TXT9T_PT if name == "KeyPt" else _TXT9T
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _txt, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9t: list {name} not found")

# liste PKHeX → poche normalisée (mêmes noms que les poches BDSP ; Mail est propre à la gén. 4)
_POCKETS9T = [("GeneralPt", "General", "Items"), ("KeyPt", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Mail", "Mail", "MailItems"), ("Medicine", "Medicine", "Medicine"), ("Berry", "Berry", "Berries"),
              ("BallsDPPt", "Balls", "Balls"), ("Battle", "Battle", "BattleItems")]
_selected9t = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(\w+),", _TXT9T_PT))
assert _selected9t == {_t: _src for _src, _, _t in _POCKETS9T}, _selected9t
_pocket9t = {}
_entries9t = 0
for _src, _p, _ in _POCKETS9T:
    for _x in _list9t(_src):
        if _x == 0:
            continue
        _entries9t += 1
        if _x in _pocket9t:
            # un index présent dans deux poches ne compte qu'une fois
            _prev9t = _pocket9t[_x]
            assert _x == 504 and {_prev9t, _p} == {"Key", "Medicine"}, f"lot 9t: index {_x} in two pockets"
            P9T["cross_pocket_duplicates"] += 1
            _pocket9t[_x] = "Medicine"
            continue
        _pocket9t[_x] = _p
_unrel_all9t = set(_list9t("Unreleased"))
assert sorted(_unrel_all9t) == [5, 16, 147, 499, 500], sorted(_unrel_all9t)
_unrel9t = _unrel_all9t & set(_pocket9t)
assert sorted(_unrel9t) == [16, 147], sorted(_unrel9t)
assert _entries9t == 444, _entries9t
assert len(_pocket9t) == 444, len(_pocket9t)
assert collections.Counter(_pocket9t.values()) == {"General": 162, "Key": 40, "Machine": 100, "Mail": 12, "Medicine": 38,
                                                   "Berry": 64, "Balls": 15, "Battle": 13}, collections.Counter(_pocket9t.values())
assert "illegal" not in (_TXT9T + _TXT9T_PT).lower()
# Platine : tout le sac de Diamant / Perle, plus Orbe Platiné 112, Magnéto VS 465, Gracidée 466 et Clé Secrète 467.
# Safari Ball (non conservable) et objets des jeux suivants absents.
assert set(_pocket9t) - set(_pocket9s) == {112, 465, 466, 467}
assert set(_pocket9s) <= set(_pocket9t)
assert all(_pocket9t[_i] == _p for _i, _p in _pocket9s.items())
assert all(_i not in _pocket9t for _i in (5, 499, 500, 504, 618))

_idx4_9t = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "4":
        _idx4_9t[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9T = NMI["en"]["items"]
_MAIL9T = set(range(137, 149))
assert {_i for _i in _pocket9t if _EN9T[_i] != _MODERN9T[_i]} == _MAIL9T

_LANGS9T = [_l for _l in LANGS if any(_g == "pt" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9T) == {"ja", "en", "fr", "de", "it", "es", "ko"}, _LANGS9T
_mailnames9t = {}
_d_mail9t = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_Mail4_{_l}.txt"
    _v = [_x.strip() for _x in _f.read_text(encoding="utf-8-sig").splitlines() if _x.strip()]
    assert len(_v) == 12, (_l, _v)
    _mailnames9t[_l] = dict(zip(range(137, 149), _v))
    _d_mail9t[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen4/text_Mail4_{_l}.txt",
                        "26.10.18", file_sha(_f))
assert all(_mailnames9t["en"][_i] == _EN9T[_i] for _i in _MAIL9T)

_STATE9T = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G4\)|\(HG/SS\)|\(DPPt\)|\(Pt\))\s*$")
def _nm9t(lang, i):
    if i in _MAIL9T:
        return _mailnames9t.get(lang, {}).get(i)
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9T.sub("", v) if v else None

def _pkd9t(lang, i):
    return _d_mail9t[lang] if i in _MAIL9T else d_nmi

def _map9t(i):
    nm = _EN9T[i]
    if i == 450:
        # Bicyclette : réutilise l'objet existant 919 de xy, bdsp, bw, b2w2 et dp
        assert sorted(set(_idx4_9t[i])) == [427]
        return 919
    c = sorted(set(_idx4_9t.get(i, [])))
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

_ALIAS9T = {723: 2279, 925: 671, 927: 679}
assert all(len(set(_idx4_9t[_i])) == 1 for _i in _pocket9t)
assert _map9t(227) == 204 and _map9t(226) == 203 and _map9t(356) == 333
assert [_map9t(_i) for _i in range(420, 428)] == list(range(397, 405))
assert [_map9t(_i) for _i in range(137, 149)] == list(range(114, 126))
assert _map9t(453) == 430

_groups9t = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9t = []
for _i in sorted(_pocket9t):
    _pid = _map9t(_i)
    if _pid is None:
        _unmapped9t.append(_i)
        _groups9t[10000 + _i].append(_i)
    else:
        _groups9t[_ALIAS9T.get(_pid, _pid)].append(_i)
assert _unmapped9t == [], _unmapped9t
assert len(_groups9t) == 444, len(_groups9t)
assert {k: v for k, v in _groups9t.items() if len(v) > 1} == {}
assert [_map9t(_i) for _i in (112, 465, 466, 467)] == [442, 443, 444, 445]
assert not any(_p in _groups9t for _p in (427, 547, 723, *range(568, 580)))

def _slug9t(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9T = {"Treasure": "loot", "Key": "event-items"}

_items9t = list(out["item"][1])
_have9t = {r[0] for r in _items9t}
_slugs9t = {r[1] for r in _items9t}
_before_items9t = {r[0]: tuple(r) for r in _items9t}
assert len(_have9t) == 2073, len(_have9t)

for _iid in sorted(_groups9t):
    if _iid in _have9t:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9t[_iid][0] not in _unmapped9t, f"lot 9t: id collision {_iid}"
        P9T["items_existing"] += 1
        continue
    _idxs = sorted(_groups9t[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9t(_nm9t("en", _i0))
        _cat = _POCKET_CAT9T[_pocket9t[_i0]]
        _obs = [("pkhex", _pkd9t("en", _i0), nname(_nm9t("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _pkd9t("en", _i0), nname(_nm9t("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9t, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9t, f"lot 9t: slug clash {_iid} {_slug}"
    _slugs9t.add(_slug)
    _items9t.append([_iid, _slug, _cat, None])
    _have9t.add(_iid)
    P9T["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9t(_lang, _i0)
        if _v:
            _o.append(("pkhex", _pkd9t(_lang, _i0), _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9t, pk_item_names[_iid][_lang]))
        if _i0 in _MAIL9T and not _o:
            continue
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9t: missing name {_iid} {_lang}"
        P9T["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9t, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9t[r[0]] for r in out["item"][1] if r[0] in _before_items9t)
assert P9T["items_existing"] + P9T["items_added_pokeapi"] == 444, dict(P9T)
assert P9T["items_existing"] == 444 and P9T["items_added_pokeapi"] == 0, dict(P9T)
assert len(out["item"][1]) == 2073 + P9T["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (pt)
_price9t = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "9" and _r["purchase_price"]:
        _price9t[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9T = {2279: 723}

_ig9t = list(out["item_game"][1])
_ig_before9t = [tuple(r) for r in _ig9t]
_seen9t = {(r[0], r[1]) for r in _ig9t}
assert len(_ig9t) == 7013, len(_ig9t)
for _iid in sorted(_groups9t):
    assert (_iid, "pt") not in _seen9t
    _idxs = sorted(_groups9t[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "pt")
    resolve("item_game", _rk, "*", [("pkhex", _d_is4_9t, True), ("pkhex", _d_is4pt_9t, True)])
    _price = _price9t.get(_PRICE_ALIAS9T.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9t, _price)])
        P9T["price_known"] += 1
    _extra = {"pocket": _pocket9t[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9T["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9t for _i in _idxs):
        _extra["unreleased"] = True
        P9T["unreleased"] += 1
    _ig9t.append([_iid, "pt", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9t.add((_iid, "pt"))
    P9T["item_game_pt_added"] += 1
assert [tuple(r) for r in _ig9t[:7013]] == _ig_before9t
_ig9t.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9t)

print("phase9t", json.dumps(dict(sorted(P9T.items())), ensure_ascii=False))
