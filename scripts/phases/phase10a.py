# Lot 10a — chantier « objets jeu par jeu », lot #19 : tous les objets du sac de Pokémon Rouge / Bleu (rb).
# Seul rb est traité dans ce lot (pas y, Jaune).
# Modèles : lots 9y (Or / Argent) et 9z (Cristal).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 9z.
# Sources :
#   - PKHeX (rang 1) : ItemStorage1.cs (PKHeX.Core 26.10.18), liste unique General : 125 entrées dont 0 (vide)
#     → 124 objets. La gén. 1 n'a pas de poches de sac : extra reste vide, sans champ pocket.
#     PKHeX ne définit ni liste Unreleased ni index « Illegal » pour la gén. 1.
#   - PKHeX (rang 1) : noms de la gén. 1, ressources text_ItemsG1_en.txt, pour contrôler les rattachements.
#   - PokeAPI (rang 3) : item_game_indices.csv (génération 1), items.csv, item_names.csv,
#     item_prices.csv (groupe de versions 1 = Rouge / Bleu, prix d'achat).
# Exclus (absents de la liste PKHeX) : 0 (emplacement vide), 7 (Surfboard, inutilisé), 8 (Safari Ball, utilisée seulement
#   au Parc Safari, hors du sac), 9 (Pokédex), 21–28 (Badges), 44 et 50 (inutilisés ; 50 = PP Up inutilisé, le vrai PP Up est 79),
#   59 (Jetons, comptés séparément), 84–195 (étages d'ascenseur et index glitch ou vides), 251–255 (CT51–CT55, inutilisées).
# Règles :
#   - index gén. 1 → id PokeAPI par item_game_indices (gén. 1), contrôlé par le nom anglais.
#   - Colis Chen 70 : PokeAPI donne 436 (Parcel), le colis de Sinnoh → 543 (oaks-parcel), par le nom anglais, comme en frlg (9x).
#   - Bicyclette 6 → 427 ; Passe Bateau 63 → 433 (Kanto) ; Carte Magnétique 48 → 475.
#   - Noms anciens de gén. 1 suivis selon PokeAPI : Parlyz Heal 15 → 22, X Defend 66 → 58, X Special 68 → 61,
#     Itemfinder 71 → 465, Exp. All 75 → 193.
#   - CS01–CS05 196–200 → 397–401 ; CT01–CT50 201–250 → 305–354.
#   - 124 index → 124 objets existants ; aucun nouvel objet, donc aucune attribution 10000 + index.
# Les 2 150 objets, leurs noms et les 9 195 lignes item_game existants ne sont pas modifiés. Aucun changement de schéma (1.12.0).

P10A = collections.Counter()

assert any(r[0] == "rb" for r in out["game"][1])
_SRC10A = CACHE / "pkhex-src" / "ItemStorage1.cs"
_TXT10A = _SRC10A.read_text(encoding="utf-8")
assert "public sealed class ItemStorage1 : IItemStorage" in _TXT10A
assert "public ReadOnlySpan<ushort> GetItems(InventoryType type) => General;" in _TXT10A
_d_is1_10a = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Items/ItemStorage1.cs", "26.10.18", file_sha(_SRC10A))
_d_pkidx_10a = pkdoc("item_game_indices")
_d_pkprices_10a = pkdoc("item_prices")

_m10a = re.search(r"static ReadOnlySpan<ushort>\s+General\s*=>\s*\[(.*?)\]\s*;", _TXT10A, re.S)
assert _m10a, "lot 10a: list General not found"
_all10a = []
for _l in _m10a.group(1).splitlines():
    # en C#, les zéros initiaux restent décimaux
    _all10a += [int(x) for x in re.findall(r"\b\d+\b", _l.partition("//")[0])]
assert _all10a.count(0) == 1
_sel10a = [_x for _x in _all10a if _x != 0]
assert len(_sel10a) == len(set(_sel10a)) == 124, len(_sel10a)
assert set(_sel10a) == {*range(1, 7), *range(10, 21), *range(29, 44), *range(45, 50), *range(51, 59),
                       *range(60, 84), *range(196, 251)}
assert not re.search(r"\bUnreleased\b", _TXT10A) and "illegal" not in _TXT10A.lower()

_G10A = {}
for _l in ("en",):
    _f = CACHE / "pkhex-src" / f"text_ItemsG1_{_l}.txt"
    _b = _f.read_bytes()
    _t = _b.decode("utf-16") if _b[:2] in (b"\xff\xfe", b"\xfe\xff") else _b.decode("utf-8-sig")
    _G10A[_l] = [_x.strip() for _x in _t.splitlines()]
    assert len(_G10A[_l]) == 256, (_l, len(_G10A[_l]))
_EN10A = _G10A["en"]

_idx1_10a = collections.defaultdict(list)
for _r in pcsv("item_game_indices"):
    if _r["generation_id"] == "1":
        _idx1_10a[int(_r["game_index"])].append(int(_r["item_id"]))
assert {i: sorted(set(c)) for i, c in _idx1_10a.items() if i not in set(_sel10a)} == {
    8: [5], 251: [355], 252: [356], 253: [357], 254: [358], 255: [359]}

def _map10a(i):
    c = sorted(set(_idx1_10a.get(i, [])))
    assert len(c) == 1, (i, c)
    if i == 70:
        # Colis Chen : PokeAPI associe l'index 70 à 436 (Colis de Sinnoh) ; 543 est le Colis Chen de Kanto
        assert c == [436] and pk_items[436]["identifier"] == "parcel"
        assert _EN10A[i] == "Oak's Parcel" and pk_items[543]["identifier"] == "oaks-parcel"
        assert nname(pk_item_names[543]["en"]) == nname(_EN10A[i])
        return 543
    return c[0]

_map_10a = {_i: _map10a(_i) for _i in _sel10a}
assert len(set(_map_10a.values())) == 124
assert {_i: _map_10a[_i] for _i in (6, 15, 43, 48, 63, 66, 68, 70, 71, 75)} == {
    6: 427, 15: 22, 43: 445, 48: 475, 63: 433, 66: 58, 68: 61, 70: 543, 71: 465, 75: 193}
assert [_map_10a[_i] for _i in range(196, 201)] == list(range(397, 402))
assert [_EN10A[_i] for _i in range(196, 201)] == [f"HM{n:02d}" for n in range(1, 6)]
assert [_map_10a[_i] for _i in range(201, 251)] == list(range(305, 355))
assert [_EN10A[_i] for _i in range(201, 251)] == [f"TM{n:02d}" for n in range(1, 51)]

# contrôle par le nom anglais : seuls les noms anciens de la gén. 1 diffèrent des noms PokeAPI modernes
_NAMEDIFF10A = {15, 66, 68, 71, 75}
assert {_i for _i in _sel10a if nname(_EN10A[_i]) != nname(pk_item_names[_map_10a[_i]].get("en"))} == _NAMEDIFF10A

_have10a = {r[0] for r in out["item"][1]}
assert len(_have10a) == 2150, len(_have10a)
assert set(_map_10a.values()) <= _have10a, "lot 10a: item absent de la base"
P10A["items_existing"] = len(_map_10a)

# ----------------------------------------------------------------------------- item_game (rb)
_price10a = {}
for _r in pcsv("item_prices"):
    if _r["version_group_id"] == "1" and _r["purchase_price"]:
        _price10a[int(_r["item_id"])] = int(_r["purchase_price"])

_ig10a = list(out["item_game"][1])
_ig_before10a = [tuple(r) for r in _ig10a]
_seen10a = {(r[0], r[1]) for r in _ig10a}
assert len(_ig10a) == 9195, len(_ig10a)
for _i0 in sorted(_map_10a):
    _iid = _map_10a[_i0]
    assert (_iid, "rb") not in _seen10a
    _rk = row_key(_iid, "rb")
    resolve("item_game", _rk, "*", [("pkhex", _d_is1_10a, True)])
    if _i0 == 70:
        # divergence consignée : le nom PKHeX désigne le Colis Chen, PokeAPI associe l'index au Colis de Sinnoh
        _f10a = CACHE / "pkhex-src" / "text_ItemsG1_en.txt"
        _d10a = doc("pkhex", "https://github.com/kwsch/PKHeX/blob/26.10.18/PKHeX.Core/Resources/text/items/gen1/text_ItemsG1_en.txt",
                    "26.10.18", file_sha(_f10a))
        discreps.append(("item_game", _rk, "item_id", canon(543), "game-data",
                         canon([{"source": "pokeapi", "value": 436, "document_id": _d_pkidx_10a}]),
                         "Rouge / Bleu, index gén. 1 : 70 = Oak's Parcel (PKHeX) → 543 (oaks-parcel), comme en frlg ; "
                         "PokeAPI l'associe à 436 (parcel, Colis de Sinnoh)."))
    _price = _price10a.get(_iid)
    if _price is not None:
        resolve("item_game", _rk, "price", [("pokeapi", _d_pkprices_10a, _price)])
        P10A["price_known"] += 1
    # la gén. 1 n'a pas de poches : aucun champ pocket
    _ig10a.append([_iid, "rb", _i0, _price, None])
    _seen10a.add((_iid, "rb"))
    P10A["item_game_rb_added"] += 1
assert [tuple(r) for r in _ig10a[:9195]] == _ig_before10a
_ig10a.sort(key=lambda r: (r[0], r[1]))
out["item_game"] = (["item_id", "game_id", "game_index", "price", "extra"], _ig10a)

print("phase10a", json.dumps(dict(sorted(P10A.items())), ensure_ascii=False))
