# Lot 9s — chantier « objets jeu par jeu », lot #11 : tous les objets du sac de Pokémon Diamant / Perle (dp).
# Seul dp est traité dans ce lot (ni pt ni hgss).
# Modèles : lots 9r (Noir 2 / Blanc 2), 9q (Noir / Blanc) et 9p (Diamant Étincelant / Perle Scintillante).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9r.
# Sources :
#   - PKHeX (rang 1) : ItemStorage4DP.cs (PKHeX.Core 26.10.18) choisit les listes de Diamant / Perle dans ItemStorage4.cs :
#     GeneralDP (poche general), Key, Machine, Mail, Medicine, Berry, BallsDPPt (poche balls), Battle.
#     GeneralPt n'est pas utilisée. 440 entrées, 440 index distincts ; aucun index dans deux poches.
#     Liste Unreleased = 5, 16, 147, 499, 500 ; seuls 16 et 147 sont dans le sac DP, les autres ne sont pas ajoutés.
#     Aucun index marqué « Illegal ».
#   - PKHeX (rang 1) : names_moves_items.json ; Lettres gén. 4 137–148 : ressources text_Mail4_<langue>.txt.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 4), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 8 = Diamant / Perle, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 4). En gén. 4, chaque index a un seul id :
#     Écaille Océan 227 → 204, CT29 356 → 333. CS01–CS08 420–427 → 397–404 (noms de CS dans DP, sans note BDSP).
#     Bicyclette 450 → 919 (bike--green), l'objet existant des lots précédents (PokeAPI gén. 4 donne 427 bicycle).
#     Plume Lune 453 → 430 (lunar-wing), existant.
#   - Lettres 137–148 → 114–125, objets propres à la gén. 4, distincts des Lettres modernes 568–579 des mêmes index
#     (réutilisées à partir de la gén. 5). Noms tirés de PKHeX mail4, jamais des noms modernes de ces index.
#   - 440 index → 440 objets (aucun doublon d'état). Tous les objets existent dans PokeAPI.
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; marqueurs « (G4) », « (HG/SS) » et « (DPPt) » retirés.
#     Comme aux lots précédents, les noms sont génériques (translation.game_id vide) ; aucun nom propre à dp n'est créé.
#     Tous les noms fournis par PKHeX ou PokeAPI sont conservés, sans rien inventer, y compris pour les 12 Lettres de gén. 4
#     (PKHeX mail4 donne les 10 langues). Diamant / Perle n'existe que dans 7 langues : ja, en, fr, de, it, es, ko.
#   - item_game : game_id = 'dp', game_index = index PKHeX, price = prix d'achat PokeAPI Diamant / Perle si connu,
#     extra = {"pocket": …} (+ unreleased pour les index Unreleased du sac).
# Les 2 053 objets et 6 573 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P9S = collections.Counter()

_SRC9S = CACHE / "pkhex-src" / "ItemStorage4.cs"
_SRC9S_DP = CACHE / "pkhex-src" / "ItemStorage4DP.cs"
_TXT9S = _SRC9S.read_text(encoding="utf-8")
_TXT9S_DP = _SRC9S_DP.read_text(encoding="utf-8")
assert "class ItemStorage4DP : ItemStorage4, IItemStorage" in _TXT9S_DP
_d_is4_9s = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage4.cs", "26.10.18", file_sha(_SRC9S))
_d_is4dp_9s = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage4DP.cs", "26.10.18", file_sha(_SRC9S_DP))
_EN9S = json.load(open(DUMP / "items_en.json", encoding="utf-8"))["gen4"]
_d_pkitems_9s = pkdoc("items")
_d_pknames_9s = pkdoc("item_names")
_d_pkprices_9s = pkdoc("item_prices")

def _list9s(name):
    _m = re.search(r"static ReadOnlySpan<ushort>\s+" + name + r"\s*=>[^\[\{]*[\[\{](.*?)[\]\}]\s*;", _TXT9S, re.S)
    if _m:
        _vals = []
        for _l in _m.group(1).splitlines():
            _code, _, _comment = _l.partition("//")
            if "illegal" in _comment.lower():
                continue
            _vals += [int(x) for x in re.findall(r"\b\d+\b", _code)]
        return _vals
    raise AssertionError(f"lot 9s: list {name} not found")

# liste PKHeX → poche normalisée (mêmes noms que les poches BDSP ; Mail est propre à la gén. 4)
_POCKETS9S = [("GeneralDP", "General", "Items"), ("Key", "Key", "KeyItems"), ("Machine", "Machine", "TMHMs"),
              ("Mail", "Mail", "MailItems"), ("Medicine", "Medicine", "Medicine"), ("Berry", "Berry", "Berries"),
              ("BallsDPPt", "Balls", "Balls"), ("Battle", "Battle", "BattleItems")]
_selected9s = dict(re.findall(r"InventoryType\.(\w+)\s*=>\s*(\w+),", _TXT9S_DP))
assert _selected9s == {_t: _src for _src, _, _t in _POCKETS9S}, _selected9s
_pocket9s = {}
_entries9s = 0
for _src, _p, _ in _POCKETS9S:
    for _x in _list9s(_src):
        if _x == 0:
            continue
        _entries9s += 1
        if _x in _pocket9s:
            # un index présent dans deux poches ne compte qu'une fois
            _prev9s = _pocket9s[_x]
            assert _x == 504 and {_prev9s, _p} == {"Key", "Medicine"}, f"lot 9s: index {_x} in two pockets"
            P9S["cross_pocket_duplicates"] += 1
            _pocket9s[_x] = "Medicine"
            continue
        _pocket9s[_x] = _p
_unrel_all9s = set(_list9s("Unreleased"))
assert sorted(_unrel_all9s) == [5, 16, 147, 499, 500], sorted(_unrel_all9s)
_unrel9s = _unrel_all9s & set(_pocket9s)
assert sorted(_unrel9s) == [16, 147], sorted(_unrel9s)
assert _entries9s == 440, _entries9s
assert len(_pocket9s) == 440, len(_pocket9s)
assert collections.Counter(_pocket9s.values()) == {"General": 161, "Key": 37, "Machine": 100, "Mail": 12, "Medicine": 38,
                                                   "Berry": 64, "Balls": 15, "Battle": 13}, collections.Counter(_pocket9s.values())
assert "illegal" not in (_TXT9S + _TXT9S_DP).lower()
# Orbe Platine (ajouté dans Platine), Safari Ball (non conservable) et objets des jeux suivants absents
assert all(_i not in _pocket9s for _i in (5, 112, 499, 500, 504, 618))

_idx4_9s = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "4":
        _idx4_9s[int(_r["game_index"])].append(int(_r["item_id"]))
_MODERN9S = NMI["en"]["items"]
_MAIL9S = set(range(137, 149))
assert {_i for _i in _pocket9s if _EN9S[_i] != _MODERN9S[_i]} == _MAIL9S

_LANGS9S = [_l for _l in LANGS if any(_g == "dp" and _lang == _l for _g, _lang, *_ in out["game_language"][1])]
assert set(_LANGS9S) == {"ja", "en", "fr", "de", "it", "es", "ko"}, _LANGS9S
_mailnames9s = {}
_d_mail9s = {}
for _l in LANGS:
    _f = CACHE / "pkhex-src" / f"text_Mail4_{_l}.txt"
    _v = [_x.strip() for _x in _f.read_text(encoding="utf-8-sig").splitlines() if _x.strip()]
    assert len(_v) == 12, (_l, _v)
    _mailnames9s[_l] = dict(zip(range(137, 149), _v))
    _d_mail9s[_l] = doc("pkhex", f"https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen4/text_Mail4_{_l}.txt",
                        "26.10.18", file_sha(_f))
assert all(_mailnames9s["en"][_i] == _EN9S[_i] for _i in _MAIL9S)

_STATE9S = re.compile(r"\s*(?:\([1-4]\)|\([MF]\)|\(G4\)|\(HG/SS\)|\(DPPt\)|\(Pt\))\s*$")
def _nm9s(lang, i):
    if i in _MAIL9S:
        return _mailnames9s.get(lang, {}).get(i)
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE9S.sub("", v) if v else None

def _pkd9s(lang, i):
    return _d_mail9s[lang] if i in _MAIL9S else d_nmi

def _map9s(i):
    nm = _EN9S[i]
    if i == 450:
        # Bicyclette : réutilise l'objet existant 919 de xy, bdsp, bw et b2w2
        assert sorted(set(_idx4_9s[i])) == [427]
        return 919
    c = sorted(set(_idx4_9s.get(i, [])))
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

_ALIAS9S = {723: 2279, 925: 671, 927: 679}
assert all(len(set(_idx4_9s[_i])) == 1 for _i in _pocket9s)
assert _map9s(227) == 204 and _map9s(226) == 203 and _map9s(356) == 333
assert [_map9s(_i) for _i in range(420, 428)] == list(range(397, 405))
assert [_map9s(_i) for _i in range(137, 149)] == list(range(114, 126))
assert _map9s(453) == 430

_groups9s = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped9s = []
for _i in sorted(_pocket9s):
    _pid = _map9s(_i)
    if _pid is None:
        _unmapped9s.append(_i)
        _groups9s[10000 + _i].append(_i)
    else:
        _groups9s[_ALIAS9S.get(_pid, _pid)].append(_i)
assert _unmapped9s == [], _unmapped9s
assert len(_groups9s) == 440, len(_groups9s)
assert {k: v for k, v in _groups9s.items() if len(v) > 1} == {}
assert not any(_p in _groups9s for _p in (427, 547, 723, *range(568, 580)))

def _slug9s(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT9S = {"Treasure": "loot", "Key": "event-items"}

_items9s = list(out["item"][1])
_have9s = {r[0] for r in _items9s}
_slugs9s = {r[1] for r in _items9s}
_before_items9s = {r[0]: tuple(r) for r in _items9s}
assert len(_have9s) == 2053, len(_have9s)

for _iid in sorted(_groups9s):
    if _iid in _have9s:
        # un objet hors PokeAPI ne réutilise pas silencieusement un id existant
        assert _iid < 10000 or _groups9s[_iid][0] not in _unmapped9s, f"lot 9s: id collision {_iid}"
        P9S["items_existing"] += 1
        continue
    _idxs = sorted(_groups9s[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug9s(_nm9s("en", _i0))
        _cat = _POCKET_CAT9S[_pocket9s[_i0]]
        _obs = [("pkhex", _pkd9s("en", _i0), nname(_nm9s("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", _pkd9s("en", _i0), nname(_nm9s("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_9s, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs9s, f"lot 9s: slug clash {_iid} {_slug}"
    _slugs9s.add(_slug)
    _items9s.append([_iid, _slug, _cat, None])
    _have9s.add(_iid)
    P9S["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm9s(_lang, _i0)
        if _v:
            _o.append(("pkhex", _pkd9s(_lang, _i0), _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_9s, pk_item_names[_iid][_lang]))
        if _i0 in _MAIL9S and not _o:
            continue
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 9s: missing name {_iid} {_lang}"
        P9S["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items9s, key=lambda r: r[0]))
assert all(tuple(r) == _before_items9s[r[0]] for r in out["item"][1] if r[0] in _before_items9s)
assert P9S["items_existing"] + P9S["items_added_pokeapi"] == 440, dict(P9S)
assert P9S["items_existing"] == 420 and P9S["items_added_pokeapi"] == 20, dict(P9S)
assert len(out["item"][1]) == 2053 + P9S["items_added_pokeapi"], len(out["item"][1])

# ----------------------------------------------------------------------------- item_game (dp)
_price9s = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "8" and _r["purchase_price"]:
        _price9s[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS9S = {2279: 723}

_ig9s = list(out["item_game"][1])
_ig_before9s = [tuple(r) for r in _ig9s]
_seen9s = {(r[0], r[1]) for r in _ig9s}
assert len(_ig9s) == 6573, len(_ig9s)
for _iid in sorted(_groups9s):
    assert (_iid, "dp") not in _seen9s
    _idxs = sorted(_groups9s[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "dp")
    resolve("item_game", _rk, "*", [("pkhex", _d_is4_9s, True), ("pkhex", _d_is4dp_9s, True)])
    _price = _price9s.get(_PRICE_ALIAS9S.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_9s, _price)])
        P9S["price_known"] += 1
    _extra = {"pocket": _pocket9s[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P9S["duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel9s for _i in _idxs):
        _extra["unreleased"] = True
        P9S["unreleased"] += 1
    _ig9s.append([_iid, "dp", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen9s.add((_iid, "dp"))
    P9S["item_game_dp_added"] += 1
assert [tuple(r) for r in _ig9s[:6573]] == _ig_before9s
_ig9s.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig9s)

print("phase9s", json.dumps(dict(sorted(P9S.items())), ensure_ascii=False))
