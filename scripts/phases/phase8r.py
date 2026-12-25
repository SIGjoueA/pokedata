# Lot 8r — sucreries de Charmilly : 7 objets d'évolution (Fraise, Cœur, Baie, Trèfle, Fleur, Étoile, Ruban en Sucre)
# et les 63 évolutions Crèmy (868) -> Charmilly (869 et formes cosmétiques, hors Gigamax).
# Exécuté par scripts/import_data.py dans le même espace de noms, après la phase 2b et AVANT la phase 3,
# pour que la phase 3 recalcule availability des 54 formes de Charmilly qui n'avaient pas d'évolution
# (648 lignes form-change remplacées par 432 evolve + 216 transfer HOME ; total availability inchangé : 55 165).
# Sources :
#   - objets : PKHeX names_moves_items.json (rang 1, indices 1109–1115) + PokeAPI items / item_names (rang 3, IDs 1167–1173).
#     Les 7 noms es-419 diffèrent (PKHeX « Dulce de Fresa »… contre PokeAPI « Confite Fresa »…) : PKHeX l'emporte (game-data),
#     écart consigné par add_tr comme pour les autres objets.
#   - évolutions : Bulbapedia Alcremie (Pokémon), Serebii pokedex-swsh/alcremie, Poképédia Charmilly (unanimous) :
#     Crèmy évolue en tenant une sucrerie quand le Dresseur tourne sur lui-même ; la sucrerie tenue détermine la décoration.
# PKHeX ne connaît que les 9 formes à la Fraise en Sucre et n'indique pas la sucrerie tenue.
# Aucun changement de schéma (1.12.0).

P8R = collections.Counter()
_LOT8R = CACHE / "lot8r"
_SWEETS8R = ["strawberry-sweet", "love-sweet", "berry-sweet", "clover-sweet", "flower-sweet", "star-sweet", "ribbon-sweet"]
_SWEET_ID8R = {s: 1167 + i for i, s in enumerate(_SWEETS8R)}
_SWEET_IDX8R = {s: 1109 + i for i, s in enumerate(_SWEETS8R)}
_GAMES8R = ["sw", "swisle", "swcrown", "sv", "svmask", "svdisk"]

# ----------------------------------------------------------------------------- 1. item (+7) + external_id + translation (+70)
_items8r = list(out["item"][1])
_have8r = {r[0] for r in _items8r}
_d_pkitems_8r = pkdoc("items")
_d_pknames_8r = pkdoc("item_names")
for _s in _SWEETS8R:
    _iid = _SWEET_ID8R[_s]
    _idx = _SWEET_IDX8R[_s]
    assert pk_items[_iid]["identifier"] == _s, (_iid, pk_items[_iid]["identifier"])
    assert NMI["en"]["items"][_idx] and nname(NMI["en"]["items"][_idx]) == nname(pk_item_names[_iid]["en"]), (_idx, _s)
    if _iid in _have8r:
        continue
    _items8r.append([_iid, _s, "evolution", None])
    _have8r.add(_iid)
    P8R["items_added"] += 1
    resolve("item", row_key(_iid), "*", [("pkhex", d_items, nname(ITEMS_EN["gen9"][_idx])),
                                         ("pokeapi", _d_pkitems_8r, nname(pk_item_names[_iid].get("en")))])
    for _sys, _val in (("game-index", str(_idx)), ("slug", _s)):
        _pos = len(ext)
        for _i, _e in enumerate(ext):
            if _e[0] == "item" and (int(_e[1]) > _iid or (int(_e[1]) == _iid and _e[2] > _sys)):
                _pos = _i; break
            if _e[0] not in ("ability", "form", "item"):
                _pos = _i; break
        ext.insert(_pos, ["item", str(_iid), _sys, _val])
    for _lang in LANGS:
        _o = []
        if _lang in NMI and _idx < len(NMI[_lang]["items"]) and NMI[_lang]["items"][_idx]:
            _o.append(("pkhex", d_nmi, NMI[_lang]["items"][_idx]))
        if _lang in pk_item_names[_iid]:
            _o.append(("pokeapi", _d_pknames_8r, pk_item_names[_iid][_lang]))
        add_tr("item", _iid, "name", _lang, _o)
        P8R["item_names_added"] += 1
out["item"] = (out["item"][0], sorted(_items8r, key=lambda r: r[0]))

# ----------------------------------------------------------------------------- 2. evolution (+54) et evolution_method (+324, 54 tenues mises à jour)
_d_bp8r = doc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Alcremie_%28Pok%C3%A9mon%29", "lot8r", file_sha(_LOT8R / "bp_alcremie.wiki"))
_d_ser8r = doc("serebii", "https://www.serebii.net/pokedex-swsh/alcremie", "2026-12-25", file_sha(_LOT8R / "ser_alcremie.html"))
_d_pp8r = doc("pokepedia", "https://www.pokepedia.fr/Charmilly (oldid 3640656)", "3640656", file_sha(_LOT8R / "pp_charmilly.html"))
_WIKI8R = [("bulbapedia", _d_bp8r), ("serebii", _d_ser8r), ("pokepedia", _d_pp8r)]

_forms8r = sorted(r[0] for r in out["form"][1] if str(r[1]) == "869" and r[0] != "869-gmax")
assert len(_forms8r) == 63, len(_forms8r)
_ev8r = out["evolution"][1]
_em8r = out["evolution_method"][1]
_exist8r = {r[2]: r[0] for r in _ev8r if r[1] == "868"}
assert len(_exist8r) == 9, len(_exist8r)
# Les évolutions propres à GO (ids 590–597) ne sont ajoutées qu'en phase 4 : tenir compte des ids déjà publiés.
_prev_evo8r = {(r["from_form_id"], r["to_form_id"]): int(r["id"]) for r in read_csv("evolution")}
_nid8r = max([int(r[0]) for r in _ev8r] + list(_prev_evo8r.values()) + [0]) + 1
_new_eids8r = set()
_held8r = {}
for _f in _forms8r:
    if _f == "869" or _f.endswith("-strawberry-sweet"):
        _sweet = "strawberry-sweet"
    else:
        _sweet = next(s for s in _SWEETS8R[1:] if _f.endswith("-" + s))
    _hid = _SWEET_ID8R[_sweet]
    if _f in _exist8r:
        _eid = _exist8r[_f]
        assert _sweet == "strawberry-sweet", _f
    else:
        assert _sweet != "strawberry-sweet", _f
        if ("868", _f) in _prev_evo8r:
            _eid = _prev_evo8r[("868", _f)]
        else:
            _eid = _nid8r; _nid8r += 1
        _ev8r.append([_eid, "868", _f])
        _new_eids8r.add(_eid)
        resolve("evolution", row_key(_eid), "*", [(s, d, ["868", _f]) for s, d in _WIKI8R])
        for _g in _GAMES8R:
            _row = [_eid, _g, 1, "spin", None, None, _hid, None, None, None, None, None, None, None, '{"spin":0}']
            _em8r.append(_row)
            resolve("evolution_method", row_key(_eid, _g, 1), "*", [(s, d, _row[3:]) for s, d in _WIKI8R])
            P8R["methods_added"] += 1
        P8R["evolutions_added"] += 1
    _held8r[_eid] = _hid

# sucrerie tenue sur les méthodes spin existantes (9 formes à la Fraise en Sucre) ; la ligne GO (go-candy) n'est pas modifiée
_updated8r = set()
for _r in _em8r:
    if _r[0] in _held8r and _r[0] not in _new_eids8r and _r[1] in _GAMES8R and _r[3] == "spin":
        assert _held8r[_r[0]] == 1167
        _r[6] = 1167
        _updated8r.add(row_key(_r[0], _r[1], _r[2]))
        P8R["methods_held_updated"] += 1
assert len(_updated8r) == 54, len(_updated8r)
assert P8R["evolutions_added"] == 54 and P8R["methods_added"] == 324, dict(P8R)
assert sorted(_new_eids8r) == list(range(598, 652)), sorted(_new_eids8r)

# provenance des 54 méthodes existantes : la valeur retenue inclut désormais la sucrerie tenue ;
# PKHeX (qui ne l'indique pas) reste cité tel quel, les trois encyclopédies confirment la Fraise en Sucre.
_by_key8r = {row_key(r[0], r[1], r[2]): r for r in _em8r if row_key(r[0], r[1], r[2]) in _updated8r}
for _k, _r in _by_key8r.items():
    for _s, _d in _WIKI8R:
        citations.append(("evolution_method", _k, "*", _d, canon(_r[3:]), 1))
for _i, _v in enumerate(verifs):
    if _v[0] == "evolution_method" and _v[1] in _updated8r and _v[2] == "*":
        verifs[_i] = (_v[0], _v[1], _v[2], _v[3], sha256_text(canon(_by_key8r[_v[1]][3:])), _v[5])

_ev8r.sort(key=lambda r: int(r[0]))
_em8r.sort(key=lambda r: (int(r[0]), r[1], int(r[2])))
out["evolution"] = (out["evolution"][0], _ev8r)
out["evolution_method"] = (out["evolution_method"][0], _em8r)
print("phase8r", json.dumps(dict(P8R), ensure_ascii=False))
