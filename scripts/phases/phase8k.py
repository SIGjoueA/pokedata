# Phase 8k : descriptions officielles des talents (translation.field='flavor', 10 langues, hors Champions)
# et objets tenus à l'état sauvage (46 objets manquants dans item + 5 413 lignes dans form_held_item).
# Schéma 1.12.0 inchangé. Exécuté par scripts/import_data.py dans son espace de noms.

P8K = {"ability_flavor": collections.Counter(), "items_added": 0, "item_names": 0, "form_held_item": collections.Counter()}

def _clean_flavor_8k(t):
    t = (t or "").replace("\\n", " ").replace("\\f", " ").replace("\\r", " ")
    t = t.replace("\u00ad\n", "").replace("-\n", "-").replace("\u00ad", "")
    return re.sub(r"\s+", " ", t.replace("\f", " ")).strip()

# ----------------------------------------------------------------------------- 6b : descriptions officielles des talents (1..307, 10 langues)
_vgs_8k = {int(r["id"]): r["identifier"] for r in pcsv("version_groups")}
_FLAV_LANG_8K = {
    "ja": "ja", "en": "en", "fr": "fr", "de": "de", "it": "it",
    "es": "es", "es-419": "es-419", "ko": "ko", "zh-hans": "zh-Hans", "zh-hant": "zh-Hant",
}
_ab_ids_8k = {r[0] for r in ab_rows}
_ab_flav_best = {}   # (aid, lang) -> (vg_id, cleaned_text)
for _r in pcsv("ability_flavor_text"):
    _aid = int(_r["ability_id"])
    if _aid not in _ab_ids_8k:
        continue
    _vg = int(_r["version_group_id"])
    if _vgs_8k.get(_vg) == "champions":
        continue
    _raw_l = pk_lang.get(_r["language_id"])
    _lang = _FLAV_LANG_8K.get(_raw_l)
    if not _lang:
        continue
    _txt = _clean_flavor_8k(_r["flavor_text"])
    if not _txt:
        continue
    _prev = _ab_flav_best.get((_aid, _lang))
    if _prev is None or _vg > _prev[0]:
        _ab_flav_best[(_aid, _lang)] = (_vg, _txt)

_d_pkaft_8k = pkdoc("ability_flavor_text")
for _aid in sorted(_ab_ids_8k):
    for _lang in LANGS:
        _hit = _ab_flav_best.get((_aid, _lang))
        if not _hit:
            P8K["ability_flavor"][f"missing_{_lang}"] += 1
            continue
        _txt = _hit[1]
        add_tr("ability", _aid, "flavor", _lang, [("pokeapi", _d_pkaft_8k, _txt)])
        P8K["ability_flavor"][_lang] += 1

# ----------------------------------------------------------------------------- 6c : objets tenus sauvages manquants dans item + form_held_item
_pi_rows_8k = pcsv("pokemon_items")
_existing_item_ids_8k = {r[0] for r in out["item"][1]}
_missing_item_ids_8k = sorted({int(r["item_id"]) for r in _pi_rows_8k} - _existing_item_ids_8k)

_item_rows_8k = list(out["item"][1])
_d_pkitems_8k = pkdoc("items")
_d_pkinames_8k = pkdoc("item_names")
for _iid in _missing_item_ids_8k:
    _r = pk_items[_iid]
    _slug = _r["identifier"]
    _en = pk_item_names[_iid].get("en", "")
    _g9 = [i for i, n in enumerate(ITEMS_EN["gen9"]) if nname(n) == nname(_en)]
    _item_rows_8k.append([_iid, _slug, pk_icat.get(_r["category_id"]), None])
    P8K["items_added"] += 1
    _obs = []
    if _g9:
        _obs.append(("pkhex", d_items, nname(ITEMS_EN["gen9"][_g9[0]])))
    if _en:
        _obs.append(("pokeapi", _d_pkitems_8k, nname(_en)))
    resolve("item", row_key(_iid), "*", _obs)
    ext.append(["item", str(_iid), "slug", _slug])
    if _g9:
        ext.append(["item", str(_iid), "game-index", str(_g9[0])])
    for _lang in LANGS:
        _o = []
        if _g9 and _lang in NMI and _g9[0] < len(NMI[_lang]["items"]) and NMI[_lang]["items"][_g9[0]]:
            _o.append(("pkhex", d_nmi, NMI[_lang]["items"][_g9[0]]))
        if _lang in pk_item_names[_iid]:
            _o.append(("pokeapi", _d_pkinames_8k, pk_item_names[_iid][_lang]))
        add_tr("item", _iid, "name", _lang, _o)
        P8K["item_names"] += 1

out["item"] = (out["item"][0], sorted(_item_rows_8k, key=lambda r: r[0]))

_pid_to_form_8k = {int(r[3]): r[1] for r in ext if r[0] == "form" and r[2] == "pokeapi-pokemon"}
_vid_to_db_8k = {int(r[2]): r[0] for r in out["version"][1] if r[2] is not None}
_d_pkpi_8k = pkdoc("pokemon_items")
_fhi_rows_8k = []
_fhi_seen_8k = set()
for _r in _pi_rows_8k:
    _pid = int(_r["pokemon_id"])
    _vid_pk = int(_r["version_id"])
    _fid = _pid_to_form_8k.get(_pid)
    _vid = _vid_to_db_8k.get(_vid_pk)
    if not _fid or not _vid:
        P8K["form_held_item"]["skipped_unmapped"] += 1
        continue
    _iid = int(_r["item_id"])
    _rarity = int(_r["rarity"])
    _k = (_fid, _vid, _iid)
    if _k in _fhi_seen_8k:
        continue
    _fhi_seen_8k.add(_k)
    _rk = row_key(_fid, _vid, _iid)
    _v, _st = resolve("form_held_item", _rk, "rarity_pct", [("pokeapi", _d_pkpi_8k, _rarity)])
    if _st in PUBLISHED:
        _fhi_rows_8k.append([_fid, _vid, _iid, _rarity])
        P8K["form_held_item"][_st] += 1

_fhi_rows_8k.sort(key=lambda r: (r[0], r[1], r[2]))
out["form_held_item"] = (["form_id", "version_id", "item_id", "rarity_pct"], _fhi_rows_8k)

print("phase8k", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P8K.items()}, ensure_ascii=False))
