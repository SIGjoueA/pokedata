# Lot 8v — chantier « objets jeu par jeu », lot #1 : tous les objets du sac d'Écarlate / Violet (sv, DLC inclus non séparés).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 8u.
# Sources :
#   - PKHeX (rang 1) : ItemStorage9SV.cs (PKHeX.Core 26.10.18), poches Medicine, Balls, Battle, Berry, Other, Machine, Treasure,
#     Picnic, Event, Material = 1 113 index ; listes Unreleased / UnreleasedIngredients (objets présents dans les données mais
#     non obtenables, signalés dans extra.unreleased).
#   - PKHeX (rang 1) : names_moves_items.json, noms en 10 langues par index moderne.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 9 : index interne ↔ id PokeAPI), items.csv (slug, catégorie),
#     item_names.csv (10 langues), item_prices.csv (groupe de versions 25 = Écarlate / Violet, prix d'achat).
# Règles :
#   - index → id PokeAPI par item_game_indices (gén. 9), sinon par nom anglais ; doublons d'état fusionnés sur l'objet canonique
#     (audit POK-41) : DNA Splicers (2) 629 → 671, N-Solarizer (2) 945 → 989, N-Lunarizer (2) 946 → 990,
#     Reins of Unity (1)/(2) 1590/1591 → 1658 ; Baie Selro 723 → 2279 (déjà en base) ; seconds états Scarlet/Violet Book
#     (2555/2556) et Academy Bottle/Cup/Tablecloth/Ball (2314/2319/2324/2330) → même objet. 1 113 index → 1 103 objets
#     (1 010 ids PokeAPI + 93 objets hors PokeAPI).
#   - objets hors PokeAPI : id = 10000 + index PKHeX moderne (index uniques, aucun commun avec les 76 objets hors PokeAPI de Z-A,
#     ids PokeAPI ≤ 2279) ; slug kebab-case du nom anglais ; catégorie dérivée de la poche.
#   - noms : PKHeX prioritaire (game-data), PokeAPI en complément ; les suffixes d'état « (1) » / « (2) » des noms PKHeX
#     (Rênes de l'Unité, Livres, objets de l'Académie) sont retirés : ce sont des marqueurs internes, pas le nom en jeu.
#   - item_game : game_id = 'sv', game_index = index PKHeX SV (le plus petit en cas de doublon d'état, les autres dans
#     extra.alt_game_indices), price = prix d'achat PokeAPI SV si connu sinon NULL, extra = {"pocket": …}.
# Les 318 objets et 173 lignes item_game (champions) existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P8V = collections.Counter()
_SRC8V = CACHE / "pkhex-src" / "ItemStorage9SV.cs"
_TXT8V = _SRC8V.read_text(encoding="utf-8")
_d_is9sv = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage9SV.cs", "26.10.18", file_sha(_SRC8V))
_d_pkitems_8v = pkdoc("items")
_d_pknames_8v = pkdoc("item_names")
_d_pkprices_8v = pkdoc("item_prices")

_POCKETS8V = ["Medicine", "Balls", "Battle", "Berry", "Other", "Machine", "Treasure", "Picnic", "Event", "Material"]
_pocket8v = {}
for _p in _POCKETS8V:
    _m = re.search(r"ReadOnlySpan<ushort>\s+" + _p + r"\s*=>\s*[\[{](.*?)[\]}]\s*;", _TXT8V, re.S)
    assert _m, f"lot 8v: pocket {_p} not found"
    for _x in re.findall(r"\b\d+\b", _m.group(1)):
        _pocket8v.setdefault(int(_x), _p)
_pocket8v.pop(0, None)
_unrel8v = set()
for _name in ("Unreleased", "UnreleasedIngredients"):
    _m = re.search(r"ReadOnlySpan<ushort>\s+" + _name + r"\s*=>\s*[\[{](.*?)[\]}]\s*;", _TXT8V, re.S)
    assert _m, f"lot 8v: {_name} not found"
    _body = "\n".join(l for l in _m.group(1).splitlines() if not l.strip().startswith("//"))
    _unrel8v |= {int(x) for x in re.findall(r"\b\d+\b", _body)}
assert len(_pocket8v) == 1113, len(_pocket8v)
assert len(_unrel8v) == 19, sorted(_unrel8v)

# index moderne → id PokeAPI (génération 9)
_idx9_8v = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "9":
        _idx9_8v[int(_r["game_index"])].append(int(_r["item_id"]))
_ALIAS8V = {723: 2279, 925: 671, 991: 989, 992: 990, 1641: 1658, 1642: 1658}
_MODERN8V = NMI["en"]["items"]

def _map8v(i):
    nm = _MODERN8V[i]
    c = sorted(set(_idx9_8v.get(i, [])))
    if len(c) == 1:
        return c[0]
    if len(c) > 1:
        for x in c:
            if nname(pk_item_names[x].get("en")) == nname(nm):
                return x
        return c[0]
    c = sorted(set(pk_item_by_name.get(nname(nm), [])))
    if not c:
        c = sorted(set(pk_item_by_name.get(nname(re.sub(r"\s*\(.*\)\s*$", "", nm)), [])))
    return c[0] if c else None

_groups8v = collections.defaultdict(list)   # item id -> [pkhex indices]
_unmapped8v = []
for _i in sorted(_pocket8v):
    _pid = _map8v(_i)
    if _pid is None:
        _unmapped8v.append(_i)
        _groups8v[10000 + _i].append(_i)
    else:
        _groups8v[_ALIAS8V.get(_pid, _pid)].append(_i)
assert len(_unmapped8v) == 93, len(_unmapped8v)
assert len(_groups8v) == 1103, len(_groups8v)
assert sum(1 for k in _groups8v if k < 10000) == 1010
assert max(pk_items) < 10000

_STATE8V = re.compile(r"\s*\([12]\)\s*$")
def _nm8v(lang, i):
    v = NMI[lang]["items"][i] if lang in NMI and i < len(NMI[lang]["items"]) else None
    return _STATE8V.sub("", v) if v else None

def _slug8v(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "-")
    s = re.sub(r"['’.]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

_POCKET_CAT8V = {"Picnic": "picnic", "Material": "tm-materials", "Event": "event-items", "Other": "tera-shard"}

_items8v = list(out["item"][1])
_have8v = {r[0] for r in _items8v}
_slugs8v = {r[1] for r in _items8v}
_before_items8v = {r[0]: tuple(r) for r in _items8v}
assert len(_have8v) == 318

for _iid in sorted(_groups8v):
    if _iid in _have8v:
        P8V["items_existing"] += 1
        continue
    _idxs = sorted(_groups8v[_iid])
    _i0 = _idxs[0]
    if _iid >= 10000:
        _slug = _slug8v(_MODERN8V[_i0])
        _cat = _POCKET_CAT8V[_pocket8v[_i0]]
        _obs = [("pkhex", d_nmi, nname(_nm8v("en", _i0)))]
    else:
        _slug = pk_items[_iid]["identifier"]
        _cat = pk_icat.get(pk_items[_iid]["category_id"])
        _obs = [("pkhex", d_nmi, nname(_nm8v("en", _i0)))]
        if pk_item_names[_iid].get("en"):
            _obs.append(("pokeapi", _d_pkitems_8v, nname(pk_item_names[_iid]["en"])))
    assert _slug and _slug not in _slugs8v, f"lot 8v: slug clash {_iid} {_slug}"
    _slugs8v.add(_slug)
    _items8v.append([_iid, _slug, _cat, None])
    _have8v.add(_iid)
    P8V["items_added_non_pokeapi" if _iid >= 10000 else "items_added_pokeapi"] += 1
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "game-index", str(_i0)])
    ext.append(["item", str(_iid), "slug", _slug])
    for _lang in LANGS:
        _o = []
        _v = _nm8v(_lang, _i0)
        if _v:
            _o.append(("pkhex", d_nmi, _v))
        if _iid < 10000 and pk_item_names[_iid].get(_lang):
            _o.append(("pokeapi", _d_pknames_8v, pk_item_names[_iid][_lang]))
        _n0 = len(tr_rows)
        add_tr("item", _iid, "name", _lang, _o)
        assert len(tr_rows) == _n0 + 1, f"lot 8v: missing name {_iid} {_lang}"
        P8V["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items8v, key=lambda r: r[0]))
assert all(tuple(r) == _before_items8v[r[0]] for r in out["item"][1] if r[0] in _before_items8v)

# ----------------------------------------------------------------------------- item_game (sv)
_price8v = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "25" and _r["purchase_price"]:
        _price8v[int(_r["item_id"])] = int(_r["purchase_price"])
_PRICE_ALIAS8V = {2279: 723}

_ig8v = list(out["item_game"][1])
_ig_before8v = [tuple(r) for r in _ig8v]
_seen8v = {(r[0], r[1]) for r in _ig8v}
assert len(_ig8v) == 173
for _iid in sorted(_groups8v):
    assert (_iid, "sv") not in _seen8v
    _idxs = sorted(_groups8v[_iid])
    _i0 = _idxs[0]
    _rk = row_key(_iid, "sv")
    resolve("item_game", _rk, "*", [("pkhex", _d_is9sv, True)])
    _price = _price8v.get(_PRICE_ALIAS8V.get(_iid, _iid))
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_8v, _price)])
        P8V["price_known"] += 1
    _extra = {"pocket": _pocket8v[_i0].lower()}
    if len(_idxs) > 1:
        _extra["alt_game_indices"] = _idxs[1:]
        P8V["state_duplicates_merged"] += len(_idxs) - 1
    if any(_i in _unrel8v for _i in _idxs):
        _extra["unreleased"] = True
        P8V["unreleased"] += 1
    _ig8v.append([_iid, "sv", _i0, _price, json.dumps(_extra, separators=(",", ":"), sort_keys=True)])
    _seen8v.add((_iid, "sv"))
    P8V["item_game_sv_added"] += 1
assert [tuple(r) for r in _ig8v[:173]] == _ig_before8v
_ig8v.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig8v)

print("phase8v", json.dumps(dict(sorted(P8V.items())), ensure_ascii=False))
